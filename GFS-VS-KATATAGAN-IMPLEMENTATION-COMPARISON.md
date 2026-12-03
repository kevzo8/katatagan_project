# GFS AI vs Katatagan
## What to Reuse, What to Rebuild, and the Most Efficient Path

**Purpose:** Compare the completed GFS AI architecture study with the Katatagan AI Component, and identify the smallest set of reusable patterns that reduces delivery risk without importing unnecessary complexity.

**Date:** 3 November 2026  
**Related documents:**

- `C:\Users\Kevin Vega\gfs-v2-study\GFS-V2-ARCHITECTURE-AND-BLUEPRINT.md`
- `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`

---

## 1. Executive Summary

GFS and Katatagan are both RAG systems, but they solve different problems.

- **GFS** is an enterprise, multi-project, multi-tenant AI workspace. It has a Java/Spring microservice stack, Solr, Kafka, Cassandra, MCP host/server, project context, credits, and chat.

The most efficient path is **not** to port the GFS codebase. It is to reuse a handful of GFS **design patterns** and build a much smaller system:

| Reuse from GFS | Rebuild for Katatagan |
|---|---|
| Chunk-level access-control fields | Microservice topology |
| Hybrid lexical + vector retrieval | Kafka/Cassandra/Solr operations |
| Citation contract and source rendering | MCP host/server |
| Prompt configuration and versioning | Multi-project tenancy |
| Ingestion stages: extract, normalize, chunk, embed, index | Credits/billing system |
| Titan embedding adapter approach | Java/Spring stack if the team is Python-first |
| Evaluation and observability gaps as lessons | Any hardcoded-secret or JWT anti-pattern |

**Recommended Katatagan stack:** FastAPI + PostgreSQL/pgvector + PostGIS + S3 + Titan embeddings + Gemini/GPT cheap default model + Claude escalation + Cohere reranker.

**Estimated effort:**

| Path | Effort | Risk |
|---|---|---|
| Port GFS architecture | 9–15 engineer-months plus hardening | High |
| Build Katatagan MVP from scratch | 3–4 engineer-months plus content work | Medium |
| Reuse GFS patterns + build small stack | 2.5–3.5 engineer-months plus content work | **Lowest** |

**Estimated run cost:**

| System | Pilot | Nationwide |
|---|---:|---:|
| GFS-like self-hosted stack | USD 500–2,000/month minimum | USD 3,000–10,000+/month |
| Katatagan with cheap model | USD 250–400/month | USD 2,800–3,600/month |
| Katatagan with premium model | USD 450–600/month | USD 20,000–26,000/month |

---

## 2. GFS in One Page

From the GFS study:

- **Purpose:** Multi-project AI chat and search over ingested documents.
- **Stack:** Java 25, Spring Boot 4.x, Spring AI 2.0.0, LangChain4j 1.16.3, Solr 9.4.0, Kafka, Cassandra, S3, Tika.
- **Retrieval:** Hybrid lexical/vector search, weights 0.7/0.3, candidate pool 100, vector threshold 0.5.
- **Chunking:** 650 words, 12% overlap.
- **Embeddings:** Titan, 1,024 dimensions.
- **Chat:** SSE `/ai/chat`, advisors for project context, memory, citations, credits.
- **Citations:** Hidden `<<GFS_CITATION>>...<</GFS_CITATION>>` block rendered by the UI.
- **Access control:** Chunk fields `required_permission` and `effective_access_principals`, principals `user:{id}` and `group:{id}`, fail-closed, ACL updates without re-embedding.
- **MCP:** Tools `hybrid_search` and `lexical_search`; prompt `gfs_project_context`; resource `gfs://{fileId}`; auth via `_meta`.
- **Deployment:** Docker Compose with web service, MCP host, MCP server, Solr, Kafka, Cassandra, S3-compatible storage, Ollama, observability.
- **Strengths:** Clear separation of ingestion and chat, hybrid retrieval, citations, chunk ACL, MCP integration, project context.
- **Weaknesses:** Heavy operations, update/delete consumers are `NOOP`, chunk IDs lack document version, normalization schemas are absent, duplicate ingestion logic, no observability, empty `vector-search` repository, and serious security anti-patterns.

