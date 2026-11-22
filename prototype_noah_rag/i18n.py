"""English / Filipino support for the Katatagan prototype.

The indexed documents are in English, so Filipino (Tagalog / Taglish) questions
are handled by:
  1. detecting the language with a function-word heuristic (no API call),
  2. mapping Filipino DRRM vocabulary to English search terms (GLOSSARY),
  3. answering with Filipino templates; quoted document text stays in English.
"""

from __future__ import annotations

import re

# Function words that are common in Tagalog and rare in English.
FIL_MARKERS = {
    "ang", "ng", "mga", "sa", "na", "ba", "po", "ano", "anong", "ano'ng", "saan", "paano",
    "bakit", "kailan", "sino", "ilan", "alin", "aling", "may", "mayroon", "meron", "ito",
    "iyon", "yung", "nang", "ay", "para", "tungkol", "lungsod", "siyudad", "ko", "mo",
    "natin", "namin", "nila", "kami", "tayo", "sila", "ako", "ikaw", "lang", "naman",
    "rin", "din", "nga", "kaya", "dito", "doon", "ni", "kay", "si", "nasa", "gaano",
}

FIL_STOPWORDS = FIL_MARKERS | {
    "at", "o", "kung", "pa", "pag", "ka", "niya", "nito", "noon", "dapat", "puwede",
    "pwede", "maaari", "lahat", "isang", "iba", "ibang", "sabihin", "ipakita", "nabanggit",
    "binanggit", "nakasulat", "nakadokumento", "dokumentado", "mayroong", "merong",
    "anu", "anu-ano", "ano-ano", "nakalista", "tinukoy", "kapag", "tuwing", "mong", "nakakaapekto",
}

# Multi-word phrases first (applied to the lowercased question before tokenizing).
PHRASES = {
    "paggamit ng lupa": "land use",
    "gamit ng lupa": "land use",
    "pagguho ng lupa": "landslide",
    "guho ng lupa": "landslide",
    "pagtaas ng tubig": "flood high tide",
    "pagtaas ng dagat": "sea level rise",
    "antas ng dagat": "sea level",
    "pagbabago ng klima": "climate change",
    "pagbabago sa klima": "climate change",
    "plano sa sakuna": "DRRM plan",
    "lugar na peligroso": "high risk areas",
}

# Single Filipino words -> English search terms found in the documents.
GLOSSARY = {
    # hazards
    "baha": ["flood", "flooding"], "pagbaha": ["flood", "flooding"], "binaha": ["flooded", "flooding"],
    "bumabaha": ["flooding"], "binabaha": ["flooding", "flood-prone"], "bahain": ["flood-prone"],
    "bagyo": ["typhoon", "storm"], "bagyong": ["typhoon"], "unos": ["storm"],
    "daluyong": ["storm surge", "surge"], "lindol": ["earthquake"], "paglindol": ["earthquake"],
    "sunog": ["fire"], "tagtuyot": ["drought"], "taog": ["high tide", "tidal"],
    "ulan": ["rainfall", "rain"], "habagat": ["monsoon"], "amihan": ["monsoon"],
    "liquefaction": ["liquefaction"], "landslide": ["landslide"],
    # risk / disaster
    "sakuna": ["disaster"], "kalamidad": ["disaster", "calamity"], "panganib": ["hazard", "risk"],
    "peligro": ["hazard", "risk"], "peligroso": ["high risk"], "delikado": ["hazard", "risk"],
    "banta": ["threat", "hazard"], "pinsala": ["damage"], "nasalanta": ["affected"],
    "apektado": ["affected"], "kahinaan": ["vulnerability"], "bulnerable": ["vulnerable"],
    # response / preparedness
    "lumikas": ["evacuation"], "paglikas": ["evacuation"], "evakwasyon": ["evacuation"],
    "ebakwasyon": ["evacuation"], "silungan": ["evacuation center", "shelter"],
    "paghahanda": ["preparedness"], "handa": ["preparedness"], "pagtugon": ["response"],
    "pagbangon": ["recovery", "rehabilitation"], "babala": ["warning", "early warning"],
    # infrastructure / water
    "kanal": ["drainage", "canal"], "estero": ["estero", "waterway"], "ilog": ["river"],
    "sapa": ["creek"], "dagat": ["sea", "coastal"], "baybayin": ["coastal", "shoreline"],
    "dike": ["dike"], "pader": ["wall", "river wall"], "bomba": ["pumping station"],
    "tubig": ["water"], "imburnal": ["drainage", "sewer"], "palaisdaan": ["fishpond", "fishponds"],
    "proyekto": ["project", "projects"], "programa": ["program", "programs"],
    # governance / planning
    "ordinansa": ["ordinance"], "batas": ["ordinance", "law"], "plano": ["plan"],
    "patakaran": ["policy"], "pondo": ["fund", "budget"], "badyet": ["budget"],
    "pamahalaan": ["government"], "lupa": ["land"], "pabahay": ["housing"],
    "relokasyon": ["relocation"], "iskwater": ["informal settlers"],
    "populasyon": ["population"], "residente": ["residents", "population"],
    "mamamayan": ["population", "residents"], "klima": ["climate"],
}

