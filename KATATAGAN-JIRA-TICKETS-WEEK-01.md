# Katatagan AI - Jira Tickets for Week 1

**Owner:** Kevin Vega  
**Project:** Project NOAH - Katatagan AI Component  
**Period:** November 3-8, 2026  
**Purpose:** Paste-ready Jira tickets for the Week 1 board. Each feature includes functional requirements, non-functional requirements, and an implementation approach.

## How to use

1. Create the epic first.
2. Create the six features under the epic.
3. Create the Week 1 subtasks under the matching output file and feature.
4. Set the Week 1 subtasks to **Done**; leave the features in **To Do** or **In Progress**.
5. Adjust the labels and story points to match your Jira project.

## Week 1 output map

| Markdown file | Covers | Tasks |
|---|---|---|
| `KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md` | Research, scope, RAG design, schemas, retrieval, citations | 5 |
| `KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md` | AWS deployment, cost model, local hardware comparison | 2 |
| `KATATAGAN-S3-STORAGE-LAYOUT.md` | S3 buckets, prefixes, lifecycle, and security | 1 |
| `NOAH-WEBSITE-TECH-STACK-AND-INTEGRATION.md` | Stack evidence, location handoff, and integration contract | 3 |
| `weekly-reports/WEEK-01-2026-11-03.md` | Week 1 report and proof links | 1 |

> The GFS comparison was an internal personal reference and is intentionally not a Jira ticket.

---

# EPIC

## Katatagan AI Pilot

**Issue type:**  
Epic

**Status:**  
In Progress

**Priority:**  
High

**Labels:**  
`katatagan`, `pilot`, `noah`

**Description:**  
Deliver the pilot Katatagan AI component for Project NOAH: a document-grounded, location-aware disaster Q&A assistant with citations, document validation, and a low-cost deployment suitable for a public university project.

**Outcome:**  
A pilot-ready RAG service that answers DRRM questions using vetted documents, shows sources, refuses unsupported questions, and can be reached from the NOAH website with location context.

**Acceptance criteria:**  
At least one end-to-end pilot workflow runs with vetted documents, visible citations, explicit refusal behavior, and location context; the deployment and cost plan are approved for the pilot phase.

---

# FEATURES

## Document-grounded disaster Q&A chat

**Issue type:**  
Feature

**Status:**  
To Do

**Priority:**  
High

**Epic:**  
Katatagan AI Pilot

**Labels:**  
`rag`, `chat`, `ai-pipeline`

**User story:**  
As a resident or LGU user, I want to ask a plain-language disaster question for a specific location, so that I can get a clear answer grounded in trusted documents.

**Description:**  
Provide a chat experience where the user asks about hazards, disaster history, preparedness, or DRRM rules. The system resolves the location, retrieves relevant document chunks, generates an answer, and returns citations. If the knowledge base does not contain enough evidence, the system refuses or asks a clarifying question.

**Functional requirements:**  
- Accept a question, optional location, and locale from the chat UI.
- Resolve the location to a PSGC code and show the resolved location before answering.
- Retrieve candidate chunks from approved documents only, then rerank them.
- Generate a structured answer with citations, source cards, and a request ID.
- Refuse when evidence is insufficient and ask for clarification when the question or location is ambiguous.
- Let the user submit helpful/not-helpful feedback without exposing personal data.

**Implementation approach:**  
Build a separate chat front end that calls a FastAPI `/v1/chat` endpoint. The orchestrator resolves location, runs hybrid retrieval, reranks, builds the prompt, calls the selected LLM, verifies citations, and streams the answer. Use PostgreSQL full-text search plus pgvector for the pilot, and add Redis for exact and semantic cache. Keep the UI framework-agnostic so it can run in a new tab or inside an iframe.

**Non-functional requirements:**  
- **Accuracy:** Every factual answer must include at least one citation or an explicit refusal.
- **Performance:** p95 first token within 3 seconds and p95 complete answer within 10 seconds at pilot load.
- **Reliability:** 99.0% monthly availability for the pilot.
- **Scope:** The assistant must not use hazard-map pixels, rasters, or live sensor readings as answer evidence.
- **Security:** Prompt-injection and jailbreak attempts must not bypass the document-only rule or expose system prompts.
- **Usability:** The chat must be keyboard accessible and usable at a 360 px mobile width.
- **Privacy:** Precise location and full chat text must not be written to default logs.

