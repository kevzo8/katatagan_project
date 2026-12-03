# Katatagan AI — Deployment and Document Ingestion Design

**Date:** 23 November 2026
**Scope:** Hosting the prototype (UI + API), the pipeline that turns uploaded documents into searchable answers, the research team's upload workflow, and how this connects to the AWS target in `KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md` and `KATATAGAN-S3-STORAGE-LAYOUT.md`.
**Related:** `prototype_noah_rag/INTEGRATION-PLAYGROUND-GUIDE.md` (for the NOAH web developer), `prototype_noah_rag/API.md`.

---

## 1. Summary

**Why katatagan.vercel.app shows "Index not built":** the deployment is working. Vercel runs both the page and our FastAPI backend. What's missing is the **search index**, the file built from the LGU PDFs. We deliberately keep the PDFs and the index out of the public GitHub repo, because distribution rights aren't confirmed, so the deployed backend has nothing to search.

Live check (23 Nov):

- `/api/v1/health` → `ok: false`
- `/api/v1/locations` → `503 index_missing`
- No LLM key is configured on Vercel, which is good for now (see §3.3).

**Recommendation, in three stages:**

| Stage | When | Hosting | How documents get in | Who runs ingestion |
|---|---|---|---|---|
| **0. Demo** | This week | Page + API on Vercel. The index is a private file the API downloads at startup. | Erica: Google Drive + master tracker (what she does today) | Kevin runs one command |
| **1. Pilot** | When the UPRI AWS account is ready | API on AWS ECS Fargate; documents and index in S3; page on Vercel or S3 + CloudFront | Erica: a simple **Document Intake** page (upload + metadata form + status) | Automatic worker, with a human approval step |
| **2. Production** | After the pilot | The existing AWS target: Fargate + Aurora Postgres (pgvector/PostGIS) + Redis + WAF | Same intake page | Same worker, writing to Postgres |

The `/api/v1` contract stays the same across all three stages, so the NOAH integration Seb builds against Stage 0 keeps working in Stages 1 and 2.

---

## 2. Architecture at a glance

```mermaid
flowchart LR
  subgraph Research["Research team (Erica)"]
    E1[Intake page or Drive + tracker]
  end
  subgraph Storage["Private document storage (S3)"]
    I[incoming/] --> R[raw/] --> P[processed/] --> X[index/ versions + current.json]
    Q[quarantine/]
  end
  subgraph Worker["Ingestion worker"]
    W1[validate + dedupe] --> W2[extract text + OCR] --> W3[chunk + build index] --> W4[quality gate] --> W5[publish]
  end
  subgraph Serving["Serving"]
    API[Katatagan API /api/v1]
    UI[Katatagan page]
  end
  NOAH[NOAH frontend]
  LLM[(LLM provider, optional)]

  E1 -- upload --> I
  I --> W1
  W1 -- rejected --> Q
  W5 --> X
  X -- loads latest index --> API
  UI --> API
  NOAH -- deep link or API --> API
  API -. question + retrieved passages .-> LLM
```

**Design ideas that carry through every stage:**

1. **Documents never live in the code repo.** They live in private storage; the app only reads a published index.
2. **The API is read-only.** It loads a ready-made index and answers questions, so it can scale out or restart freely.
3. **Publishing is atomic and reversible.** Each ingestion run builds a *new* index version. The API switches only after the version passes a quality gate. Rolling back means pointing back to the previous version.
4. **A person approves before anything goes live.** Distribution rights and sensitivity are checked by a human, not inferred by the pipeline.

---

## 3. Hosting

### 3.1 Options compared

| Option | Good for | Limits for Katatagan |
|---|---|---|
| **Vercel (current)** | The page; a read-only API demo; automatic deploys from GitHub | Serverless functions: no persistent disk, 4.5 MB request-body limit (so no document uploads), short run times (no OCR or indexing), and in-memory rate limits and cache reset per instance. The Hobby plan is for personal, non-commercial use; an organisational project should use Pro. |
| **Container host** (Render, Railway, Fly.io) | A quick always-on API before AWS is available | Another vendor and bill; not the long-term plan |
| **AWS ECS Fargate** (planned) | The API and the ingestion worker; matches the existing cost plan and UPRI ownership | Needs the UPRI AWS account plus some setup (ALB/CloudFront, IAM) |
| **AWS Lambda** | Small scheduled jobs | Not suited to OCR or indexing runs or long LLM requests (already ruled out in the cost plan) |

### 3.2 Stage 0: make the Vercel demo work this week

