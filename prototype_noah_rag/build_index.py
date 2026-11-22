#!/usr/bin/env python3
r"""Build a local SQLite FTS5 index for the Katatagan RAG prototype.

Source documents: ..\data_inventory\*.pdf
Metadata source: [UPRI-KS] Project Katatagan Master Tracker.xlsx
  sheet: "5.1 Research Data Inventory (L"

No cloud services, no API keys, no LLM required.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "data_inventory"
DB_PATH = BASE_DIR / "data" / "katatagan_demo.db"

# Document metadata derived from the master tracker's LGU data inventory.
# Keep this in one place so the demo does not depend on fragile spreadsheet parsing.
DOC_META = {
    "1380100000_01.pdf": {
        "lgu": "Caloocan",
        "lgu_full": "Caloocan City",
        "title": "Ecological Profile (EP)",
        "classification": "Disaster Profile",
        "year": "2025",
        "overview": "Geography and location, hazard profile, climate, environmentally critical areas",
    },
    "1380300000_02.pdf": {
        "lgu": "Makati",
        "lgu_full": "Makati City",
        "title": "Comprehensive Land Use Plan (CLUP)",
        "classification": "Disaster Profile, DRRM Policies and Legal Framework",
        "year": "2017",
        "overview": "DRRM, DRRM plans, DRRM regulations/ordinances, CDP",
    },
    "1380300000_03.pdf": {
        "lgu": "Makati",
        "lgu_full": "Makati City",
        "title": "Comprehensive Development Plan (CDP)",
        "classification": "DRRM Policies and Legal Framework",
        "year": "2015-2023",
        "overview": "DRRM, DRRM plans, DRRM regulations/ordinances, CDP",
    },
    "1380300000_04.pdf": {
        "lgu": "Makati",
        "lgu_full": "Makati City",
        "title": "Annual Report 2022",
        "classification": "DRRM Policies and Legal Framework",
        "year": "2022",
        "overview": "DRRM, DRRM plans, DRRM regulations/ordinances, CDP",
    },
    "1380500000_05.pdf": {
        "lgu": "Mandaluyong",
        "lgu_full": "Mandaluyong City",
        "title": "Ecological Profile (EP)",
        "classification": "Disaster Profile",
        "year": "2022",
        "overview": "Geography, hazard profile, land use, climate, environment and natural resources",
    },
    "1380500000_06.pdf": {
        "lgu": "Mandaluyong",
        "lgu_full": "Mandaluyong City",
        "title": "Comprehensive Land Use Plan (CLUP)",
        "classification": "DRRM Policies and Legal Framework",
        "year": "2017-2032",
        "overview": "DRRM, DRRM plans, DRRM regulations/ordinances, CDP",
    },
    "1380500000_07.pdf": {
        "lgu": "Mandaluyong",
        "lgu_full": "Mandaluyong City",
        "title": "City Comprehensive Drainage Master Plan (CCDMP)",
        "classification": "DRRM Policies and Legal Framework",
        "year": "2023-2028",
        "overview": "DRRM, DRRM plans, DRRM regulations/ordinances",
    },
    "1380500000_08.pdf": {
        "lgu": "Mandaluyong",
        "lgu_full": "Mandaluyong City",
        "title": "Ordinance No. 709, S-2018 (Green Building Regulations)",
        "classification": "DRRM Policies and Legal Framework",
        "year": "2018",
        "overview": "DRRM, DRRM plans, DRRM regulations/ordinances",
    },
    "1380500000_09.pdf": {
        "lgu": "Mandaluyong",
        "lgu_full": "Mandaluyong City",
        "title": "Ordinance No. 475, S-2011",
        "classification": "DRRM Policies and Legal Framework",
        "year": "2011",
        "overview": "DRRM regulations/ordinances",
    },
    "1380600000_10.pdf": {
        "lgu": "Manila",
        "lgu_full": "Manila City",
        "title": "Environmental Impact Statement (EIS) - New Manila Reclamation Project",
        "classification": "Disaster Profile",
        "year": "2018",
        "overview": "Risk profile",
    },
    "1380700000_11.pdf": {
        "lgu": "Marikina",
        "lgu_full": "Marikina City",
        "title": "Ecological Profile (EP)",
        "classification": "Disaster Profile",
        "year": "2021",
        "overview": "DRRM",
    },
    "1380700000_12.pdf": {
        "lgu": "Marikina",
        "lgu_full": "Marikina City",
        "title": "Flood Disaster Mitigation and River Rehabilitation Case Study",
        "classification": "DRRM Policies and Legal Framework",
        "year": "No date",
        "overview": "DRRM planning and programs",
    },
    "1380900000_13.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Existing Land Use Profile",
        "classification": "Disaster Profile",
        "year": "2013",
        "overview": "Land use trends of Navotas from 2016-2025",
    },
    "1380900000_14.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Historical Background",
        "classification": "Disaster Profile",
        "year": "2013",
        "overview": "Origin and history of Navotas, land cover",
    },
    "1380900000_15.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Natural and Physical Profile",
        "classification": "Disaster Profile",
        "year": "2013",
        "overview": "Natural and physical profile",
    },
    "1380900000_16.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Sectoral Profile",
        "classification": "Disaster Profile",
        "year": "2013",
        "overview": "Infrastructure, facilities, utilities, flood control",
    },
    "1380900000_17.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Existing Land Use Profile (duplicate)",
        "classification": "Disaster Profile",
        "year": "2013",
        "overview": "Duplicate of 1380900000_13.pdf",
    },
    "1380900000_18.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - DRR and CCA Profile",
        "classification": "Disaster Profile, Disaster Records, DRRM Plans",
        "year": "2013",
        "overview": "Disaster risk reduction and climate change adaptation profile",
    },
    "1380900000_19.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Spatial Development Plan",
        "classification": "DRRM Plans, DRRM Policies and Legal Framework",
        "year": "2013",
        "overview": "Spatial development plan",
    },
    "1380900000_20.pdf": {
        "lgu": "Navotas",
        "lgu_full": "Navotas City",
        "title": "CLUP 2016-2025 - Proposed Land Use Plan",
        "classification": "DRRM Plans, DRRM Policies and Legal Framework",
        "year": "2013",
        "overview": "Proposed land use plan",
    },
    "1381000000_21.pdf": {
        "lgu": "Parañaque",
        "lgu_full": "Parañaque City",
        "title": "Environmental Impact Statement (EIS) - Parañaque Reclamation Project",
        "classification": "Disaster Profile",
        "year": "2021",
        "overview": "Risk profile",
    },
    "1381300000_22.pdf": {
        "lgu": "Quezon City",
        "lgu_full": "Quezon City",
        "title": "Ecological Profile (EP)",
        "classification": "Disaster Profile",
        "year": "2022",
        "overview": "Geophysical profile, risk profile",
    },
    "1381300000_23.pdf": {
        "lgu": "Quezon City",
        "lgu_full": "Quezon City",
        "title": "Climate and Disaster Risk Assessment (CDRA)",
        "classification": "Disaster Profile",
        "year": "2022",
        "overview": "Geomorphology, hazard profile, environmental impact",
    },
    "1381300000_24.pdf": {
        "lgu": "Quezon City",
        "lgu_full": "Quezon City",
        "title": "Comprehensive Land Use Plan (CLUP)",
        "classification": "Disaster Profile",
        "year": "2010",
        "overview": "Land use patterns",
    },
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


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_text(text: str, size: int = 1200, overlap: int = 200) -> list[str]:
    """Split a page into overlapping character windows.

    Page-level chunks are too large for useful lexical snippets; fixed windows
    are deliberately simple and predictable for the demo.
    """
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # Prefer a sentence/line boundary in the last third of the window.
            floor = start + int(size * 0.65)
            candidates = [
                text.rfind(". ", floor, end),
                text.rfind("\n", floor, end),
                text.rfind("; ", floor, end),
            ]
            boundary = max(candidates)
            if boundary > floor:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build() -> dict:
    if not DATA_DIR.exists():
        raise SystemExit(f"Data directory not found: {DATA_DIR}")
    if not DB_PATH.parent.exists():
        DB_PATH.parent.mkdir(parents=True)

    pdfs = sorted(DATA_DIR.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"No PDFs found in {DATA_DIR}")

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE documents (
            doc_id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            lgu TEXT NOT NULL,
            lgu_full TEXT NOT NULL,
            title TEXT NOT NULL,
            classification TEXT NOT NULL,
            year TEXT NOT NULL,
            overview TEXT NOT NULL,
            pages INTEGER NOT NULL DEFAULT 0,
            indexed_pages INTEGER NOT NULL DEFAULT 0,
            chunks INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL,
            duplicate_of TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE chunks USING fts5(
            text,
            doc_id UNINDEXED,
            lgu UNINDEXED,
            page UNINDEXED,
            chunk_id UNINDEXED,
            tokenize='unicode61 remove_diacritics 2'
        )
        """
    )

    seen_hashes: dict[str, str] = {}
    summary = {"documents": 0, "indexed_documents": 0, "pages": 0, "indexed_pages": 0, "chunks": 0, "scanned": [], "partial": []}

    for path in pdfs:
        filename = path.name
        meta = DOC_META.get(filename)
        if not meta:
            print(f"SKIP (no metadata): {filename}", flush=True)
            continue

        doc_id = path.stem
        digest = file_hash(path)
        duplicate_of = seen_hashes.get(digest)
        seen_hashes.setdefault(digest, doc_id)

        reader = PdfReader(str(path))
        total_pages = len(reader.pages)

        if duplicate_of:
            conn.execute(
                "INSERT INTO documents VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    doc_id,
                    filename,
                    meta["lgu"],
                    meta["lgu_full"],
                    meta["title"],
                    meta["classification"],
                    meta["year"],
                    meta["overview"],
                    total_pages,
                    0,
                    0,
                    "duplicate",
                    duplicate_of,
                ),
            )
            summary["documents"] += 1
            print(f"SKIP duplicate: {filename} -> {duplicate_of}", flush=True)
            continue

        indexed_pages = 0
        chunk_count = 0
        started = time.time()
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                raw = page.extract_text() or ""
            except Exception:
                raw = ""
            text = clean_text(raw)
            if len(text) < 40:
                continue
            indexed_pages += 1
            for chunk_index, chunk in enumerate(split_text(text)):
                conn.execute(
                    "INSERT INTO chunks (text, doc_id, lgu, page, chunk_id) VALUES (?,?,?,?,?)",
                    (chunk, doc_id, meta["lgu"], page_number, chunk_index),
                )
                chunk_count += 1

        if indexed_pages == 0:
            status = "scanned_no_text"
            summary["scanned"].append(filename)
        elif indexed_pages < total_pages:
            status = "partial_text"
            summary["partial"].append(filename)
        else:
            status = "indexed"

        conn.execute(
            "INSERT INTO documents VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                doc_id,
                filename,
                meta["lgu"],
                meta["lgu_full"],
                meta["title"],
                meta["classification"],
                meta["year"],
                meta["overview"],
                total_pages,
                indexed_pages,
                chunk_count,
                status,
                None,
            ),
        )
        summary["documents"] += 1
        if indexed_pages > 0:
            summary["indexed_documents"] += 1
        summary["pages"] += total_pages
        summary["indexed_pages"] += indexed_pages
        summary["chunks"] += chunk_count
        elapsed = time.time() - started
        print(
            f"{filename}: {indexed_pages}/{total_pages} pages, "
            f"{chunk_count} chunks, {elapsed:.1f}s",
            flush=True,
        )

    conn.commit()
    conn.execute("CREATE INDEX idx_documents_lgu ON documents(lgu)")
    conn.commit()
    # Ship a single self-contained file (no -wal/-shm) so the server can open it read-only.
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.close()

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Database: {DB_PATH}")
    return summary


if __name__ == "__main__":
    try:
        build()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        raise