**Acceptance criteria:**  
- A user can submit a question with a location and receive an answer with source cards.
- An unsupported question returns a clear refusal instead of a fabricated answer.
- Every citation opens or identifies the source document, page or section, and date.

---

## Document ingestion and validation pipeline

**Issue type:**  
Feature

**Status:**  
To Do

**Priority:**  
High

**Epic:**  
Katatagan AI Pilot

**Labels:**  
`ingestion`, `documents`, `validation`

**User story:**  
As a knowledge-base administrator, I want to ingest, validate, and version documents, so that only approved and current documents are searchable.

**Description:**  
Build the pipeline that accepts raw documents, stores them immutably, extracts text and metadata, runs OCR when needed, creates chunks and embeddings, and registers each document in PostgreSQL. Documents remain unsearchable until a validator approves them. Failed or suspicious documents go to quarantine with a reason.

**Functional requirements:**  
- Accept document uploads through an admin UI, API, or CLI.
- Compute a SHA-256 checksum and reject duplicate uploads unless a new version is requested.
- Store the original document in `raw/` and preserve the source, owner, date, license, and version.
- Parse PDF, DOCX, and HTML; fall back to OCR for scanned PDFs.
- Extract location scope, document type, publisher, and publication date.
- Chunk the document, create embeddings, and register the document and chunks in PostgreSQL.
- Require explicit validator approval before a document becomes searchable.
- Support rejection, quarantine with a reason, reprocessing, re-embedding, and version rollover.
- Show batch status, failed documents, and retry actions to the administrator.

**Implementation approach:**  
Use an S3 upload event or admin API to enqueue an SQS job. A Fargate worker downloads the raw file, parses it with PyMuPDF or Docling, uses Tesseract for OCR fallback, writes parsed artifacts to `processed/`, creates chunks, embeds with Titan Text Embeddings V2, and updates the PostgreSQL registry. Use the checksum and document version for idempotency. Write a manifest for every stage and keep failed items in quarantine.

**Non-functional requirements:**  
- **Data integrity:** Raw documents must be immutable; processed artifacts must be rebuildable from raw.
- **Idempotency:** Re-running an ingestion job must not duplicate documents or chunks.
- **Scale:** The design must support 10,000 validated documents for the pilot cost model.
- **Throughput:** The first production ingestion window must handle 100-500 validated documents.
- **Auditability:** Every state change must record who changed it, when, and why.
- **Security:** Documents that may contain personal data must use a separate restricted bucket and KMS key.
- **Recoverability:** Failed documents must be quarantined with a machine-readable reason and retryable.
- **Format support:** PDF, DOCX, and HTML at minimum; scanned PDFs require OCR fallback.

**Acceptance criteria:**  
- A document can move from upload to approved and searchable with an audit trail.
- Re-running the same document does not create duplicates.
- A failed parse is quarantined and does not appear in retrieval.
- Only approved documents are returned by the retriever.

---

## Location-aware retrieval and WebGIS handoff

**Issue type:**  
Feature

**Status:**  
To Do

**Priority:**  
High

**Epic:**  
Katatagan AI Pilot

**Labels:**  
`location`, `webgis`, `psgc`

**User story:**  
As a NOAH user, I want the chat to use the location I selected in WebGIS, so that answers are relevant to my barangay, city, or province.

**Description:**  
Accept a location payload from the NOAH front end or a deep link, resolve it to the Philippine Standard Geographic Code hierarchy, disambiguate when needed, and use it to filter and rank documents. Map layers may be shown to the user as context, but they are not evidence.

