#!/usr/bin/env python3
"""Katatagan RAG prototype server (UI + public JSON API).

Run:
    python build_index.py
    python server.py

Then open http://127.0.0.1:8790 (port and host are set in config.env).
Public API: /api/v1/* — see API.md and /api/v1/openapi.json.
"""

from __future__ import annotations

import hmac
import json
import os
import re
import sqlite3
import time
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import i18n
import llm
from i18n import t

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "katatagan_demo.db"
INDEX_HTML = BASE_DIR / "static" / "index.html"

# Files served as-is (path -> (file, content type)). Nothing else under static/ is exposed.
STATIC_FILES = {
    "/static/fonts/InterVariable.woff2": (BASE_DIR / "static" / "fonts" / "InterVariable.woff2", "font/woff2"),
    "/api/openapi.json": (BASE_DIR / "static" / "openapi.json", "application/json; charset=utf-8"),
    **{f"/static/mascots/{n}": (BASE_DIR / "static" / "mascots" / n, "image/svg+xml")
       for n in ("pati-cartoon.svg", "pati-icon.svg", "bapel-cartoon.svg", "bapel-icon.svg")},
}


def _load_settings() -> dict:
    """Server settings from config.env, overridable by environment variables."""
    file_values = llm._read_env_file(llm.CONFIG_PATH)

    def get(name: str, default: str = "") -> str:
        return os.environ.get(name, file_values.get(name, default)).strip()

    def split(value: str) -> set[str]:
        return {v.strip().rstrip("/") for v in value.split(",") if v.strip()}

    return {
        # Default port 8790 (not 8765, which UPRI-NOAH's cool-UP uses).
        "host": get("KATATAGAN_HOST", "127.0.0.1"),
        "port": int(get("KATATAGAN_PORT", "8790")),
        "cors_origins": split(get("KATATAGAN_CORS_ORIGINS")),
        "api_keys": split(get("KATATAGAN_API_KEYS")),
        "trust_proxy": get("KATATAGAN_TRUST_PROXY", "false").lower() in ("1", "true", "yes", "on"),
    }

LGU_ORDER = [
    "Caloocan",
    "Makati",
    "Mandaluyong",
    "Manila",
    "Marikina",
    "Navotas",
    "Parañaque",
    "Quezon City",
]

LGU_FULL = {
    "Caloocan": "Caloocan City",
    "Makati": "Makati City",
    "Mandaluyong": "Mandaluyong City",
    "Manila": "Manila City",
    "Marikina": "Marikina City",
    "Navotas": "Navotas City",
    "Parañaque": "Parañaque City",
    "Quezon City": "Quezon City",
}

# 10-digit PSGC city codes (the inventory filenames use the same codes).
LGU_PSGC = {
    "Caloocan": "1380100000",
    "Makati": "1380300000",
    "Mandaluyong": "1380500000",
    "Manila": "1380600000",
    "Marikina": "1380700000",
    "Navotas": "1380900000",
    "Parañaque": "1381000000",
    "Quezon City": "1381300000",
}
PSGC_PREFIX_TO_LGU = {code[:5]: lgu for lgu, code in LGU_PSGC.items()}

SETTINGS = _load_settings()

LGU_ALIASES = {
    "caloocan": "Caloocan",
    "makati": "Makati",
    "mandaluyong": "Mandaluyong",
    "manila": "Manila",
    "marikina": "Marikina",
    "navotas": "Navotas",
    "paranaque": "Parañaque",
    "parañaque": "Parañaque",
    "quezon city": "Quezon City",
    "qc": "Quezon City",
}

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "has", "have", "how", "i", "in", "is", "it", "me", "my",
    "of", "on", "or", "our", "please", "tell", "that", "the", "their", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "why", "with",
    "would", "you", "your", "about", "according", "document", "documents",
    "exist", "exists", "mentioned", "say", "says", "please", "provide",
    "documented", "available", "any", "there", "list", "lgu", "city",
    "affect", "affects", "show", "give", "know",
}

TERM_EXPANSIONS = {
    "flood": ["flooding"],
    "flooding": ["flood"],
    "hazard": ["hazards"],
    "hazards": ["hazard"],
    "plan": ["plans"],
    "plans": ["plan"],
    "ordinance": ["ordinances"],
    "ordinances": ["ordinance"],
    "drrm": ["disaster risk reduction"],
}