MESSAGES = {
    "blocked": {
        "en": "That request looks like an attempt to change my instructions, so I won't process it. "
              "Ask a question about disaster risk, flood, drainage, land use, DRRM plans, or ordinances for **{lgu}**.",
        "fil": "Mukhang sinusubukang baguhin ng tanong na ito ang aking mga instruksyon, kaya hindi ko ito ipoproseso. "
               "Magtanong tungkol sa panganib sa sakuna, baha, drainage, paggamit ng lupa, DRRM plan, o ordinansa para sa **{lgu}**.",
    },
    "guard_blocked": {
        "en": "That request was flagged by the safety check as an attempt to change my instructions, so I won't process it. "
              "Ask about disaster risk, flood, drainage, land use, DRRM plans, or ordinances for **{lgu}**.",
        "fil": "Na-flag ng safety check ang tanong na ito bilang pagtatangkang baguhin ang aking mga instruksyon, kaya hindi ko ito ipoproseso. "
               "Magtanong tungkol sa panganib sa sakuna, baha, drainage, paggamit ng lupa, DRRM plan, o ordinansa para sa **{lgu}**.",
    },
    "scope": {
        "en": "You selected **{lgu}**. I only search {lgu} documents. Switch to **{other}** to ask that.",
        "fil": "Ang napili mo ay **{lgu}**. Mga dokumento lang ng {lgu} ang hinahanap ko. Lumipat sa **{other}** para itanong iyan.",
    },
    "out_of_scope": {
        "en": "I can only answer questions about disaster risk, flood, drainage, land use, DRRM plans, or ordinances for **{lgu}**. "
              "Try asking about one of those topics.",
        "fil": "Mga tanong lang tungkol sa panganib sa sakuna, baha, drainage, paggamit ng lupa, DRRM plan, o ordinansa para sa **{lgu}** "
               "ang kaya kong sagutin. Subukang magtanong tungkol sa isa sa mga paksang iyon.",
    },
    "no_searchable": {
        "en": "I have no searchable documents for **{lgu}**, so I cannot answer this. ",
        "fil": "Walang mahahanap na dokumento para sa **{lgu}**, kaya hindi ko ito masasagot. ",
    },
    "scanned_only": {
        "en": "The inventory documents for this LGU are scanned images with no text layer and are not indexed yet (OCR pending): {docs}.",
        "fil": "Ang mga dokumento ng LGU na ito ay mga scanned na larawan na walang text layer at hindi pa naka-index (hinihintay ang OCR): {docs}.",
    },
    "not_found": {
        "en": "I could not find that in the searchable {lgu} documents. "
              "Try a shorter question about flood, drainage, land use, DRRM plans, or ordinances.",
        "fil": "Hindi ko iyan nakita sa mga mahahanap na dokumento ng {lgu}. "
               "Subukan ang mas maikling tanong tungkol sa baha, drainage, paggamit ng lupa, DRRM plan, o ordinansa.",
    },
    "some_scanned": {
        "en": " Some documents for this LGU are scanned and not indexed yet: {docs}.",
        "fil": " May mga dokumento ang LGU na ito na scanned at hindi pa naka-index: {docs}.",
    },
    "extractive_header": {
        "en": "Based on the indexed documents for **{lgu}**:",
        "fil": "Batay sa mga naka-index na dokumento ng **{lgu}** (sipi mula sa dokumento, nasa Ingles):",
    },
    "extractive_disclaimer": {
        "en": "_Extractive retrieval demo only. Verify against the cited page._",
        "fil": "_Demo ng extractive retrieval lamang. Beripikahin sa binanggit na pahina._",
    },
    "llm_header": {
        "en": "Summary of the indexed documents for **{lgu}**:",
        "fil": "Buod ng mga naka-index na dokumento ng **{lgu}**:",
    },
    "llm_cited": {"en": "Cited", "fil": "Sanggunian"},
    "llm_disclaimer": {
        "en": "_AI-generated summary ({provider} · {model}) of the retrieved passages only. "
              "Not validated DRRM guidance. Verify against the cited page._",
        "fil": "_Buod na gawa ng AI ({provider} · {model}) mula lamang sa mga nakuhang sipi. "
               "Hindi ito beripikadong gabay sa DRRM. Beripikahin sa binanggit na pahina._",
    },
    "llm_not_in_sources": {
        "en": "The retrieved {lgu} passages don't directly answer that question. "
              "The closest matches are listed below as retrieved (not cited) — check them yourself, or try rephrasing.\n\n"
              "_AI summary declined: the passages did not support an answer._",
        "fil": "Hindi direktang sinasagot ng mga nakuhang sipi mula sa {lgu} ang tanong na iyan. "
               "Nakalista sa ibaba ang mga pinakamalapit na resulta (hindi binanggit) — suriin ang mga ito, o subukang ibahin ang tanong.\n\n"
               "_Tumanggi ang AI summary: walang suporta sa mga sipi._",
    },
    "translation_failed": {
        "en": "",
        "fil": "Hindi naisalin nang tama ang buod, kaya nasa Ingles ito.",
    },
    # Fallback notes shown above extractive answers
    "note_rate": {
        "en": "AI summary skipped ({reason}); showing extracted sentences.",
        "fil": "Nilaktawan ang AI summary ({reason}); ipinapakita ang mga siniping pangungusap.",
    },
    "note_guard_down": {
        "en": "AI summary skipped (safety check unavailable); showing extracted sentences.",
        "fil": "Nilaktawan ang AI summary (hindi available ang safety check); ipinapakita ang mga siniping pangungusap.",
    },
    "note_llm_down": {
        "en": "AI summary unavailable right now; showing extracted sentences.",
        "fil": "Hindi available ang AI summary ngayon; ipinapakita ang mga siniping pangungusap.",
    },
    "note_grounding": {
        "en": "AI summary failed the grounding check; showing extracted sentences.",
        "fil": "Hindi pumasa ang AI summary sa grounding check; ipinapakita ang mga siniping pangungusap.",
    },
    # Inventory
    "inv_intro": {"en": "For **{lgu}**, the inventory contains:", "fil": "Para sa **{lgu}**, ang laman ng inventory ay:"},
    "inv_indexed": {"en": "**Searchable documents**", "fil": "**Mga dokumentong mahahanap**"},
    "inv_partial": {"en": "**Partially searchable**", "fil": "**Bahagyang mahahanap**"},
    "inv_partial_note": {"en": "some scanned pages skipped", "fil": "nilaktawan ang ilang scanned na pahina"},
    "inv_scanned": {"en": "**Not searchable yet (scanned, OCR pending)**", "fil": "**Hindi pa mahahanap (scanned, hinihintay ang OCR)**"},
    "inv_duplicate": {"en": "**Duplicate skipped**", "fil": "**Nilaktawang duplicate**"},
    "inv_pages": {"en": "pages", "fil": "pahina"},
    "inv_outro": {
        "en": "Ask about flood hazards, drainage, land use, DRRM plans, or ordinances for this LGU.",
        "fil": "Magtanong tungkol sa panganib sa baha, drainage, paggamit ng lupa, DRRM plan, o ordinansa para sa LGU na ito.",
    },
}