**Functional requirements:**  
- Accept latitude/longitude, PSGC, display name, and viewport from a URL, `postMessage`, or manual selector.
- Resolve coordinates and names to the PSGC hierarchy: region, province, city or municipality, and barangay.
- Ask the user to confirm the province or city when a barangay name is ambiguous.
- Show the resolved location above the answer and allow the user to change it.
- Filter and boost approved documents by PSGC and nearby administrative areas.
- Support manual search by barangay, city, or province when geolocation is unavailable.
- Explain when no documents cover the selected location instead of inventing an answer.
- Keep map layers and sensor values out of the prompt and citation set.

**Implementation approach:**  
Store the PSGC reference hierarchy in PostgreSQL with PostGIS geometry. Build a location resolver that handles coordinates, PSGC input, and free-text names, with a confidence score and disambiguation step. Pass only the resolved location and filter fields into retrieval. Expose the handoff as a deep link and a `postMessage` contract from the Angular NOAH app.

**Non-functional requirements:**  
- **Accuracy:** PSGC resolution must reach at least 95% on the golden location set.
- **Performance:** p95 location resolution must be within 500 ms.
- **Disambiguation:** Ambiguous barangay names must trigger a confirmation step; the system must not silently guess.
- **Privacy:** Precise coordinates must not be stored in default logs or exposed in referrer URLs.
- **Integration:** The handoff must work from the Angular NOAH app without CORS errors.
- **Scope:** No map raster, tile, or sensor value may be cited as document evidence.
- **Resilience:** If location resolution fails, the user must be able to select a location manually.

**Acceptance criteria:**  
- A location selected in NOAH is visible and correct in Katatagan.
- An ambiguous location asks the user to confirm the province or city.
- A failed location lookup falls back to manual selection.
- Answers use location to filter documents, not to invent facts.

---

## Citation and refusal transparency

**Issue type:**  
Feature

**Status:**  
To Do

**Priority:**  
High

**Epic:**  
Katatagan AI Pilot

**Labels:**  
`citations`, `trust`, `safety`

**User story:**  
As a user, I want to see the sources and dates behind an answer, so that I can verify it and judge whether it is current.

**Description:**  
Return structured citations for every factual claim, verify that cited chunks support the answer, and refuse when evidence is insufficient. Show source title, publisher, date, page or section, URL, and a short excerpt. Never fabricate a citation.

**Functional requirements:**  
- Build citations only from chunk metadata stored in the document registry.
- Include `doc_id`, version, title, publisher, publication date, page or section, URL, and excerpt.
- Show source cards below the answer and link each factual claim to its source.
- Show the document date and freshness warning for older sources.
- Run a citation verifier before returning the answer.
- Remove unsupported citations and regenerate the answer when support is weak.
- Refuse the answer when no approved chunk supports the factual claims.
- Show a short refusal reason and, when possible, the nearest useful next step.
- Record citation coverage and `request_id` for evaluation.

**Implementation approach:**  
Define a structured answer schema with claims and citation IDs. The verifier maps each claim to the retrieved chunks, checks entailment or lexical support with a small model or rules, and rejects unsupported claims. Keep citation IDs tied to the registry so the model cannot invent a source. Render citations from structured data rather than free-form model text.

**Non-functional requirements:**  
- **Coverage:** 100% of factual claims must have at least one citation or the answer must be revised or refused.
- **Traceability:** Every citation must map to a `doc_id`, version, chunk, and page or section.
- **Freshness:** The answer must show document dates so users can judge staleness.
- **Validation:** The citation verifier must run before the answer is returned.
- **Performance:** Citation verification must add no more than 300 ms at p95.
- **Reliability:** Dead or unreachable citation links must be flagged in the admin view.
- **Safety:** The model must not be able to invent a `doc_id` or URL that is not in the registry.

**Acceptance criteria:**  
- A normal answer shows at least one source card with title, publisher, date, and excerpt.
- An answer with no supporting chunk is refused.
- A citation that cannot be verified is removed and the answer is revised or refused.
- No map layer or sensor reading appears as a citation.

---

## NOAH-integrated chat entry point

**Issue type:**  
Feature

**Status:**  
To Do

**Priority:**  
High

**Epic:**  
Katatagan AI Pilot

**Labels:**  
`integration`, `frontend`, `angular`

