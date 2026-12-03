# Katatagan AI — Current State and Roadmap

**Date:** 23 November 2026
**Purpose:** Record what the prototype does today, what it would take to become a reliable, wider-coverage service, and what each upgrade buys us, so the team can decide what to do next and in what order.
**Related:** `PROTOTYPE-REPORT-AND-RUN-GUIDE.md` (how it works today), `DEPLOYMENT-AND-INGESTION-DESIGN.md` (hosting and ingestion), `KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md` (production target), `PERSONA-OPTIONS-REPORT.md`.

---

## 1. Summary

The prototype already proves the core behaviour: **pick one city, ask in English or Filipino, and get an answer only from that city's documents, with every claim cited to a document and page.** It refuses honestly when the documents don't cover a question, and it has layered guardrails around the optional AI summary.

What it does **not** have yet falls into three groups:

1. **Content gaps.**
   - 22% of pages can't be read: 824 scanned pages, including all of Caloocan.
   - Only 8 NCR cities are covered.
   - The document list is hard-coded.
2. **Search quality limits.** Search matches **words, not meaning**: no embeddings, no vector database, no reranker. Filipino works only through a word list.
3. **Production foundations.** No permanent hosting, no ingestion pipeline, no evaluation set, no monitoring, and rate limits and caches that live in memory.

**Recommended order, by impact for effort:**

1. **OCR**, plus loading documents from a manifest instead of code
2. **A golden-set evaluation**, so every later change is measured
3. **Hybrid search** (keywords + embeddings) with a **reranker**
4. **Hosting and the ingestion pipeline** (see the deployment design)
5. **A meaning-level citation check**, page-image citations and a feedback loop

A bigger or newer AI model is **not** on the critical path. Most answer-quality problems today come from what gets *found*, not how it's *written*.

---

## 2. What we have now

### 2.1 Capability inventory

| Area | What the prototype does today | Status | Main limitation |
|---|---|---|---|
| **Documents** | 24 PDFs (23 unique), 3,718 pages, 8 NCR cities, from `data_inventory/` | Working | Fixed set; adding a document means editing code |
| **Text extraction** | `pypdf` reads the PDF text layer page by page | Working | **No OCR.** 824 pages (22%) are images with no text: Caloocan's whole profile, Makati's 2022 Annual Report, a Mandaluyong ordinance, and parts of 6 others |
| **Chunking** | Fixed ~1,200-character windows with 200 overlap, split at sentence or line breaks | Working | Ignores headings, sections and tables; a table row can become a "sentence" |
| **Search (retrieval)** | SQLite FTS5 keyword search ranked by BM25, hard-filtered to the selected city; top 5 pages | Working, fast (~10 ms), free | **Matches words, not meaning.** "Inundation" won't find "flooding". No synonyms beyond a short list. |
| **Embeddings / vector DB** | None | Not built | No semantic or cross-language matching |
| **Reranking** | None; BM25 order is final | Not built | The best passage isn't always in the top 5 |
| **Filipino support** | Language detection plus a ~90-word DRRM glossary mapping Filipino terms to English search words; Filipino reply templates; verified AI translation | Working | Words missing from the glossary don't match; translation is checked for citations and numbers only, not meaning |
| **Answer: extractive mode** | Copies the best prose sentences from retrieved pages, each with a citation | Working | Stiff wording; PDF artifacts (`thi s`, `d uring`) show through |
| **Answer: AI mode** | Groq `gpt-oss-120b` writes 2–5 cited bullets from the 5 retrieved passages only; five selectable personalities | Working; ~1–1.5 s, ~US$0.0005 per answer | English tone changes little between personalities |
| **Guardrails** | Scope check (other cities refused), topic filter, injection filter (English + Tagalog), Prompt Guard classifier, rate limits, grounding validator (citations, numbers, word overlap), fallback to extractive | Working; 34 automated checks | Grounding is checked by words and numbers, not meaning; rate limits and cache reset on restart |
| **Citations** | Document title + page per bullet; source cards with snippets | Working | No link to the actual PDF page or an image of it |
| **API** | Versioned `/api/v1` (chat, locations, PSGC resolve, health, stats), structured bullets, CORS allowlist, optional API keys, OpenAPI + Swagger playground | Working | No user accounts or per-partner quotas |
| **UI** | Liquid-glass web page: city selector, LLM toggle, personality dropdown, run details (tokens, speed, cost), deep links by PSGC | Working | Single-turn only (no follow-up questions); not checked on a real phone |
| **Hosting** | Runs locally; Vercel serves the page and API, but has no index yet | Partial | No permanent backend; nowhere to run ingestion |
| **Ingestion** | Manual: copy PDFs, run `build_index.py` | Manual | No upload page, review step or versioning |
| **Evaluation** | 34 behaviour checks (scope, refusals, citations, security) | Partial | **No golden set** measuring whether answers are *right* |
| **Monitoring** | In-memory usage counters; console logs | Minimal | No dashboards, alerts, audit trail or user feedback |