1. **Build the index locally** (`python build_index.py`, about 1.5 min) from the PDFs in `data_inventory/`.
2. **Upload the index file** (`katatagan_demo.db`, about 10 MB) to private storage, e.g. a private S3 bucket or Vercel Blob. Upload only the index, not the PDFs.
3. **Small code change, not built yet:** if `KATATAGAN_INDEX_URL` is set, the API downloads the index to `/tmp` at cold start and checks its SHA-256 against `KATATAGAN_INDEX_SHA256`.
4. **Set those two environment variables** in Vercel and redeploy. The page and API then work at katatagan.vercel.app.

The simpler alternative is to make the GitHub repo **private** and commit the index. That's fewer moving parts, but the document text then lives in Git history permanently, so choose it only if the team is comfortable with that.

### 3.3 Before turning on the LLM on any public URL

- **Rate limits on Vercel are per instance and reset often.** They can't protect the LLM budget there. Move rate limiting to a shared store (Upstash Redis or Vercel KV on Vercel; ElastiCache Redis or DynamoDB on AWS) **or** put the demo behind access control first.
- **Store LLM keys as encrypted environment variables** (Vercel) or in Secrets Manager (AWS), never in the repo. `config.env` stays local.
- **Set `KATATAGAN_CORS_ORIGINS`** to the NOAH origins only, and **set `KATATAGAN_API_KEYS`** for any server-to-server caller.
- **Get approval for sending document passages to the LLM provider** (Groq). This applies to the public documents too.

### 3.4 Stage 1: pilot on AWS

```mermaid
flowchart TB
  U[Users / NOAH] --> CF[CloudFront + WAF]
  CF --> S3UI[Page: S3 static site or Vercel]
  CF --> ALB[ALB]
  ALB --> API1[API task: Fargate]
  ALB --> API2[API task: Fargate]
  API1 & API2 --> S3[(S3: index/current.json + versions)]
  API1 & API2 --> RED[(Redis or DynamoDB: rate limits + cache)]
  API1 & API2 --> SM[Secrets Manager: LLM keys]
  ERICA[Erica: Intake page] -- presigned upload --> S3IN[(S3: incoming/)]
  S3IN -- S3 event --> EB[EventBridge / SQS]
  EB --> WK[Ingestion worker: Fargate task]
  WK --> S3
```

**API:**

- The same `app.py` container, 1–2 Fargate tasks.
- On startup it downloads the index named in `s3://.../index/current.json`, then checks that pointer every few minutes and switches to a new version in place, with no restart and no downtime.
- **Region:** `ap-southeast-1` (Singapore), as in the cost plan.

**Shared state:** rate limits, the answer cache and usage stats move from memory to Redis (ElastiCache) or DynamoDB, so they hold across tasks and restarts.

**Rough monthly cost for a small pilot:** about US$50–90 (1–2 small Fargate tasks, ALB, a small Redis or DynamoDB, S3, CloudWatch, Secrets Manager), plus LLM usage at about US$0.0005 per AI answer. Treat this as an order of magnitude and confirm it in the AWS Pricing Calculator. The full production estimate is in the cost summary.

### 3.5 Stage 2: production target

This is unchanged from the existing plan:

- Aurora Serverless v2 Postgres with **pgvector** (semantic search) and **PostGIS** (location)
- Redis, CloudFront + WAF
- Langfuse/CloudWatch observability, Terraform or CDK

The SQLite index is replaced by Postgres tables, but the S3 layout, ingestion stages, intake page and `/api/v1` contract are all reused.

---

## 4. Document ingestion pipeline

### 4.1 Stages and statuses

Each document moves through clear statuses that Erica can see:

```mermaid
stateDiagram-v2
  [*] --> Uploaded
  Uploaded --> Validating
  Validating --> Quarantined: not a PDF / corrupt / duplicate / too large
  Validating --> NeedsReview
  NeedsReview --> Rejected: rights or sensitivity issue
  NeedsReview --> Processing: approved by reviewer
  Processing --> Ready: text + OCR + chunks built
  Ready --> Live: index published after the quality gate
  Live --> Superseded: newer version uploaded
  Quarantined --> [*]
  Rejected --> [*]
```

### 4.2 What each step does

