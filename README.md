# Katatagan AI — Location-Scoped RAG Prototype

A working prototype of Project Katatagan's document assistant. Pick one NCR LGU and ask a question in English or Filipino; answers come only from that LGU's disaster-risk documents, and every claim cites a document and page.

> **Prototype — not an official NOAH product.** Answers are not validated DRRM guidance. Verify every citation.

- **App and API:** [`prototype_noah_rag/`](prototype_noah_rag/). Start with its [README](prototype_noah_rag/README.md); the integration guide for NOAH developers is [API.md](prototype_noah_rag/API.md).
- **Full report and run guide:** [PROTOTYPE-REPORT-AND-RUN-GUIDE.md](PROTOTYPE-REPORT-AND-RUN-GUIDE.md)
- **Original build brief:** [CLAUDE-OPUS-PROTOTYPE-PROMPT.md](CLAUDE-OPUS-PROTOTYPE-PROMPT.md)

## Quick start

```powershell
cd prototype_noah_rag
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy config.env.example config.env      # optional: add an LLM key to enable AI summaries
python build_index.py                   # needs the source PDFs in ..\data_inventory (not in this repo)
.venv\Scripts\python app.py             # http://127.0.0.1:8790  ·  API docs: /api/v1/docs
```

## What is not in this repository

- **Source PDFs (`data_inventory/`)** and the generated index. Distribution rights for the LGU documents haven't been confirmed, and some files exceed GitHub's size limit.
- **`config.env`**, which holds API keys. Only the keyless `config.env.example` is committed.
- **Internal planning material:** trackers, progress reports, ticket exports and repository analyses.