**Important:** GFS contains hardcoded credentials, unverified JWT payloads, browser-exposed client secrets, CORS `*`, disabled MCP validation, weak prompt-injection defenses, and no rate limits/TLS in places. None of these should be copied.

---

## 3. Katatagan in One Page

From the Katatagan deck and timeline:

- **Purpose:** LLM-powered disaster information for a specific location.
- **Users:** Public users on the NOAH website.
- **Evidence:** Vetted DRRM documents only.
- **Explicit exclusion:** Non-document UP RI data such as hazard maps and weather data.
- **Locations:** Highly urbanized cities, regional/provincial data, Luzon cities, capital cities/LGUs in Luzon, Visayas, and Mindanao, then Luzon LGUs.
- **Documents:** Disaster profiles, DROMICs, disaster histories, DRRM laws/plans/regulations/references, other DRRM documents.
- **Team:** Kev (AI Engineer/Senior Programmer), Seb (Web Developer/Junior Programmer), Erica (Research Assistant).
- **Timeline:** November 2026 to February 2027; 6-month engagement; weekly progress reports.
- **Constraints:** Minimum cost, high impact, research-based, nationwide scalability.

**the broader project vs Katatagan AI:**

| Dimension | the broader project | Katatagan AI |
|---|---|---|
| Purpose | Resource identification, allocation, and distribution for LGUs | Document-grounded disaster Q&A |
| Data | Hazards, population, infrastructure, resources, road networks, critical facilities | Vetted DRRM documents |
| Geospatial role | Central | Location filter only |
| Outputs | Risk analysis, resource gaps, allocation recommendations, maps | Cited answers and refusals |
| Cost model | Separate | Covered in this comparison |

The GFS comparison applies to **Katatagan AI only**. It does not estimate the the broader project resource-allocation platform, GIS acquisition, field mapping, or LGU deployment.

**What Katatagan actually needs:**

1. A document registry and validation workflow.
2. Layout-aware parsing and OCR.
3. Section-aware chunking with metadata.
4. Hybrid retrieval with location filters.
5. A reranker.
6. A grounded answer model with citations.
7. A refusal path.
8. An evaluation set and feedback loop.
9. A simple UI embedded in NOAH.
10. Low operating cost.

It does **not** need Kafka, Cassandra, a multi-tenant billing system, or an MCP host for the pilot.

---

## 4. Side-by-Side Comparison

| Dimension | GFS | Katatagan | Implication |
|---|---|---|---|
| Primary user | Internal/enterprise teams | Public NOAH users | Simpler UX, stronger safety |
| Tenancy | Multi-project | Single public knowledge base | Drop project/tenant complexity |
| Corpus | Heterogeneous enterprise files | DRRM documents, many scanned | Better OCR and validation |
| Retrieval | Solr hybrid | Postgres hybrid + rerank | Simpler stack is enough |
| Chunking | 650 words, 12% overlap | 400–700 tokens, section-aware | Better citations and tables |
| Embeddings | Titan 1,024d | Titan 1,024d | Reuse the adapter pattern |
| LLM | Configurable adapters | Cheap default + premium escalation | Add routing |
| Citations | Hidden citation block | Structured source cards | Improve transparency |
| ACL | Chunk-level principals | Public + optional admin docs | Simplify but keep fail-closed |
| MCP | Host + server + tools | Not needed initially | Add later only for tools |
| Ingestion | Kafka + extraction + normalization | Batch/queue + Python pipeline | Drop Kafka |
| Storage | Cassandra + S3 + Solr | Postgres + S3 | Drop Cassandra/Solr |
| Deployment | Docker Compose, many services | ECS Fargate + Aurora | Less ops |
| Observability | Weak/absent | Must be built in | Do not repeat the gap |
| Evaluation | Not evident | Golden set + RAGAS | Must be built in |
| Security | Several serious flaws | Must be secure by default | Do not copy |
| Cost | Higher baseline | Lower baseline | Managed services win |
| Timeline | Longer | 6 months | Ruthless scope control |

---

## 5. What Is Worth Reusing

### 5.1 Chunk-level access control design

GFS stores access requirements on each chunk:

