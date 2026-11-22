# Claude Opus 5.5 Prompt: Katatagan Location-Scoped RAG Prototype

Copy everything below the line into Claude. It is self-contained.

---

You are a senior full-stack engineer building a **working local prototype** for a disaster-risk document chatbot. Do not over-engineer it. The demo is the goal.

## Context

Project Katatagan is an AI component for Project NOAH. The first user-facing demo must be a **working chatbot with a scoped location**: the user selects one NCR LGU, asks a question, and gets an answer only from that LGU's indexed PDFs, with document and page citations.

The documents are already downloaded locally:

```text
C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\data_inventory
```

The inventory contains:

- 24 PDFs
- 23 unique documents; `1380900000_17.pdf` is byte-identical to `1380900000_13.pdf`
- 3,718 unique pages
- 2,894 pages with extractable text (77.8%)
- 8 NCR LGUs: Caloocan, Makati, Mandaluyong, Manila, Marikina, Navotas, Parañaque, Quezon City
- A master tracker: `[UPRI-KS] Project Katatagan Master Tracker.xlsx`
  - Relevant sheet: `5.1 Research Data Inventory (L`
  - Use it for metadata if convenient, but a static filename-prefix mapping is acceptable for the demo.

Known scanned PDFs with no text layer:

- `1380100000_01.pdf` - Caloocan Ecological Profile, 401 pages
- `1380300000_04.pdf` - Makati Annual Report 2022, 56 pages
- `1380500000_09.pdf` - Mandaluyong Ordinance No. 475, S-2011, 55 pages

Partially scanned PDFs:

- `1380500000_05.pdf`, `1380500000_06.pdf`, `1380500000_07.pdf`, `1380500000_08.pdf`, `1380700000_11.pdf`, `1381300000_22.pdf`

Do not silently pretend scanned documents were indexed. Report them in the UI.

## Hard Constraints

1. **Local only.** No cloud services, no external API calls, no API keys.
2. **No LLM required.** Build an extractive retrieval chatbot. Do not install PyTorch, Transformers, LangChain, Chroma, FAISS, or Ollama for this demo.
3. **Minimal dependencies.** Python 3.13 standard library plus `pypdf` (and `openpyxl` only if you parse the tracker). Use SQLite FTS5 for retrieval.
4. **Do not modify** anything inside `data_inventory`. Read only.
5. **Do not copy NOAH source code.** This is a new prototype, not a fork.
6. **No fabricated citations.** Every cited page must come from the index.
7. **One LGU at a time.** The selected location is a hard retrieval filter, not a soft hint.
8. **Demo honesty.** Label it "Prototype — not an official NOAH product." Do not claim the answers are validated DRRM guidance.
9. **Use UTF-8.** Spell `Parañaque` correctly.
10. **No secrets or personal data.**

## Deliverable

Create or use this folder:

```text
C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\prototype_noah_rag
```

It must contain:

```text
prototype_noah_rag/
  build_index.py
  server.py
  static/
    index.html
  data/
    katatagan_demo.db      # generated
  README.md
  eval_questions.md
  smoke_test.py
```

A working reference implementation may already exist at that path. **Inspect it first.** If it exists, run it, test it, and improve only what is broken. Do not rebuild from scratch just to match your own style.

## Build Requirements

### 1. Indexer: `build_index.py`

- Read every PDF in `..\data_inventory`.
- Map each filename prefix to an LGU and metadata:

```text
1380100000 -> Caloocan
1380300000 -> Makati
1380500000 -> Mandaluyong
1380600000 -> Manila
1380700000 -> Marikina
1380900000 -> Navotas
1381000000 -> Parañaque
1381300000 -> Quezon City
```

- Skip exact duplicates using SHA-256.
- Extract text page by page with `pypdf`.
- Skip pages with fewer than 40 characters.
- Split each page into overlapping chunks:
  - ~1,200 characters
  - ~200 characters overlap
  - Prefer sentence/newline boundaries
- Create SQLite FTS5 index with `unicode61` tokenizer.
- Store:
  - `documents`: doc_id, filename, lgu, title, classification, year, pages, indexed_pages, chunks, status, duplicate_of
  - `chunks`: text, doc_id, lgu, page, chunk_id
- Statuses: `indexed`, `partial_text`, `scanned_no_text`, `duplicate`.
- Print a summary: documents, searchable documents, pages, searchable pages, chunks, scanned files.

### 2. Server: `server.py`

Use Python standard library only:

- `http.server.ThreadingHTTPServer`
- `sqlite3`
- `json`
- `re`