### 2.2 Today in numbers

| Metric | Value |
|---|---|
| Cities covered | 8 (NCR) |
| Searchable pages | 2,894 of 3,718 (77.8%) |
| Indexed chunks | 6,592 |
| Search time | ~10 ms |
| AI answer time | ~1–1.5 s (English), ~2–3 s (Filipino) |
| AI answer cost | ~US$0.0005 at paid rates (Groq free tier today) |
| Automated checks | 34, all passing |
| Measured answer accuracy | **Unknown.** There's no golden set yet. |

---

## 3. Future upgrades: what, why and trade-offs

Each upgrade below says what it is in plain terms, the problem it fixes, its advantages, its costs and risks, and its priority.

### 3.1 Content coverage

#### OCR (reading scanned pages)
- **What:** turn page images into text. Options: `ocrmypdf`/Tesseract (free, runs on our server) or AWS Textract (managed, better on tables, paid per page).
- **Fixes:** the 824 unreadable pages. Caloocan becomes answerable, and Makati's Annual Report and the Mandaluyong ordinance become searchable.
- **Advantages:**
  - **The biggest single coverage gain:** +22% of pages and one more city.
  - Needed for almost every future document, since LGU uploads are often scans.
- **Costs and risks:**
  - OCR text has errors, especially in tables, stamps and low-quality scans.
  - Pages should be tagged as OCR'd, with a confidence score, so citations can say "text from a scanned page".
  - Tesseract is free but slower; Textract costs roughly US$1–2 per 1,000 pages (check current pricing), so all 824 pages would cost about a dollar or two.
- **Priority: P0.**

#### Manifest-driven documents and an ingestion pipeline
- **What:** load documents from a manifest (the master tracker export) instead of a hard-coded list; later, an intake page and automatic worker (see the deployment design).
- **Fixes:** adding a document currently needs a developer to edit Python.
- **Advantages:** Erica can add documents; there's a review step for rights and sensitivity, versioning, duplicate detection and an ingest report.
- **Costs and risks:** some build effort; needs storage (S3) and a worker for the full version.
- **Priority: P0** (manifest), **P1** (full pipeline).

#### More cities, barangay-level and national documents
- **What:** expand beyond 8 NCR cities. The tracker already has a barangay inventory sheet (`5.2 Research Data Inventory (BG…)`). National documents (e.g. NDRRMC plans) would be a separate scope.
- **Advantages:** relevance for more NOAH users; barangay-level answers; national context.
- **Costs and risks:**
  - Each new source needs rights confirmation and metadata.
  - A larger corpus raises the bar for search quality, so embeddings and a reranker become more important.
  - National documents need a clear rule for when they may be cited alongside city documents.
- **Priority: P1–P2,** driven by the research team's collection progress.

### 3.2 Search quality (retrieval)

#### Embeddings and hybrid search
- **What:** an *embedding* turns each passage and each question into a list of numbers that represents its meaning, so passages that **mean** the same thing match even with different words. *Hybrid search* runs keyword search (BM25) and meaning search together and merges the results.
- **Fixes:**
  - synonym misses ("inundation" vs "flooding", "evacuation site" vs "evacuation center")
  - paraphrased questions
  - Filipino questions without glossary words