**User story:**  
As a NOAH user, I want to open Katatagan from the NOAH website without losing my selected location, so that I can ask questions in context.

**Description:**  
Add a Katatagan entry point to the NOAH experience. Support a deep link first, then an optional iframe or side panel. The NOAH Angular app passes location through a URL payload or `postMessage`. Katatagan remains a separate app and does not fork or rewrite the WebGIS.

**Functional requirements:**  
- Add a Katatagan button or panel entry point to the NOAH interface.
- Pass the selected location, question, and locale into the chat.
- Keep the location in sync when the user changes it in NOAH.
- Support a full-page deep link and an optional embedded panel.
- Handle panel ready, resize, close, and error events.
- Return the user to the same NOAH view when the chat closes.
- Fall back to a new tab when iframing is blocked or unsupported.
- Keep the current NOAH map and WebGIS behavior unchanged.

**Implementation approach:**  
Start with a deep link that accepts a short-lived location payload or a location token. Add an Angular wrapper that embeds the chat in an iframe and uses `postMessage` with strict origin checks. Serve Katatagan under the NOAH domain through a reverse proxy such as `/katatagan/` to avoid CORS. Set CSP `frame-ancestors` for the NOAH origin and keep all API keys server-side.

**Non-functional requirements:**  
- **Performance:** The chat panel must load in 3 seconds or less on a typical mobile connection.
- **Compatibility:** The integration must work with the existing Angular NOAH front end.
- **Security:** No CORS wildcard; allowlist `https://noah.up.edu.ph`. Use CSP `frame-ancestors` if iframing.
- **Least privilege:** Katatagan must have no write access to NOAH systems during the pilot.
- **Resilience:** If the Katatagan API is down, the panel must show a clear retry state.
- **Usability:** The entry point must be keyboard accessible and usable on mobile.
- **Secrets:** No API keys or model credentials may be exposed to the browser.
- **Fallback:** If iframes are prohibited, a new-tab deep link must still work.

**Acceptance criteria:**  
- A user can open Katatagan from NOAH in one click.
- The selected NOAH location appears in Katatagan.
- No CORS or CSP errors appear in the browser console during the flow.
- A new-tab fallback works without the iframe.
- The integration does not require a WebGIS rewrite.

---

## Pilot operations, cost, and quality evaluation

**Issue type:**  
Feature

**Status:**  
To Do

**Priority:**  
Medium

**Epic:**  
Katatagan AI Pilot

**Labels:**  
`observability`, `cost`, `evaluation`

**User story:**  
As a project owner, I want to monitor quality, latency, errors, and cost, so that the pilot stays reliable and affordable.

**Description:**  
Instrument the pilot with request IDs, latency and error metrics, cost tracking, and a golden-set evaluation harness. Track cost per query, per 1,000 queries, and per 1,000 monthly active users. Use the results to tune retrieval, model routing, and cache behavior.

**Functional requirements:**  
- Emit a `request_id` for every chat request and propagate it through retrieval, model calls, and logs.
- Capture latency, token usage, model used, cache hit or miss, retrieval count, and citation coverage.
- Show a dashboard for traffic, p95 latency, errors, citation coverage, and daily cost.
- Track cost per query, per 1,000 queries, and per 1,000 monthly active users.
- Capture helpful and not-helpful feedback against the request ID.
- Run the golden-set evaluation on demand and on a schedule.
- Produce a report with retrieval quality, citation coverage, refusal rate, and latency.
- Alert when error rate, latency, or cost crosses a threshold.
- Let an administrator review low-quality answers and the documents used.

**Implementation approach:**  
Use structured JSON logs and CloudWatch metrics; add Langfuse for LLM traces if approved. Tag model calls and AWS resources so cost can be attributed per environment. Build the golden set as versioned JSON or CSV, run it through the same chat API, and store evaluation reports in S3. Add a scheduled CI or ECS task for weekly evaluation runs.