- `required_permission`
- `effective_access_principals`
- principals such as `user:{id}` and `group:{id}`
- fail-closed behavior
- ACL updates without re-embedding

Katatagan may not need multi-user ACLs for public documents, but the pattern is useful for:

- internal draft documents
- LGU documents restricted to certain offices
- reviewer-only content
- future multi-tenant deployments

**Recommendation:** Add `access_label` and `allowed_roles` to the chunk schema now. Keep the default public. Enforce filtering in SQL, not in the prompt.

Reference:

- `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/solr/SolrVectorDbAdapter.java`

### 5.2 Hybrid retrieval

GFS combines lexical and vector search:

- vector weight 0.7
- lexical weight 0.3
- candidate pool 100
- threshold 0.5

Katatagan should start with:

- 0.6 vector / 0.4 lexical
- top 30–50 candidates
- rerank to top 6–8
- tune on the golden set

Why lexical matters:

- barangay and LGU names
- legal citations
- acronyms
- Filipino terms
- document numbers
- exact hazard names

Reference:

- `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/solr/SolrVectorDbAdapter.java`

### 5.3 Citation contract

GFS uses a citation advisor and a hidden citation block that the UI renders. Katatagan should go further:

- structured citation IDs
- source cards with title, page, date, and URL
- post-generation citation verification
- refusal when citations fail

**Reuse the idea, not the hidden block.** Structured JSON citations are easier to verify and to render accessibly.

Reference:

- `gfs-mcp-host/src/main/java/com/svi/mcphost/infrastructure/ai/GfsCitationAdvisor.java`

### 5.4 Prompt configuration and versioning

GFS has a prompt registry and prompt properties. Katatagan should keep prompts in versioned files or database rows, not scattered in code.

**Recommendation:**

- `prompts/answer_v1.md`
- `prompts/rewrite_v1.md`
- `prompts/metadata_v1.md`
- prompt version recorded in every trace
- regression test on prompt changes

Reference:

- `gfs-mcp-host/src/main/java/com/svi/mcphost/infrastructure/config/McpPromptRegistry.java`

### 5.5 Ingestion stages

GFS separates:

1. extraction
2. normalization
3. chunking
4. embedding
5. indexing

Katatagan should keep the same conceptual stages, but implement them as a Python batch pipeline:

1. collect and register
2. OCR and parse
3. normalize
4. metadata extraction
5. chunk
6. embed
7. index
8. validate
9. publish

References:

- `gfs-text_normalization-service/src/main/java/com/svi/gfstextnormalizationservice/application/service/ChunkAssembler.java`
- `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/ai/LangChain4jChunker.java`

### 5.6 Titan embedding adapter pattern

GFS wraps Titan embeddings in an adapter. Katatagan should do the same to allow:

- Titan in production
- a local model for offline experiments
- a different provider later
- re-indexing with a new model

Reference:

- `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/ai/TitanEmbeddingAdapter.java`

### 5.7 MCP as a future integration layer

GFS exposes search through MCP tools. Katatagan does not need MCP for the pilot, but it may later need to expose tools to:

- a WebGIS agent
- an LGU dashboard
- a document ingestion agent
- a location lookup service

**Recommendation:** Keep the API tool-ready, but do not build an MCP host/server until there is a concrete consumer.

References:

- `gfs-mcp-server/src/main/java/com/svi/mcpserver/adapter/mcp/GfsSearchTools.java`
- `gfs-mcp-host/src/main/java/com/svi/mcphost/application/service/ChatService.java`

### 5.8 Lessons from GFS gaps

GFS's gaps are a checklist of what Katatagan must do better:

| GFS gap | Katatagan requirement |
|---|---|
| Update/delete consumers are `NOOP` | Implement document update, supersession, and deletion |
| Chunk IDs lack document version | Include `doc_id` + `version` + `chunk_id` |
| Normalization schemas absent | Define schemas before ingestion |
| Duplicate ingestion logic | Idempotent ingestion with checksums |
| No observability | Trace retrieval, prompts, tokens, latency |
| Empty `vector-search` repository | Build and test the retrieval module |
| No evaluation harness | Golden set + RAGAS + regression tests |
| No rate limits | Per-user/IP quotas |
| No TLS/SASL in places | TLS everywhere |
| Hardcoded secrets | Secrets Manager |
| Unverified JWT | Verify signature and claims |
| Browser client secret | Never expose secrets to the browser |
| CORS `*` | Explicit allowlist |
| Disabled MCP validation | Validate tool inputs |
| Prompt injection | Treat retrieved text as data |
| No document versioning | Version and supersede |
| No freshness metadata | Published/effective/retrieved dates |
| No multilingual testing | English/Filipino golden set |
| No location model | PSGC codes and disambiguation |