DOMAIN_TERMS = {
    "flood", "flooding", "hazard", "hazards", "disaster", "disasters", "risk",
    "risks", "drainage", "drain", "land", "use", "drrm", "cca", "climate",
    "evacuation", "evacuee", "evacuees", "shelter", "resilience", "resilient",
    "ordinance", "ordinances", "plan", "plans", "planning", "program",
    "programs", "project", "projects", "infrastructure", "barangay",
    "barangays", "population", "housing", "relocation", "informal",
    "settlement", "settlements", "waterway", "waterways", "river", "rivers",
    "pumping", "floodplain", "mitigation", "adaptation", "vulnerability",
    "exposure", "earthquake", "typhoon", "storm", "surge", "landslide",
    "tsunami", "liquefaction", "safety", "emergency", "preparedness",
    "response", "recovery", "rehabilitation", "damage", "impact", "impacts",
    "government", "mayor", "office", "department", "budget", "fund", "funds",
}

DOCUMENT_QUESTION_PATTERNS = (
    "what documents",
    "which documents",
    "available documents",
    "what can you answer",
    "what files",
    "covered documents",
    *i18n.DOCUMENT_QUESTION_PATTERNS_FIL,
)


MAX_BODY_BYTES = 8 * 1024


def connect() -> sqlite3.Connection:
    # Read-only: the server never writes to the index.
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def tokenize(question: str) -> list[str]:
    # Filipino phrases/words are mapped to the English terms used in the documents.
    text = i18n.apply_phrases(question).lower()
    tokens = i18n.translate_terms(re.findall(r"[a-z0-9ñ]+", text))
    terms = [token for token in tokens if token not in STOPWORDS and len(token) > 1]
    if not terms:
        terms = [token for token in tokens if len(token) > 1]
    seen = set()
    result = []
    expanded = []
    for term in terms:
        expanded.append(term)
        expanded.extend(TERM_EXPANSIONS.get(term, []))
    for term in expanded:
        if term not in seen:
            seen.add(term)
            result.append(term)
    return result[:14]


def location_counts(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT lgu, lgu_full,
               COUNT(*) AS documents,
               SUM(CASE WHEN status IN ('indexed', 'partial_text') THEN 1 ELSE 0 END) AS indexed_documents,
               SUM(pages) AS pages,
               SUM(indexed_pages) AS indexed_pages,
               SUM(chunks) AS chunks
        FROM documents
        GROUP BY lgu, lgu_full
        """
    ).fetchall()
    by_lgu = {row["lgu"]: dict(row) for row in rows}
    flagged: dict[str, list[dict]] = {}
    for row in conn.execute(
        """
        SELECT lgu, title, filename, status, pages, indexed_pages, duplicate_of
        FROM documents WHERE status != 'indexed' ORDER BY filename
        """
    ):
        flagged.setdefault(row["lgu"], []).append(
            {
                "title": row["title"],
                "filename": row["filename"],
                "status": row["status"],
                "pages": row["pages"],
                "indexed_pages": row["indexed_pages"],
                "duplicate_of": row["duplicate_of"],
            }
        )
    result = []
    for lgu in LGU_ORDER:
        data = by_lgu.get(lgu, {})
        result.append(
            {
                "lgu": lgu,
                "lgu_full": LGU_FULL[lgu],
                "documents": data.get("documents", 0),
                "indexed_documents": data.get("indexed_documents", 0),
                "pages": data.get("pages", 0),
                "indexed_pages": data.get("indexed_pages", 0),
                "chunks": data.get("chunks", 0),
                "not_fully_searchable": flagged.get(lgu, []),
            }
        )
    return result


def document_list(conn: sqlite3.Connection, lgu: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT doc_id, filename, title, classification, year, pages, indexed_pages, chunks, status
        FROM documents
        WHERE lgu = ?
        ORDER BY title
        """,
        (lgu,),
    ).fetchall()
    return [dict(row) for row in rows]


def detect_other_lgu(question: str, selected: str) -> str | None:
    # "Manila Bay" and "Metro Manila" are regions, not the City of Manila.
    text = re.sub(r"manila\s+bay|metro\s+manila", " ", question.lower())
    for alias, lgu in sorted(LGU_ALIASES.items(), key=lambda item: -len(item[0])):
        if lgu == selected:
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
        if re.search(pattern, text):
            return lgu
    return None


def snippet(text: str, terms: list[str], width: int = 480) -> str:
    lower = text.lower()
    positions = [lower.find(term) for term in terms if lower.find(term) >= 0]
    position = min(positions) if positions else 0
    start = max(0, position - 150)
    end = min(len(text), start + width)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return prefix + re.sub(r"\s+", " ", text[start:end]).strip() + suffix