- **Advantages:**
  - **Better recall:** the right page shows up more often.
  - **Cross-language matching** with a multilingual model (e.g. BGE-M3, multilingual-E5, Cohere multilingual), so a Filipino question can match English text directly and the glossary becomes a backup rather than a requirement.
  - Keeps BM25's strengths on exact names, acronyms and numbers ("CAMANAVA", "CLUP 2016-2025").
- **Costs and risks:**
  - Embedding all 6,592 chunks is a one-time cost of a few cents with a hosted model, plus a tiny cost per question. A local model is free but needs more CPU/RAM on the server.
  - Changing the embedding model later means re-embedding everything.
  - Meaning search can surface "related but not answering" passages, which is why a reranker and the grounding check matter.
- **Priority: P1,** after the golden set exists so the gain can be measured.

#### Vector database
- **What:** where the embeddings are stored and searched.
  - Prototype step: `sqlite-vec`, an extension inside our existing SQLite file.
  - Production: **pgvector** in Postgres, already chosen in the architecture plan.
- **Advantages:**
  - **`sqlite-vec`:** no new service, and it ships with the same index file.
  - **pgvector:** real-time updates, filtering by city, barangay, year or document type in one query, and it scales to many more documents.
  - A dedicated vector database (Pinecone, Weaviate and similar) is **not** needed at our size.
- **Costs and risks:** Postgres brings the Aurora/RDS cost in the production plan (about US$98/month in the cost summary); `sqlite-vec` costs nothing extra.
- **Priority: P1** (`sqlite-vec`), **P2** (pgvector, with the move to Postgres).

#### Reranker
- **What:** a second model that re-reads the top ~20–30 candidates and orders them by how well each *answers* the question. Options: Cohere Rerank or a local cross-encoder such as `bge-reranker`.
- **Fixes:** good passages ranked 8th that never reach the answer; tables-of-contents and keyword-stuffed pages ranked too high.
- **Advantages:** usually the **largest precision gain per hour of work** in RAG systems; fewer irrelevant citations; better AI answers from the same model.
- **Costs and risks:** adds ~100–300 ms per question; a per-query fee if hosted, or CPU load if local.
- **Priority: P1,** together with hybrid search.

#### Section-aware chunking and table extraction
- **What:** split documents by headings and sections, keep tables as tables, and store the section title with each chunk.
- **Fixes:** chunks that cut mid-section; table rows turning into fake sentences; missing context (a bullet about "Barangay 12" without saying which program).
- **Advantages:** better passages for both search and the AI; citations can name the section ("CLUP, Chapter 6: Spatial Development Plan, p. 131").
- **Costs and risks:** PDF layouts vary widely; needs a layout parser such as Docling or Unstructured, or Textract's layout output. Re-chunking means re-indexing.
- **Priority: P1–P2.**

#### Richer filters (metadata and location)
- **What:**
  - Filter by document type (CLUP, DRRM Plan, ordinance), year, hazard type and barangay, in addition to city.
  - Resolve a map point (lat/lng from NOAH) to a city or barangay by point-in-polygon.
- **Advantages:** more precise answers ("ordinances only", "the latest plan"); direct support for NOAH's map context (the location-intelligence section of the architecture plan).
- **Costs and risks:** needs clean metadata (the tracker) and boundary data; PostGIS in Stage 2.
- **Priority: P2.**

### 3.3 Answer quality and trust

#### Golden-set evaluation
- **What:** 20–30 real questions per pilot city with the **correct pages and expected facts** written down by the research team, run automatically against every change.
- **Fixes:** today we can prove the system *behaves* safely, but not how often it's *right*.
- **Advantages:**
  - Turns "is embeddings better?" into a number: right page in the top 5, correct facts, refusal when it should refuse.
  - Catches regressions before testers do.
  - Gives evidence for NOAH and stakeholders.
- **Costs and risks:** needs research-team time to write and review questions, about 1–2 days for the first set; it must be maintained as documents change.
- **Priority: P0.** This is the measuring stick for everything in §3.2.