| Step | What happens | Output (S3 prefix from the storage layout) |
|---|---|---|
| **Upload** | The browser uploads the file straight to S3 with a presigned URL, so it never passes through the API. The metadata form is saved alongside it. | `incoming/{batch_id}/{upload_id}/original.pdf` + `metadata.json` |
| **Validate** | Checks that the file really is a PDF, opens without errors and is under the size limit. Computes SHA-256 to catch exact duplicates (as with `1380900000_17.pdf` = `_13.pdf` today). Checks that the PSGC code is valid. | Moves to `raw/…` or `quarantine/…` with a `reason.json` |
| **Review (human)** | A reviewer confirms distribution rights, the accessibility level (public, internal or restricted) and that the metadata is correct. Restricted documents go to the separate restricted bucket and are never in the public index. | Status → `approved` |
| **Extract** | Text per page with `pypdf`. Pages with no text layer go to **OCR** (`ocrmypdf`/Tesseract; AWS Textract is optional). OCR adds the 824 currently unsearchable pages, including all of Caloocan. | `processed/{doc_id}/v{n}/parsed/` |
| **Chunk** | The current method: about 1,200-character chunks with 200 overlap, per page. Section-aware chunking comes later. | `processed/…/chunks/chunks.jsonl` |
| **Build index** | Rebuilds the SQLite FTS5 index from all `approved` documents. In Stage 2 this becomes upserts into Postgres. | `index/{build_id}/katatagan.db` |
| **Quality gate** | Runs the automated checks (the 34 smoke checks plus golden questions) against the new index. Fails if any answer cites the wrong LGU, a covered LGU loses coverage, and so on. | `index/{build_id}/report.json` |
| **Publish** | Updates `index/current.json` to point at the new build. API instances switch within minutes. To roll back, edit the pointer. | Status → `live` |
| **Report** | Per-document results: pages indexed, pages OCR'd, duplicates, warnings. Shown on the intake page and summarised for the team. | `reports/{yyyy}/{mm}/…` |

### 4.3 Where the app finds the documents