def looks_tabular(sentence: str) -> bool:
    """Reject table rows and dense column dumps so the demo answers in prose."""
    compact = re.sub(r"\s+", " ", sentence).strip()
    if len(compact) < 50:
        return False
    digits = sum(char.isdigit() for char in compact)
    if digits / len(compact) > 0.08:
        return True
    words = re.findall(r"[A-Za-z]{2,}", compact)
    if words and sum(word.isupper() for word in words) / len(words) > 0.45:
        return True
    if re.search(r"\b(?:BARANGAY|MUNICIPALITY|CITY|TOTAL|TABLE \d|FIGURE \d)\b", compact) and compact.count(",") >= 4:
        return True
    return False


def sentence_candidates(text: str, terms: list[str], question: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text))
    question_lower = question.lower()
    ranked = []
    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence) < 55 or len(sentence) > 420:
            continue
        if looks_tabular(sentence):
            continue
        lower = sentence.lower()
        if "table of contents" in lower:
            continue
        # TOC / list-of-figures lines: dot leaders ("....." or "……") ending in a page number.
        if re.search(r"(?:\.\s*){4,}|…{2,}|…\s*\.|\.\s*…", sentence):
            continue
        score = sum(1 for term in terms if term in lower)
        if not score:
            continue
        if "drrm" in question_lower and "plan" in question_lower and "drrm plan" in lower:
            score += 3
        if "ordinance" in question_lower and "ordinance" in lower:
            score += 2
        if "flood" in question_lower and ("flooding" in lower or "flood" in lower):
            score += 1
        if "drainage" in question_lower and "drainage" in lower:
            score += 2
        if "land use" in question_lower and "land use" in lower:
            score += 1
        ranked.append((score, sentence))
    ranked.sort(key=lambda item: (-item[0], -len(item[1])))
    return [sentence for _, sentence in ranked[:3]]