#### Meaning-level citation check (entailment)
- **What:** a second small model checks that each AI bullet is actually *supported* by its cited passage, not just sharing words and numbers.
- **Fixes:**
  - reversed meanings ("not prone" read as "prone")
  - exaggeration (the *"sobrang vulnerable"* example in the persona report)
  - mistranslations the current check can't see
- **Advantages:** stronger protection against confident but wrong summaries; it can also check Filipino translations against the English bullet.
- **Costs and risks:** one more model call (~0.3–1 s) and some cost per answer; occasional false rejections, which fall back to the extractive answer.
- **Priority: P1–P2.**

#### Page-image citations
- **What:** each citation links to the PDF page, or shows a thumbnail of it, with the passage highlighted.
- **Advantages:** users and reviewers can verify in one click, which is the strongest trust signal for DRRM content; especially valuable for OCR'd pages.
- **Costs and risks:** storing page images or serving PDFs requires the documents to be shareable, so this depends on the rights decision.
- **Priority: P2.**

#### User feedback and human review
- **What:** thumbs up/down and "report a problem" on each answer; a weekly review of flagged answers by the research team.
- **Advantages:** real-world error discovery; new golden-set questions; evidence of usefulness.
- **Costs and risks:** a place to store feedback, and a person to review it.
- **Priority: P1** (with the pilot).

### 3.4 Product and experience