**Non-functional requirements:**  
- **Observability:** 100% of requests must carry a request ID across API, retrieval, and model calls.
- **Monitoring:** Dashboards must show p95 latency, error rate, citation coverage, and cost per query.
- **Alerting:** Alert when error rate exceeds 5%, p95 latency exceeds 10 seconds, or monthly cost exceeds 120% of budget.
- **Evaluation:** The golden set must grow to at least 50 questions before pilot launch.
- **Retention:** Default logs must exclude PII and retain only the minimum needed for debugging.
- **Availability:** 99.0% monthly availability target for the pilot.
- **Cost control:** The pilot must stay within the USD 250-400/month planning range or trigger a review.

**Acceptance criteria:**  
- A dashboard shows latency, errors, citation coverage, and daily cost.
- Every answer can be traced by `request_id`.
- The golden-set run produces a repeatable quality report.
- A budget or error alert fires in a test scenario.

---

# WEEK 1 TASKS - DONE

## Output: `KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

### Research NOAH, UPRI, and DRRM source landscape

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Document-grounded disaster Q&A chat

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `research`, `sources`

**Output file:**  
`KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

**Description:**  
Review the Katatagan deck and the official timeline. Research Project NOAH, UPRI, NOAH WebGIS, DROMIC, PAGASA, PHIVOLCS, and NDRRMC source categories. Identify candidate document sources, access constraints, and cost drivers.

**Acceptance criteria:**  
Source categories, constraints, and assumptions are documented in the architecture plan and ready for Week 2 review.

---

### Define scope, assumptions, limitations, and stakeholder questions

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Document-grounded disaster Q&A chat

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `requirements`, `scope`

**Output file:**  
`KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

**Description:**  
Document the document-only rule, the WebGIS location-handoff interpretation, explicit exclusions, limitations, and assumptions. Draft the stakeholder questions needed before build, including pilot LGUs, mandatory document types, validation ownership, DROMIC privacy, language, latency, volume, and post-engagement ownership.

**Acceptance criteria:**  
Scope, exclusions, assumptions, and stakeholder questions are documented and ready for project-lead sign-off.

---

### Design the RAG ingestion and query pipelines

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Document-grounded disaster Q&A chat

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `design`, `rag`

**Output file:**  
`KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

**Description:**  
Produce the end-to-end ingestion flow and query flow, including parsing, OCR fallback, normalization, metadata extraction, chunking, embedding, retrieval, reranking, prompt construction, answer generation, citation verification, and refusal.

**Acceptance criteria:**  
Ingestion and query flows are documented with failure paths, fallbacks, and the document-only rule.

---

### Define the document registry and chunk schemas

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Document ingestion and validation pipeline

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `design`, `data-model`

**Output file:**  
`KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

**Description:**  
Define the document registry fields, versioning rules, location fields, access-control fields, chunk schema, chunk manifest, and the metadata needed for citations, filtering, audit, and reprocessing.

**Acceptance criteria:**  
Registry and chunk schemas are documented, versioned, and consistent with the S3 layout.

---

### Design retrieval, prompt, citation, and refusal behavior

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Citation and refusal transparency

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `design`, `retrieval`