---

## 6. What Not to Reuse

### 6.1 Microservice sprawl

GFS separates web service, MCP host, MCP server, extraction, normalization, vector search, and infrastructure. Katatagan's pilot does not need this.

**Do not build:**

- separate extraction service
- separate normalization service
- separate MCP host
- separate MCP server
- separate vector-search service
- Kafka event bus

**Build instead:**

- one FastAPI API
- one ingestion worker
- one PostgreSQL database
- one S3 bucket
- one Redis cache

### 6.2 Kafka and Cassandra

GFS uses Kafka for ingestion events and Cassandra for chat/memory/credits. Katatagan does not need either at pilot scale.

**Use instead:**

- SQS or a database-backed job queue for ingestion
- PostgreSQL for chat history, feedback, and audit
- Redis for cache

### 6.3 Solr operations

GFS uses Solr 9.4.0. Katatagan can use PostgreSQL full-text search + pgvector for the pilot. Solr is powerful but adds operational burden.

**Use Solr only if:**

- the team already operates it
- the corpus is very large
- advanced lexical features are required
- OpenSearch is not a better fit

### 6.4 Multi-tenant project model

GFS's project context and per-project prompts are useful for enterprises, but Katatagan is a single public knowledge base. Do not build project switching, project-level billing, or per-project model configuration.

### 6.5 Credits and billing

GFS has a credit service and billing coupling. Katatagan is public-interest and should use rate limits, not a billing system.

### 6.6 MCP host/server

MCP is useful when an agent needs tools. Katatagan's chat API can call retrieval directly. Add MCP later only if WebGIS or another agent needs tool access.

### 6.7 Security anti-patterns

Never copy:

- hardcoded AWS/OpenAI keys
- JWT payload decoding without signature verification
- client secrets in browser code
- CORS `*` in production
- disabled MCP tool validation
- unrestricted Solr queries from user input
- debug ports exposed publicly
- sensitive values in logs
- static AWS access keys

---

## 7. Architecture Mapping

```mermaid
flowchart LR
    subgraph GFS[GFS]
        G1[Web Service]
        G2[MCP Host]
        G3[MCP Server]
        G4[Extraction]
        G5[Normalization]
        G6[Solr]
        G7[Kafka]
        G8[Cassandra]
        G9[S3]
    end

    subgraph KAT[Katatagan]
        K1[Next.js UI]
        K2[FastAPI API]
        K3[Ingestion Worker]
        K4[PostgreSQL + pgvector + PostGIS]
        K5[S3]
        K6[Redis]
        K7[LLM APIs]
        K8[Reranker]
        K9[Observability]
    end

    G1 -.->|pattern: chat API| K2
    G2 -.->|pattern: prompt/citation| K2
    G3 -.->|pattern: tool API| K2
    G4 -.->|pattern: extract| K3
    G5 -.->|pattern: normalize/chunk| K3
    G6 -.->|pattern: hybrid search| K4
    G7 -.->|drop| K3
    G8 -.->|drop| K4
    G9 -.->|reuse| K5
```

---

## 8. Effort Comparison

### 8.1 Scope-based estimate

| Workstream | GFS-like build | Katatagan MVP | Reuse-pattern build |
|---|---:|---:|---:|
| Architecture and setup | 1.0 | 0.5 | 0.4 |
| Ingestion and parsing | 2.0 | 1.0 | 0.8 |
| Retrieval and vector DB | 2.0 | 0.8 | 0.6 |
| Chat and citations | 1.5 | 0.7 | 0.5 |
| UI/UX | 1.5 | 0.8 | 0.7 |
| Auth and security | 1.5 | 0.4 | 0.4 |
| Observability | 0.5 | 0.3 | 0.3 |
| Evaluation | 0.5 | 0.5 | 0.5 |
| Deployment and ops | 1.5 | 0.5 | 0.4 |
| Documentation and turnover | 1.0 | 0.5 | 0.5 |
| **Total engineer-months** | **13.0** | **6.0** | **5.1** |