def search_chunks(conn: sqlite3.Connection, lgu: str, question: str) -> tuple[list[str], list[sqlite3.Row]]:
    terms = tokenize(question)
    if not terms:
        return terms, []

    fts_query = " OR ".join(f'"{term}"' for term in terms)
    try:
        rows = conn.execute(
            """
            SELECT text, doc_id, lgu, page, chunk_id, bm25(chunks) AS score
            FROM chunks
            WHERE chunks MATCH ? AND lgu = ?
            ORDER BY score
            LIMIT 30
            """,
            (fts_query, lgu),
        ).fetchall()
    except sqlite3.OperationalError:
        rows = []

    if not rows:
        like_query = " OR ".join("text LIKE ?" for _ in terms)
        params = [lgu] + [f"%{term}%" for term in terms]
        rows = conn.execute(
            f"""
            SELECT text, doc_id, lgu, page, chunk_id, 0.0 AS score
            FROM chunks
            WHERE lgu = ? AND ({like_query})
            LIMIT 30
            """,
            params,
        ).fetchall()

    # Prefer substantive pages over table-of-contents chunks.
    def rank(row: sqlite3.Row) -> tuple[int, float]:
        text_lower = row["text"].lower()
        toc = 1 if ("table of contents" in text_lower[:300] or "chapter " in text_lower[:120]) else 0
        return (toc, float(row["score"]))

    deduped = []
    seen = set()
    for row in sorted(rows, key=rank):
        key = (row["doc_id"], row["page"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
        if len(deduped) >= 5:
            break
    return terms, deduped


def sources_for(conn: sqlite3.Connection, rows: list[sqlite3.Row], terms: list[str]) -> list[dict]:
    sources = []
    for index, row in enumerate(rows, start=1):
        document = conn.execute(
            "SELECT filename, title, classification, year, lgu_full FROM documents WHERE doc_id = ?",
            (row["doc_id"],),
        ).fetchone()
        if not document:
            continue
        sources.append(
            {
                "id": index,
                "doc_id": row["doc_id"],
                "filename": document["filename"],
                "title": document["title"],
                "classification": document["classification"],
                "year": document["year"],
                "lgu": document["lgu_full"],
                "page": row["page"],
                "snippet": snippet(row["text"], terms),
            }
        )
    return sources


def answer_documents(conn: sqlite3.Connection, lgu: str, lang: str = "en") -> str:
    docs = document_list(conn, lgu)
    indexed = [doc for doc in docs if doc["status"] == "indexed"]
    partial = [doc for doc in docs if doc["status"] == "partial_text"]
    scanned = [doc for doc in docs if doc["status"] == "scanned_no_text"]
    duplicate = [doc for doc in docs if doc["status"] == "duplicate"]
    pages = t("inv_pages", lang)

    lines = [t("inv_intro", lang, lgu=LGU_FULL[lgu])]
    if indexed:
        lines += ["", t("inv_indexed", lang)]
        for doc in indexed:
            lines.append(f"- {doc['title']} ({doc['year']}) — {doc['indexed_pages']} {pages}")
    if partial:
        lines += ["", t("inv_partial", lang)]
        for doc in partial:
            lines.append(
                f"- {doc['title']} — {doc['indexed_pages']}/{doc['pages']} {pages} ({t('inv_partial_note', lang)})"
            )
    if scanned:
        lines += ["", t("inv_scanned", lang)]
        for doc in scanned:
            lines.append(f"- {doc['title']} — {doc['pages']} {pages}")
    if duplicate:
        lines += ["", t("inv_duplicate", lang)]
        for doc in duplicate:
            lines.append(f"- {doc['title']} - {doc['filename']}")
    lines += ["", t("inv_outro", lang)]
    return "\n".join(lines)


def build_answer(
    conn: sqlite3.Connection,
    lgu: str,
    question: str,
    client: str = "local",
    use_llm: bool = True,
    tele: dict | None = None,
    persona: str | None = None,
) -> dict:
    """Answer one question. `tele` is filled with run details (timings, engine, LLM calls)."""
    tele = tele if tele is not None else {}
    tele.setdefault("timings_ms", {})
    tele.setdefault("calls", [])
    question_lower = question.lower().strip()
    lang = i18n.detect_language(question)
    tele["language"] = "Filipino" if lang == "fil" else "English"
    city = LGU_FULL[lgu]

    def reply(answer: str, mode: str, sources: list | None = None) -> dict:
        return {"answer": answer, "sources": sources or [], "scope": city, "mode": mode, "language": lang}

    if llm.injection_suspected(question):
        return reply(t("blocked", lang, lgu=city), "blocked")

    other = detect_other_lgu(question, lgu)
    if other:
        return reply(t("scope", lang, lgu=city, other=LGU_FULL[other]), "scope-refusal")

    if any(pattern in question_lower for pattern in DOCUMENT_QUESTION_PATTERNS):
        return reply(answer_documents(conn, lgu, lang), "inventory")

    query_terms = tokenize(question)
    if not any(term in DOMAIN_TERMS for term in query_terms):
        return reply(t("out_of_scope", lang, lgu=city), "out-of-scope")

    retrieval_started = time.perf_counter()
    terms, rows = search_chunks(conn, lgu, question)
    sources = sources_for(conn, rows, terms)
    tele["retrieval"] = {
        "search_terms": terms,
        "pages_returned": len(rows),
        "lgu_filter": lgu,
        "method": "SQLite FTS5 BM25 (LIKE fallback)",
    }

    if not sources:
        tele["timings_ms"]["retrieval"] = round((time.perf_counter() - retrieval_started) * 1000, 1)
        docs = document_list(conn, lgu)
        scanned = [doc for doc in docs if doc["status"] == "scanned_no_text"]
        searchable = [doc for doc in docs if doc["status"] in ("indexed", "partial_text")]
        if not searchable:
            answer = t("no_searchable", lang, lgu=city)
            if scanned:
                pages = t("inv_pages", lang)
                answer += t(
                    "scanned_only", lang,
                    docs=", ".join(f"{doc['title']} ({doc['pages']} {pages})" for doc in scanned),
                )
        else:
            answer = t("not_found", lang, lgu=city)
            if scanned:
                answer += t("some_scanned", lang, docs=", ".join(doc["title"] for doc in scanned))
        return reply(answer, "refusal")

    # Cite up to 3 retrieved pages that yield a prose sentence. Pages that only
    # contain tables/TOC lines stay visible as "also retrieved" but uncited.
    rows_by_key = {(r["doc_id"], r["page"]): r for r in rows}
    cited: list[tuple[dict, str]] = []
    # Sentence boosts look for English keywords, so use the translated terms for Filipino questions.
    boost_text = question if lang == "en" else " ".join(terms)
    for source in sources:
        row = rows_by_key.get((source["doc_id"], source["page"]))
        sentences = sentence_candidates(row["text"], terms, boost_text) if row else []
        if sentences:
            cited.append((source, sentences[0]))
        if len(cited) >= 3:
            break
    if not cited:
        # No prose anywhere: cite the top page's snippet rather than invent text.
        cited = [(sources[0], sources[0]["snippet"])]

    cited_ids = {source["id"] for source, _ in cited}
    for source in sources:
        source["cited"] = source["id"] in cited_ids

    bullets = [
        f"- {text} [{source['id']}] {source['title']}, p. {source['page']}"
        for source, text in cited
    ]
    answer = "\n".join(
        [t("extractive_header", lang, lgu=city), "", *bullets, "", t("extractive_disclaimer", lang)]
    )
    extractive = reply(answer, "extractive", sources)
    extractive["bullets"] = [{"text": text, "source_ids": [source["id"]]} for source, text in cited]
    tele["timings_ms"]["retrieval"] = round((time.perf_counter() - retrieval_started) * 1000, 1)
    if not llm.CONFIG.enabled:
        tele["engine"] = "extractive"
        tele["llm_skipped"] = "LLM not configured (config.env)"
        return extractive
    if not use_llm:
        tele["engine"] = "extractive"
        tele["llm_skipped"] = "LLM toggled off for this request"
        return extractive

    passages = []
    for source in sources:
        row = rows_by_key.get((source["doc_id"], source["page"]))
        if row:
            passages.append({**source, "text": row["text"]})
    return llm_answer(lgu, question, client, passages, extractive, tele, lang, persona)


def _with_note(result: dict, note: str, tele: dict) -> dict:
    result = dict(result)
    result["llm_note"] = note
    tele["engine"] = "extractive (LLM fallback)"
    tele["llm_skipped"] = note
    llm.STATS.count("fallbacks")
    return result


def llm_answer(
    lgu: str, question: str, client: str, passages: list[dict], extractive: dict, tele: dict, lang: str = "en",
    persona: str | None = None,
) -> dict:
    """Ask the LLM to summarise the retrieved passages; fall back to extractive on any problem."""
    cfg = llm.CONFIG
    city = LGU_FULL[lgu]
    ps = llm.persona_settings(persona)
    tele["persona"] = {"name": ps["name"], "label": ps["label"]}
    cache_key = (ps["name"],) + llm.AnswerCache.key(lgu, question)
    cached = llm.CACHE.get(cache_key)
    if cached:
        cached["cached"] = True
        tele["engine"] = "llm (cache hit, 0 tokens spent)"
        tele["cached_from"] = cached.pop("_telemetry_calls", [])
        llm.STATS.count("cache_hits")
        return cached

    allowed, reason = llm.LIMITER.allow(client)
    if not allowed:
        return _with_note(extractive, t("note_rate", lang, reason=reason), tele)

    if cfg.guard_model:
        started = time.perf_counter()
        try:
            score, meta = llm.guard_score(question)
        except llm.LLMError as exc:
            print(f"[llm] guard unavailable, skipping LLM: {exc}")
            return _with_note(extractive, t("note_guard_down", lang), tele)
        finally:
            tele["timings_ms"]["guard"] = round((time.perf_counter() - started) * 1000, 1)
        meta["threshold"] = cfg.guard_threshold
        meta["verdict"] = "blocked" if score >= cfg.guard_threshold else "allowed"
        tele["calls"].append(meta)
        if score >= cfg.guard_threshold:
            print(f"[llm] guard blocked question (score={score:.3f})")
            tele["engine"] = "blocked by prompt-guard classifier"
            llm.STATS.count("blocked_by_guard")
            return {
                "answer": t("guard_blocked", lang, lgu=city),
                "sources": [],
                "scope": city,
                "mode": "blocked",
                "language": lang,
            }

    started = time.perf_counter()
    try:
        bullets, cited_ids, reasons, not_found, meta = llm.generate(city, question, passages, persona=ps["persona"])
    except llm.LLMError as exc:
        tele["timings_ms"]["llm"] = round((time.perf_counter() - started) * 1000, 1)
        print(f"[llm] generation failed: {exc}")
        return _with_note(extractive, t("note_llm_down", lang), tele)
    tele["timings_ms"]["llm"] = round((time.perf_counter() - started) * 1000, 1)
    tele["calls"].append(meta)
    tele["validator"] = {
        "bullets_kept": len(bullets),
        "bullets_dropped": len(reasons),
        "drop_reasons": reasons,
        "model_said_not_in_sources": not_found,
    }
    if reasons:
        print(f"[llm] validator: {reasons}")

    sources = [dict(s, cited=False) for s in extractive["sources"]]
    if not_found:
        result = {
            "answer": t("llm_not_in_sources", lang, lgu=city),
            "sources": sources,
            "scope": city,
            "mode": "refusal",
            "language": lang,
        }
        tele["engine"] = "llm (declined: passages did not support an answer)"
        llm.CACHE.put(cache_key, {**result, "_telemetry_calls": tele["calls"]})
        return result
    if not bullets:
        return _with_note(extractive, t("note_grounding", lang), tele)

    # Filipino: the English bullets were validated against the English passages;
    # now translate them and check the translation kept every citation and number.
    note = None
    if lang == "fil":
        started = time.perf_counter()
        translated, tmeta, problem = llm.translate_bullets(bullets, "Filipino", style=ps["filipino"])
        tele["timings_ms"]["translate"] = round((time.perf_counter() - started) * 1000, 1)
        if tmeta:
            tele["calls"].append(tmeta)
        tele["translation"] = {"target": "Filipino", "ok": translated is not None, "problem": problem}
        if translated is not None:
            bullets = translated
        else:
            print(f"[llm] translation rejected: {problem}")
            note = t("translation_failed", lang)

    for source in sources:
        source["cited"] = source["id"] in cited_ids
    by_id = {s["id"]: s for s in sources}
    refs = [f"[{i}] {by_id[i]['title']}, p. {by_id[i]['page']}" for i in sorted(cited_ids)]
    answer = "\n".join(
        [
            (ps["header_fil"] if lang == "fil" else ps["header_en"]).format(lgu=city),
            "",
            *bullets,
            "",
            t("llm_cited", lang) + ": " + "; ".join(refs),
            "",
            t("llm_disclaimer", lang, provider=cfg.provider, model=cfg.model),
        ]
    )
    result = {
        "answer": answer,
        "sources": sources,
        "scope": city,
        "mode": "generated",
        "language": lang,
        "bullets": structure_bullets(bullets),
    }
    if note:
        result["llm_note"] = note
    tele["engine"] = "llm"
    llm.STATS.count("generated")
    llm.CACHE.put(cache_key, {**result, "_telemetry_calls": tele["calls"]})
    return result


LOCAL_ENGINE = {
    "blocked": "local guardrail (regex), no LLM call",
    "scope-refusal": "local scope check, no LLM call",
    "out-of-scope": "local topic check, no LLM call",
    "inventory": "local inventory lookup, no LLM call",
    "refusal": "local refusal (no matching passages), no LLM call",
}


def finalize_telemetry(tele: dict, result: dict, client: str, use_llm: bool, total_ms: float) -> dict:
    cfg = llm.CONFIG
    if "engine" not in tele:
        tele["engine"] = LOCAL_ENGINE.get(result.get("mode"), result.get("mode"))
        if result.get("mode") in LOCAL_ENGINE:
            llm.STATS.count("local_refusals")
    calls = tele.get("calls", [])
    totals = {
        key: sum(c.get(key, 0) or 0 for c in calls)
        for key in ("prompt_tokens", "completion_tokens", "reasoning_tokens",
                    "visible_output_tokens", "cached_prompt_tokens", "total_tokens", "cost_usd")
    }
    totals["cost_usd"] = round(totals["cost_usd"], 8)
    tele["timings_ms"]["total_server"] = round(total_ms, 1)
    tele["timings_ms"]["other"] = round(
        total_ms - sum(v for k, v in tele["timings_ms"].items() if k not in ("total_server",)), 1
    )
    return {
        **tele,
        "token_totals": totals,
        "llm_requested": use_llm,
        "llm_configured": cfg.enabled,
        "config": cfg.public(),
        "rate_limit": llm.LIMITER.remaining(client) if cfg.enabled else None,
    }


# --------------------------------------------------------------------------- public API

API_VERSION = "1.0"


def structure_bullets(lines: list[str]) -> list[dict]:
    """Turn '- text [1][3] ...' answer lines into {text, source_ids} for API consumers."""
    out = []
    for line in lines:
        body = line[2:] if line.startswith("- ") else line
        ids = [int(n) for n in re.findall(r"\[(\d+)\]", body)]
        # Drop the citation markers and anything after them (e.g. "Title, p. 6" in extractive bullets).
        text = re.split(r"\s*\[\d+\]", body, maxsplit=1)[0].strip()
        out.append({"text": text, "source_ids": sorted(set(ids))})
    return out


def resolve_psgc(code: str) -> tuple[str | None, str]:
    """Map a 10-digit PSGC city or barangay code to a covered LGU.

    Uses the 5-digit region+city prefix, which a city's own code shares with its
    barangay codes in the 10-digit PSGC (e.g. 1380900000 = Navotas). Returns (lgu, level).
    """
    code = re.sub(r"\D", "", code or "")
    if len(code) != 10:
        return None, "invalid"
    lgu = PSGC_PREFIX_TO_LGU.get(code[:5])
    if not lgu:
        return None, "not_covered"
    return lgu, ("city" if code == LGU_PSGC[lgu] else "barangay")


def covered_list() -> list[dict]:
    return [{"lgu": l, "lgu_full": LGU_FULL[l], "psgc": LGU_PSGC[l]} for l in LGU_ORDER]


class Handler(BaseHTTPRequestHandler):
    server_version = "KatataganDemo/0.2"

    # ---- helpers ----------------------------------------------------------

    def _cors_headers(self) -> None:
        origin = self.headers.get("Origin")
        if origin and origin in SETTINGS["cors_origins"]:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key")
            self.send_header("Access-Control-Max-Age", "600")

    def _send(self, status: int, body: bytes, content_type: str, cache: str = "no-store") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Katatagan-API-Version", API_VERSION)
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _error(self, status: int, code: str, message: str, **extra) -> None:
        self._json(status, {"error": message, "error_code": code, **extra})

    def _client_id(self) -> str:
        if SETTINGS["trust_proxy"]:
            forwarded = self.headers.get("X-Forwarded-For", "")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return self.client_address[0]

    def _authorized(self) -> bool:
        """Open when no API keys are configured. Otherwise allowed if: the request comes
        from this server's own page (Origin == Host), from an allowlisted browser origin,
        or carries a valid X-API-Key (server-to-server)."""
        keys = SETTINGS["api_keys"]
        if not keys:
            return True
        supplied = self.headers.get("X-API-Key", "")
        if supplied and any(hmac.compare_digest(supplied, k) for k in keys):
            return True
        # Browser requests from this server's own page. Same-origin GETs carry no Origin
        # header, so also accept Sec-Fetch-Site: same-origin (sent by modern browsers).
        # NOTE: Origin and Sec-Fetch-* can be forged by non-browser clients, so these checks
        # only stop *other websites* from using the API via visitors' browsers. Abuse by
        # scripts is bounded by the LLM rate limit and daily cap, not by this check.
        if self.headers.get("Sec-Fetch-Site") == "same-origin":
            return True
        origin = self.headers.get("Origin")
        if not origin:
            return False  # non-browser client without a key
        if origin in SETTINGS["cors_origins"]:
            return True
        return urlparse(origin).netloc == self.headers.get("Host", "")

    def _route(self) -> str:
        path = urlparse(self.path).path
        # /api/v1/... is the public, versioned API. /api/... is the same API, kept for the bundled UI.
        if path.startswith("/api/v1/"):
            return "/api/" + path[len("/api/v1/"):]
        return path

    def _uncovered(self, level: str) -> None:
        self._error(
            HTTPStatus.NOT_FOUND if level == "not_covered" else HTTPStatus.BAD_REQUEST,
            "psgc_" + level,
            "That PSGC code is not covered by this prototype." if level == "not_covered"
            else "psgc must be a 10-digit PSGC code.",
            covered=covered_list(),
        )

    # ---- verbs ------------------------------------------------------------

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self._cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = self._route()
        if path == "/":
            if not INDEX_HTML.exists():
                self._send(HTTPStatus.INTERNAL_SERVER_ERROR, b"index.html missing", "text/plain; charset=utf-8")
                return
            self._send(HTTPStatus.OK, INDEX_HTML.read_bytes(), "text/html; charset=utf-8")
            return
        if path in STATIC_FILES:
            file_path, content_type = STATIC_FILES[path]
            if file_path.exists():
                self._send(HTTPStatus.OK, file_path.read_bytes(), content_type, cache="public, max-age=86400")
                return
        if path == "/api/health":
            self._json(HTTPStatus.OK, {"ok": DB_PATH.exists(), "api_version": API_VERSION, "llm": llm.CONFIG.public()})
            return
        if not self._authorized():
            self._error(HTTPStatus.UNAUTHORIZED, "unauthorized", "Missing or invalid X-API-Key.")
            return
        if path == "/api/stats":
            self._json(HTTPStatus.OK, {"llm": llm.CONFIG.public(), "usage": llm.STATS.snapshot()})
            return
        if path == "/api/resolve":
            code = (parse_qs(urlparse(self.path).query).get("psgc") or [""])[0]
            lgu, level = resolve_psgc(code)
            if not lgu:
                self._uncovered(level)
                return
            self._json(HTTPStatus.OK, {"psgc": re.sub(r"\D", "", code), "level": level, "lgu": lgu,
                                       "lgu_full": LGU_FULL[lgu], "lgu_psgc": LGU_PSGC[lgu]})
            return
        if path == "/api/locations":
            if not DB_PATH.exists():
                self._error(HTTPStatus.SERVICE_UNAVAILABLE, "index_missing", "Index not built. Run python build_index.py first.")
                return
            with closing(connect()) as conn:
                locations = location_counts(conn)
            for item in locations:
                item["psgc"] = LGU_PSGC[item["lgu"]]
            self._json(
                HTTPStatus.OK,
                {
                    "locations": locations,
                    "totals": {
                        "documents": sum(item["documents"] for item in locations),
                        "indexed_documents": sum(item["indexed_documents"] for item in locations),
                        "pages": sum(item["pages"] for item in locations),
                        "indexed_pages": sum(item["indexed_pages"] for item in locations),
                    },
                },
            )
            return
        self._error(HTTPStatus.NOT_FOUND, "not_found", "Not found.")

    def do_POST(self) -> None:  # noqa: N802
        path = self._route()
        if path != "/api/chat":
            self._error(HTTPStatus.NOT_FOUND, "not_found", "Not found.")
            return
        if not self._authorized():
            self._error(HTTPStatus.UNAUTHORIZED, "unauthorized", "Missing or invalid X-API-Key.")
            return
        if not DB_PATH.exists():
            self._error(HTTPStatus.SERVICE_UNAVAILABLE, "index_missing", "Index not built. Run python build_index.py first.")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > MAX_BODY_BYTES:
                self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "body_too_large", "Request body too large.")
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("payload must be an object")
        except (ValueError, UnicodeDecodeError):
            self._error(HTTPStatus.BAD_REQUEST, "invalid_json", "Invalid JSON body.")
            return

        # Scope: "location" (LGU name, e.g. "Navotas") or "psgc" (10-digit city or barangay code).
        lgu = str(payload.get("location", "")).strip()
        psgc = str(payload.get("psgc", "")).strip()
        if psgc and not lgu:
            lgu, level = resolve_psgc(psgc)
            if not lgu:
                self._uncovered(level)
                return
        if lgu not in LGU_ORDER:
            self._error(HTTPStatus.BAD_REQUEST, "invalid_location", "Select a valid LGU (location or psgc).",
                        covered=covered_list())
            return
        question = str(payload.get("question", "")).strip()
        if not question:
            self._error(HTTPStatus.BAD_REQUEST, "question_required", "Question is required.")
            return
        if len(question) > 500:
            self._error(HTTPStatus.BAD_REQUEST, "question_too_long", "Question is too long for this demo (max 500 characters).")
            return
        use_llm = payload.get("use_llm", True) is not False
        persona = str(payload.get("persona", "") or "").strip().lower() or None
        if persona and persona not in llm.PERSONA_PRESETS:
            self._error(HTTPStatus.BAD_REQUEST, "invalid_persona", "Unknown persona preset.",
                        personas=sorted(llm.PERSONA_PRESETS))
            return
        include_telemetry = payload.get("telemetry", True) is not False
        client = self._client_id()
        tele: dict = {}
        started = time.perf_counter()
        try:
            with closing(connect()) as conn:
                result = build_answer(conn, lgu, question, client=client, use_llm=use_llm, tele=tele, persona=persona)
        except Exception as exc:  # never drop the connection; return a JSON error instead
            print(f"[server] unhandled error in /chat: {type(exc).__name__}: {exc}")
            self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "internal_error",
                        "Something went wrong answering that. Please try again.")
            return
        result.setdefault("bullets", [])
        result["lgu"] = lgu
        result["lgu_psgc"] = LGU_PSGC[lgu]
        result["api_version"] = API_VERSION
        telemetry = finalize_telemetry(tele, result, client, use_llm, (time.perf_counter() - started) * 1000)
        if include_telemetry:
            result["telemetry"] = telemetry
        self._json(HTTPStatus.OK, result)

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} - {fmt % args}")


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit("Index not found. Run: python build_index.py")
    host, port = SETTINGS["host"], SETTINGS["port"]
    server = ThreadingHTTPServer((host, port), Handler)
    shown = "127.0.0.1" if host in ("0.0.0.0", "") else host
    print(f"Katatagan RAG prototype: http://{shown}:{port}")
    print(f"Public API: http://{shown}:{port}/api/v1  (spec: /api/v1/openapi.json)")
    if SETTINGS["cors_origins"]:
        print(f"CORS allowed origins: {', '.join(sorted(SETTINGS['cors_origins']))}")
    print(f"API keys: {'on (non-browser clients must send X-API-Key)' if SETTINGS['api_keys'] else 'off (open API)'}")
    if host not in ("127.0.0.1", "localhost") and not SETTINGS["api_keys"]:
        print("WARNING: listening beyond localhost with no API keys. Set KATATAGAN_API_KEYS before exposing this.")
    info = llm.CONFIG.public()
    if info["enabled"]:
        print(
            f"LLM answer layer: ON ({info['provider']} · {info['model']}; "
            f"guard={'on' if info['guard'] else 'off'}; "
            f"{llm.CONFIG.rate_per_minute}/min per client, {llm.CONFIG.daily_cap}/day cap)"
        )
    else:
        print("LLM answer layer: OFF (extractive only). Set LLM_ENABLED/LLM_API_KEY in config.env to enable.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