| Stage | Original PDFs | Document list (registry) | What the API reads |
|---|---|---|---|
| Today (local) | `data_inventory/` on a laptop | Hard-coded list in `build_index.py` | `data/katatagan_demo.db` |
| 0 (demo) | Google Drive (Erica's folders) | Master tracker, exported as a manifest CSV | Index downloaded from private storage at startup |
| 1 (pilot) | S3 `raw/` | `metadata.json` per document + a registry table in the index | `index/current.json` → latest build in S3 |
| 2 (production) | S3 `raw/` | Postgres `documents` table | Postgres (chunks + pgvector) |

Moving from the hard-coded list to a manifest is a small first code change (§7). It lets new documents be added without editing Python.

---

## 5. Erica's workflow (document intake)

### 5.1 Does Erica need a frontend?

- **Stage 0: no.** She keeps working exactly as she does now (Google Drive + master tracker). The tracker already has the right fields and phases: Identification → Validation → Finalization.
- **Stage 1: yes, a small one.** An intake page removes the developer from the loop and validates metadata at entry. It also shows status (which documents are live, which failed and why) and handles large files safely through direct-to-S3 upload. It should stay simple: one upload form, one status table, no dashboard.

### 5.2 Stage 0 steps (this week)

1. **Save the PDF** in the team's Katatagan Drive folder, named `{PSGC}_{NN}.pdf` (e.g. `1381300000_25.pdf`). This is the convention already in use.
2. **Fill the tracker row** in `5.1 Research Data Inventory (LGU)`. These columns matter most for ingestion:

   | Tracker column | Why the AI needs it |
   |---|---|
   | LGU ID (10-digit code) | Scopes the document to the right city (PSGC) |
   | Document ID / Final File Name | Links the row to the PDF |
   | Document Title, Year/Coverage | Shown in every citation |
   | Document Classification | Filtering and inventory answers |
   | Source Type, Issuing Agency, Data Link | Provenance |
   | **Accessibility Status** | Public, internal or restricted; decides whether it can be indexed |
   | **Finalization Status** | Only *Finalized* rows are ingested |

3. **Tell Kevin** (or, later, let the scheduled job notice) that new rows are Finalized.
4. Kevin exports the tracker to a manifest, downloads the new PDFs, runs `build_index.py`, checks the report and publishes the index.
5. Erica gets the ingest report: pages searchable, pages that need OCR, duplicates found.

### 5.3 Stage 1 steps (intake page)

1. **Sign in** to the intake page with a UP Google account (via Cognito or UP SSO). Only the research team has access.
2. **Choose the file** (or several) and fill the form. The fields mirror the tracker, with dropdowns where possible: LGU (searchable list showing name + PSGC), classification, year, source type, issuing agency, source link, accessibility level.
3. **Upload.** The file goes straight to S3; a progress bar shows upload status.
4. **Watch the status table:** *Validating → Needs review → Processing → Live* (or *Quarantined* / *Rejected* with a plain-language reason, e.g. "Duplicate of 1380900000_13.pdf").
5. **Open the ingest report** for each document. Example: "412 pages; 300 had text, 112 were OCR'd; 1,047 chunks; live since 14:05."
6. **Superseding:** uploading a new version of the same document replaces it in the index. The old version is kept in S3 for the record.

### 5.4 Alternative: keep Google Drive as the intake

A scheduled worker could sync from a Drive folder through a Google service account. That's familiar for Erica, but ownership, audit trails and permissions are harder to control, and it adds a second cloud. Recommended only as a bridge until the intake page exists.

---

## 6. Seb's integration path (summary)

Full guide: `prototype_noah_rag/INTEGRATION-PLAYGROUND-GUIDE.md`. In short:

- **Playground:** interactive API docs at `/api/v1/docs` (Swagger UI, with "Try it out" on every endpoint). It works locally today, and on any deployed URL once the index is in place.
- **Example responses:** `prototype_noah_rag/examples/` holds a real captured response for every answer type and error. Seb can build the NOAH UI against these before our hosting is final.
- **Two integration options:** a deep link (`?psgc=…`, about 1 hour of work) or API calls rendered natively in NOAH. The guide includes Angular code.
- **What we provide Seb:** a staging URL, his origin added to `KATATAGAN_CORS_ORIGINS` (e.g. `http://localhost:4200`), and an API key if he calls from a server.

---

## 7. Implementation plan

| # | Task | Owner | Stage | Size |
|---|---|---|---|---|
| 1 | Replace the hard-coded document list in `build_index.py` with a manifest (CSV exported from the tracker) | Kevin | 0 | S |
| 2 | Optional remote index (`KATATAGAN_INDEX_URL` + SHA-256 check) so Vercel or AWS can load a private index | Kevin | 0 | S |
| 3 | Decide on the Stage 0 index storage (private S3 or Vercel Blob, or a private repo) and get the demo URL working | Kevin + lead | 0 | S |
| 4 | Fill tracker *Accessibility* and *Finalization* columns for the 23 current documents | Erica | 0 | S |
| 5 | Agree a staging URL and CORS/API-key setup with Seb; share the playground guide | Kevin + Seb | 0 | S |
| 6 | Add OCR to the pipeline (`ocrmypdf`) and re-index; Caloocan becomes answerable | Kevin | 0–1 | M |
| 7 | UPRI AWS account: S3 buckets per the storage layout, IAM roles, Secrets Manager | UPRI IT + Kevin | 1 | M |
| 8 | Containerise `app.py` and deploy on Fargate with the index pointer and hot-swap | Kevin | 1 | M |
| 9 | Ingestion worker (validate → extract/OCR → chunk → index → gate → publish) as a Fargate task triggered by S3 events | Kevin | 1 | L |
| 10 | Intake page (sign-in, upload form, status table, ingest report) | Kevin (or Seb, if NOAH styling is wanted) | 1 | M |
| 11 | Move rate limits, cache and stats to Redis or DynamoDB | Kevin | 1 | S |
| 12 | Migrate the index to Postgres + pgvector; add semantic search | Team | 2 | L |

S = under a day, M = a few days, L = about a week or more.

---

## 8. Security and governance

- **Rights first.** Nothing becomes `live` without a human confirming distribution rights and accessibility. Restricted documents (e.g. ones containing personal data) use a separate bucket and are never in the public index.
- **Private by default.** Buckets block public access; uploads use short-lived presigned URLs; the index is fetched with credentials.
- **Keys:**
  - LLM keys live in encrypted environment variables (Vercel) or Secrets Manager (AWS).
  - The API never returns keys, and the smoke tests check this.
  - **The Groq and OpenRouter keys pasted during prototyping should be rotated before any shared deployment.**
- **Public API exposure:** CORS allowlist plus API keys for servers, and a shared-store rate limit before the LLM is enabled. CORS and origin checks stop other websites, not scripts, so budget protection comes from rate limits and daily caps.
- **Audit:** S3 versioning, CloudTrail data events and per-run ingest reports give a record of what was published and when.

---

## 9. Decisions needed

| Decision | Options | Recommendation |
|---|---|---|
| Stage 0 index storage | Private S3 / Vercel Blob / private repo | Private S3 (or Blob) with SHA-256 check; keep the repo public and document-free |
| LLM on the public demo? | Off / on with shared rate limit / on behind access control | **Off** until a shared rate limit or access control is in place |
| Vercel plan | Hobby / Pro | Pro if the demo is used by the organisation (Hobby is non-commercial) |
| Intake | Intake page / Google Drive sync | Drive + tracker for Stage 0; intake page for the pilot |
| Who approves documents | Erica / research lead / both | Erica prepares, the research lead approves (two-person check) |
| AWS account | UPRI-owned (planned) | Confirm owner, region (`ap-southeast-1`) and budget alert |