The table is a planning heuristic, not a precise estimate. The Katatagan team has 6 months and three people, so the practical MVP scope must be smaller than the full list. The AI-specific effort is roughly 3–4 engineer-months; content collection and validation are separate.

### 8.2 Calendar comparison

| Milestone | GFS-like | Katatagan MVP |
|---|---|---|
| Working ingestion | Month 2 | Week 3 |
| Baseline RAG | Month 4 | Week 4 |
| Cited chat demo | Month 6 | Week 6 |
| Pilot-ready | Month 9–12 | Month 3 |
| Nationwide hardening | Month 12+ | Month 5–6 |

---

## 9. Cost Comparison

### 9.1 Baseline infrastructure

| Component | GFS-like | Katatagan |
|---|---|---|
| App hosting | Multiple services | 2–10 Fargate tasks |
| Search | Solr cluster | PostgreSQL FTS + pgvector |
| Event bus | Kafka | SQS or DB queue |
| Chat store | Cassandra | PostgreSQL |
| Object storage | S3 | S3 |
| Cache | Optional | Redis |
| Observability | Weak/absent | OpenTelemetry + Langfuse |
| **Pilot monthly** | **USD 500–2,000** | **USD 250–400** |
| **Nationwide monthly** | **USD 3,000–10,000+** | **USD 2,800–3,600** |

GFS-like costs are dominated by always-on clusters and operational labor. Katatagan costs are dominated by model usage at scale.

### 9.2 Model cost comparison

| Model strategy | Pilot (10k queries) | Nationwide (1M queries) |
|---|---:|---:|
| Cheap default only | USD 10–15 | USD 800–1,050 |
| Cheap + 10% premium escalation | USD 25–40 | USD 2,500–4,000 |
| Premium only | USD 170–215 | USD 17,000–21,300 |

**Recommendation:** Cheap default + selective escalation. Premium-only is not financially viable for a public service.

### 9.3 Local LLM hardware option (used for fine-tuning or offline work)


| Option | Price (USD) | Incremental cost/month (shared capex) | Fit |
|---|---:|---:|---|
| Mac Studio M5 Max 128GB | 5,399 | ~50–100 | 70B experiments; 120B MoE; local dev |
| Mac Studio M5 Ultra 96GB | 5,499 | ~50–100 | Best local inference value; 120B MoE |
| Mac Studio M5 Ultra 512GB | 22,299 | ~50–100 | Large-model research; not justified here |
| DGX Spark 128GB | 6,950 | ~50–100 | CUDA development and fine-tuning; weak dense-70B throughput |

At pilot volume, keep cloud APIs. At regional/nationwide volume, two local MoE-serving units cost the same marginal USD 50–100/month and beat the cheap API, but a dense 70B still needs ~12–15 units and loses the advantage. Local hardware is the default path now; the gating factor is **model quality and staff capacity**, not capex payback.

### Step 1: Use the GFS report as a design reference

Read the GFS blueprint for:

- ingestion stages
- chunk ACL
- hybrid retrieval
- citation rendering
- prompt configuration
- operational lessons

Do not clone the repositories into the Katatagan codebase.

### Step 2: Build the minimum viable stack

```mermaid
flowchart LR
    U[User] --> UI[Next.js Chat]
    UI --> API[FastAPI]
    API --> PG[(Postgres + pgvector + PostGIS)]
    API --> R[Redis]
    API --> L[LLM Router]
    API --> RR[Reranker]
    W[Ingestion Worker] --> S3[(S3)]
    W --> PG
    W --> E[Titan Embeddings]
    API --> O[Observability]
```

### Step 3: Reuse patterns, not services

- Copy the **chunk ACL idea** into the schema.
- Copy the **hybrid retrieval idea** into SQL.
- Copy the **citation contract** into structured JSON.
- Copy the **prompt registry idea** into versioned files.
- Copy the **Titan adapter** pattern into a provider interface.
- Copy the **ingestion stage names** into the pipeline.