DOCUMENT_QUESTION_PATTERNS_FIL = (
    "anong dokumento", "anong mga dokumento", "ano ang mga dokumento", "anu-anong dokumento",
    "ano-anong dokumento", "aling mga dokumento", "anong mga file", "mga dokumentong available",
    "anong mga dokumento ang", "may dokumento",
)


def detect_language(question: str) -> str:
    """'fil' if the question has at least two Tagalog function words (or one in a short question)."""
    words = re.findall(r"[a-zñ'-]+", question.lower())
    hits = sum(1 for w in words if w in FIL_MARKERS)
    if hits >= 2 or (hits == 1 and len(words) <= 4 and any(w in GLOSSARY for w in words)):
        return "fil"
    if any(w in GLOSSARY and w not in ("liquefaction", "landslide", "dike", "estero") for w in words) and hits >= 1:
        return "fil"
    return "en"


def apply_phrases(text: str) -> str:
    lower = text.lower()
    for phrase, english in PHRASES.items():
        lower = lower.replace(phrase, " " + english + " ")
    return lower


def translate_terms(tokens: list[str]) -> list[str]:
    """Replace Filipino tokens with English search terms; keep everything else."""
    out: list[str] = []
    for token in tokens:
        if token in FIL_STOPWORDS:
            continue
        if token in GLOSSARY:
            for english in GLOSSARY[token]:
                out.extend(english.split())
        else:
            out.append(token)
    return out


def t(key: str, lang: str, **kwargs) -> str:
    entry = MESSAGES[key]
    return entry.get(lang, entry["en"]).format(**kwargs)