**Output file:**  
`KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

**Description:**  
Design hybrid retrieval with BM25 and vector search, reranking, location filters, prompt contracts, citation verification, unsupported-question refusal, and the answer schema.

**Acceptance criteria:**  
Retrieval, reranking, prompt, citation, and refusal behavior are documented with measurable quality rules.

---

## Output: `KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md`

### Design the AWS deployment architecture

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Pilot operations, cost, and quality evaluation

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `design`, `aws`

**Output file:**  
`KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md`

**Description:**  
Produce the system context and deployment topology. Select the pilot stack: FastAPI on ECS Fargate, Aurora Serverless v2 PostgreSQL with pgvector and PostGIS, ElastiCache Redis, S3, CloudFront/WAF, Secrets Manager, and CloudWatch. Document the Bedrock option and the EC2/RDS alternatives.

**Acceptance criteria:**  
Deployment topology and AWS service map are documented, including Fargate, Aurora Serverless v2, pgvector, PostGIS, Redis, S3, and the Bedrock option.

---

### Build the cost model and local hardware comparison

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Pilot operations, cost, and quality evaluation

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `cost`, `research`

**Output file:**  
`KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md`

**Description:**  
Build the pilot and nationwide cost model, including monthly OpEx, one-time CapEx, cost per query, cost per 1,000 queries, cost per 1,000 monthly active users, and USD/PHP conversion. Compare cloud APIs with local LLM hardware and document when local hardware makes sense.

**Acceptance criteria:**  
Cost summary includes monthly OpEx, one-time CapEx, unit economics, local hardware comparison, and cost controls.

---

## Output: `KATATAGAN-S3-STORAGE-LAYOUT.md`

### Design the S3 storage and ingestion layout

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Document ingestion and validation pipeline

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `design`, `storage`

**Output file:**  
`KATATAGAN-S3-STORAGE-LAYOUT.md`

**Description:**  
Define the S3 buckets and prefixes for incoming, quarantine, raw, processed, manifests, evaluations, and reports. Define immutability, lifecycle, encryption, PII separation, and metadata ownership rules.

**Acceptance criteria:**  
S3 layout covers buckets, prefixes, lifecycle, encryption, PII separation, and access rules.

---

## Output: `NOAH-WEBSITE-TECH-STACK-AND-INTEGRATION.md`

### Analyze the NOAH website tech stack and API surface

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
NOAH-integrated chat entry point

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `research`, `integration`

**Output file:**  
`NOAH-WEBSITE-TECH-STACK-AND-INTEGRATION.md`

**Description:**  
Inspect the public NOAH website and its shipped JavaScript bundles. Confirm the front-end framework, identify backend service hosts and API paths, and assess integration options. Angular is confirmed. Django is explicitly confirmed for the ULAP lightning relay and strongly indicated for the other services; `noah-api.up.edu.ph` could not be probed directly from the current network.

**Acceptance criteria:**  
The NOAH analysis documents Angular as confirmed, Django as confirmed for ULAP and strongly indicated elsewhere, the service map, and the integration options.

---

### Design location-aware retrieval and the WebGIS handoff

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
Location-aware retrieval and WebGIS handoff

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `design`, `location`

**Output file:**  
`NOAH-WEBSITE-TECH-STACK-AND-INTEGRATION.md`

**Description:**  
Define the PSGC hierarchy, accepted location inputs, disambiguation rules, location-aware retrieval behavior, and WebGIS handoff options. Keep map data as display context and restrict it from becoming answer evidence.

**Acceptance criteria:**  
Location input, PSGC resolution, disambiguation, document filtering, and WebGIS handoff are documented, with map data kept as display-only.

---

### Write the NOAH integration analysis and interface contract

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
High

**Parent:**  
NOAH-integrated chat entry point

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `integration`, `design`

**Output file:**  
`NOAH-WEBSITE-TECH-STACK-AND-INTEGRATION.md`

**Description:**  
Write the NOAH integration analysis covering the confirmed Angular front end, the Django evidence, the backend service map, integration options, location payload, `postMessage` events, chat API contract, security controls, and phased plan.

**Acceptance criteria:**  
NOAH analysis includes evidence, integration options, location payload, postMessage events, chat API contract, risks, and acceptance criteria.

---

## Output: `weekly-reports/WEEK-01-2026-11-03.md`

### Produce the Week 1 Report

**Issue type:**  
Sub-task

**Status:**  
Done

**Priority:**  
Medium

**Parent:**  
Pilot operations, cost, and quality evaluation

**Owner:**  
Kevin Vega

**Labels:**  
`week-1`, `documentation`, `reporting`

**Output file:**  
`weekly-reports/WEEK-01-2026-11-03.md`

**Description:**  
Produce the Week 1 report summarizing the completed Week 1 accomplishments: source research, scope and stakeholder questions, RAG ingestion and query design, document registry and chunk schemas, retrieval and citation behavior, NOAH tech-stack analysis, location-aware WebGIS handoff, AWS deployment and cost model, S3 storage layout, and the exported DOCX package with rendered diagrams.

**Acceptance criteria:**  
The Week 1 report is submitted with a concise summary of completed accomplishments, proof paths, issues, and the Week 2 plan.