### Step 4: Add complexity only when measured

| Need | Trigger | Add |
|---|---|---|
| Better lexical search | Recall below target | OpenSearch |
| Agent/tool integration | WebGIS agent requires tools | MCP server |
| Lower model cost | High volume and stable eval | Fine-tuned 8B model |
| Multi-tenant LGU access | Multiple offices need isolation | Row-level security + ACL |
| Offline/air-gapped | LGU deployment requirement | Self-hosted LLM |

### Step 5: Do not repeat GFS's mistakes

- Fix document update/delete from day one.
- Version every chunk.
- Build observability before launch.
- Build evaluation before scaling.
- Use secrets management.
- Verify JWTs.
- Rate limit.
- Validate tool inputs.
- Test prompt injection.
- Test Filipino/Tagalog.

---

## 11. Decision Checklist

Use this checklist in the first architecture review:

- [ ] We are building a RAG system, not a general chatbot.
- [ ] We are using documents only, as the deck requires.
- [ ] We have confirmed the WebGIS location-handoff scope.
- [ ] We have chosen PostgreSQL + pgvector for the pilot.
- [ ] We have a document registry and validation workflow.
- [ ] We have a golden set owner and a review cadence.
- [ ] We have a cheap default model and an escalation model.
- [ ] We have a reranker.
- [ ] We have citation verification.
- [ ] We have a refusal path.
- [ ] We have rate limits and budget alerts.
- [ ] We have observability and feedback.
- [ ] We have a privacy review.
- [ ] We have a data update/delete process.
- [ ] We have a turnover plan.
- [ ] We are not copying GFS microservices.
- [ ] We are not copying GFS secrets or auth flaws.
- [ ] We are not fine-tuning before the baseline is measured.

---

## 12. Bottom Line

**Katatagan should borrow GFS's good ideas and reject its complexity.**

The most efficient implementation is:

1. Python/FastAPI + Next.js.
2. PostgreSQL with pgvector and PostGIS.
3. S3 for documents.
4. Titan embeddings.
5. Hybrid retrieval with reranking.
6. Cheap default LLM, premium escalation.
7. Strict citation verification and refusal.
8. A human-validated document pipeline.
9. A golden set and continuous evaluation.
10. Managed services and a small operational surface.

This delivers the same core user value as a GFS-style platform at roughly **one-third of the engineering scope** and **one-half to one-fifth of the pilot operating cost**, while reducing security and operational risk.

---

## 13. References

- GFS architecture report: `C:\Users\Kevin Vega\gfs-v2-study\GFS-V2-ARCHITECTURE-AND-BLUEPRINT.md`
- Katatagan architecture report: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`
- Apple Mac Studio specifications: https://www.apple.com/mac-studio/specs/
- Apple Mac Studio launch and pricing: https://www.apple.com/newsroom/2026/08/apple-introduces-new-mac-studio-with-m5-max-and-m5-ultra/
- NVIDIA DGX Spark: https://www.nvidia.com/en-us/products/workstations/dgx-spark/
- Meralco October 2026 rates: https://www.meralco.com.ph/media/articles/higher-residential-rates-october-2026
- GFS Solr adapter: `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/solr/SolrVectorDbAdapter.java`
- GFS citation advisor: `gfs-mcp-host/src/main/java/com/svi/mcphost/infrastructure/ai/GfsCitationAdvisor.java`
- GFS prompt registry: `gfs-mcp-host/src/main/java/com/svi/mcphost/infrastructure/config/McpPromptRegistry.java`
- GFS chunker: `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/ai/LangChain4jChunker.java`
- GFS Titan adapter: `gfs-ai-webservice/src/main/java/com/svi/vectorsearch/infrastructure/adapter/ai/TitanEmbeddingAdapter.java`
- GFS search tools: `gfs-mcp-server/src/main/java/com/svi/mcpserver/adapter/mcp/GfsSearchTools.java`
- GFS chat service: `gfs-mcp-host/src/main/java/com/svi/mcphost/application/service/ChatService.java`
- GFS chunk assembler: `gfs-text_normalization-service/src/main/java/com/svi/gfstextnormalizationservice/application/service/ChunkAssembler.java`