| Upgrade | What it gives | Trade-offs | Priority |
|---|---|---|---|
| **Follow-up questions (multi-turn)** | "What about drainage?" after a flood question keeps context | Must re-run retrieval on the rewritten question; more tokens; harder to keep citations exact | P2 |
| **Streaming answers** | AI text appears word by word; feels faster | Validation currently checks the whole answer before showing it, so streaming needs a "validate then reveal" design | P2 |
| **Persona-voiced opening line** | Makes English answers feel casual (see the persona report) | Must stay fact-free so it can't add unchecked claims | P1 (small) |
| **Mobile and offline (PWA)** | Installable app; UI and document list work offline (a pattern from UPRI-NOAH's `cool-UP`) | Answers still need the server; needs a clear offline state | P2 |
| **Accessibility review** | Screen-reader labels, contrast, keyboard use | Small effort; should happen before public use | P1 |

### 3.5 Integration with NOAH

| Upgrade | What it gives | Dependency | Priority |
|---|---|---|---|
| **Deep link from NOAH** (`?psgc=…`) | One-click "Ask Katatagan about this area" | NOAH adds a link; our side is ready | P0 (the Katatagan side is done) |
| **Native rendering via the API** | Answers inside NOAH's own design | A hosted staging API + CORS + an API key; Seb's integration guide | P1 |
| **Embeddable widget** | A drop-in chat panel for NOAH pages | Small JS bundle calling `/api/v1` | P2 |
| **Map-point context** | NOAH sends lat/lng; Katatagan resolves the barangay | Boundary data, point-in-polygon | P2 |

### 3.6 Platform and operations

| Upgrade | Why it matters | Notes | Priority |
|---|---|---|---|
| **Permanent API hosting** (AWS Fargate) | A stable URL for testers and NOAH | Deployment design, Stage 1 | P1 |
| **Shared rate limits and cache** (Redis or DynamoDB) | Protects the LLM budget across instances and restarts | Required before the LLM is on at any public URL | P1 |
| **Monitoring** (CloudWatch, Langfuse) | Errors, latency, cost and answer traces | Alerts on error spikes and spend | P1 |
| **CI/CD + staging** | Tests run on every change; safe releases | GitHub Actions; run the 34 checks and the golden set | P1 |
| **Infrastructure as code** (Terraform or CDK) | Reproducible environments | Pick one | P2 |
| **LLM provider fallback** | Keeps AI answers available if Groq is down or rate-limited | Already configurable (OpenRouter backup); could become automatic failover | P2 |
| **AWS Bedrock option** | Single AWS bill, IAM access, no separate API keys | Procurement and governance choice, not an architecture requirement | P2 |

### 3.7 Governance and security

| Upgrade | Why it matters | Priority |
|---|---|---|
| **Rotate the prototyping API keys** | The keys were shared in chat during development | **P0** |
| **Document access labels** (public, internal, restricted) | Only approved, public documents in the public index; restricted ones isolated | P1 |
| **Rights confirmation workflow** | No document goes live without a person confirming it can be shared | P1 |
| **Personal-data scanning** (e.g. Amazon Macie) | Catch personal data before publishing (e.g. DROMIC reports) | P2 |
| **Data-sharing approval for the LLM** | Passages go to Groq when the AI is on | P0 (decision) |
| **Audit trail** | Who uploaded, approved and published what, and when | P1 |

---

## 4. Today vs. the target

| Dimension | Today | After P0–P1 | Production target (P2) |
|---|---|---|---|
| Readable pages | 77.8% | ~100% of current documents (with OCR) | All approved documents, with OCR confidence |
| Cities | 8 NCR | 8 NCR + pilot additions | Wider coverage + barangay level |
| Search | Keywords (BM25) | Hybrid: keywords + embeddings + reranker | Hybrid on pgvector, with metadata and location filters |
| Filipino | Glossary + verified translation | Multilingual embeddings; glossary as backup | Same, plus meaning-checked translation |
| Answer trust | Word/number grounding check | + golden-set scores, feedback | + meaning-level check, page-image citations |
| Adding documents | Developer edits code | Manifest from tracker → intake page | Intake page, review, automatic publish |
| Hosting | Local / Vercel without index | AWS Fargate pilot | Full AWS target (WAF, Aurora, Redis) |
| Measured accuracy | Unknown | Known per city (golden set) | Tracked over time with alerts |

---

## 5. Suggested roadmap

| Phase | Items | Why in this order |
|---|---|---|
| **Now (1–2 weeks)** | Rotate keys · OCR · manifest-driven documents · golden set v1 · Stage 0 demo hosting | Biggest coverage gain; establishes the measuring stick; gets a working URL |
| **Next (pilot, ~1 month)** | Hybrid search (`sqlite-vec`) + reranker, measured against the golden set · AWS Fargate hosting · shared rate limits · intake page + ingestion worker · feedback buttons · NOAH API integration | Improves *finding* the right page, which is today's main quality limit; makes the system operable by the research team |
| **Later (production)** | Postgres + pgvector + PostGIS · section-aware chunking · meaning-level citation check · page-image citations · follow-up questions · streaming · monitoring + IaC · wider coverage | Scales content and trust once the pilot shows value |

---

## 6. What we don't recommend (yet)

| Idea | Why not now |
|---|---|
| **Fine-tuning a model** | The problems are coverage and retrieval, not the model's writing. Fine-tuning is expensive, hard to update as documents change, and can't cite sources. |
| **Switching to a bigger or more expensive LLM** | Answers are limited by which passages are found; a bigger model writing from the same 5 passages gains little. Revisit after hybrid search and the golden set. |
| **A dedicated vector-database service** | At our size, `sqlite-vec` and then pgvector (already in the plan) are enough and cheaper. |
| **Knowledge graphs / GraphRAG** | High effort; useful for multi-hop questions across many documents, which is beyond the current scope. Revisit with a much larger corpus. |
| **Using map hazard layers as evidence** | The scope is document-only. Hazard maps are display context in NOAH, not citable text. |
| **Local, self-hosted LLM** | Hardware and operations cost outweigh API costs at pilot volume (about US$0.0005 per answer). |

---

## 7. Decisions needed

| Decision | Options | Recommendation |
|---|---|---|
| OCR engine | Tesseract (free) / AWS Textract (paid, better tables) | Start with Tesseract via `ocrmypdf`; use Textract for table-heavy documents if quality is poor |
| Embedding model | Hosted multilingual (OpenAI, Cohere, Bedrock Titan) / local (BGE-M3, E5) | Decide after the golden set; a multilingual model either way |
| Who writes the golden set | Research team / developers / both | Research team writes questions and correct pages; developers automate it |
| LLM data sharing | Approve Groq for public documents / restrict to Bedrock / no LLM on public URLs | Needs a project-lead decision before any shared deployment |
| Document rights | Confirm per source | Required before page-image citations or any public index |