Bind to `127.0.0.1:8765` only.

Endpoints:

- `GET /` -> `static/index.html`
- `GET /api/health` -> `{"ok": true}`
- `GET /api/locations` -> list of LGUs with document/page/chunk counts
- `POST /api/chat` -> `{ "location": "Navotas", "question": "..." }`

Chat behavior:

1. Validate location and question (max 500 characters).
2. If the question names a different LGU, return a **scope refusal**:
   - "You selected Navotas City. I only search Navotas City documents. Switch to Makati City to ask that."
3. If the question is about "what documents are available", return an inventory answer.
4. If the question has no disaster/DRRM/land-use term, return an **out-of-scope refusal**. Do not let "capital of France" match "capital outlay".
5. Search FTS5 with an `OR` query of sanitized terms.
6. Filter by `lgu = ?` in SQL.
7. Fall back to `LIKE` if FTS returns nothing.
8. Return top 5 unique doc/page results.
9. Build an extractive answer from the best 2-3 prose sentences.
10. Filter out table rows, all-caps column dumps, and table-of-contents lines.
11. Include source cards: title, page, year, snippet.
12. If no results, refuse honestly and mention scanned documents when relevant.
13. Add a short disclaimer: "Extractive retrieval demo only. Verify against the cited page."

Do not generate an answer without sources. Do not cite a page that is not in the retrieved rows.

### 3. UI: `static/index.html`

Single file, no build step, no CDN required. Use the existing visual style if the reference prototype exists.

Required:

- Left sidebar with "Katatagan RAG" branding
- LGU dropdown (default to Navotas if it has searchable docs)
- Scope panel: X of Y documents searchable, indexed pages, warning for scanned/duplicate docs
- Main chat area
- Suggested question chips:
  - What documents are available for this LGU?
  - What flood hazards are documented?
  - What drainage or flood-control projects are mentioned?
  - What DRRM plans or ordinances exist?
  - What land-use issues affect disaster risk?
- Input + Send button
- Source cards with expandable snippets
- Clear "Prototype" badge and footer: "Local demo only. Not an official NOAH product. Verify every citation."
- Responsive layout for a laptop demo

No map yet. The location selector is the scope control. A "View on NOAH map" deep link is a later step, not part of this prototype.

### 4. README: `README.md`

Include:

- What the demo does
- Data coverage table per LGU
- Scanned/partial/duplicate list
- Run commands
- 8-10 question demo script
- What is real vs. what is a shortcut
- Limitations
- Next steps: OCR, section-aware chunking, embeddings/reranker, LLM answer layer, golden-set evaluation, access labels

### 5. Eval: `eval_questions.md`

Create `eval_questions.md` with the 12 acceptance questions (or equivalent coverage):

- Navotas flood hazards
- Navotas drainage projects
- Navotas DRRM plans/ordinances
- Navotas land-use risk
- Navotas document inventory
- Makati DRRM plans
- Makati out-of-domain question
- Makati question about Navotas (scope refusal)
- Caloocan flood hazards (scanned refusal)
- Caloocan document inventory
- Quezon City flood hazards
- Quezon City population question

## Acceptance Tests

Run the server and test through HTTP, not just by importing functions.

```powershell
cd "C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\prototype_noah_rag"
python build_index.py
python server.py
```

Then verify:

1. `GET /` returns the chat UI.
2. `GET /api/locations` returns all 8 LGUs.
3. Navotas + "What flood hazards are documented?" returns at least one Navotas source with a page number.
4. Navotas + "What drainage or flood-control projects are mentioned?" returns drainage/flood-control passages.
5. Makati + "What DRRM plans or ordinances exist?" returns Makati sources.
6. Makati + "What about Navotas flood hazards?" returns a scope refusal, no sources.
7. Caloocan + "What hazards are documented?" returns a scanned-document refusal, no fabricated answer.
8. Marikina + "What is the capital of France?" returns an out-of-scope refusal, no sources.
9. No answer ever cites a different LGU.
10. The UI shows the selected LGU in the header and scope panel.
11. The source cards match the citations in the answer.

Report the exact test commands and the observed results.

## What Not to Build

- No authentication
- No user accounts
- No Docker
- No cloud deployment
- No vector database
- No LLM API
- No OCR yet
- No map integration yet
- No NOAH frontend fork
- No claim of official NOAH endorsement

## Final Response Format

When done, report:

1. Files created or changed
2. Data coverage summary
3. Exact commands to run
4. Acceptance test results
5. Known limitations
6. The single next step that would most improve answer quality

Keep the working demo small, honest, and demo-ready.
