# Katatagan AI - Cost, Deployment, and Timeline Summary

**Prepared by:** Kevin G. Vega, AI Engineer  
**Project:** Katatagan AI Component, Project NOAH  
**Date:** November 5, 2026  
**Status:** Planning draft. Prices are estimates, not quotes.

---

## 1. Executive Summary

- **Host on AWS.** The pilot stack is ECS Fargate for the web/API and ingestion worker, Aurora Serverless v2 PostgreSQL with pgvector and PostGIS, ElastiCache Redis, S3, CloudFront + WAF, ALB, Secrets Manager, and CloudWatch.
- **Do not start with EC2 or a self-managed database.** Use EC2 only for GPU fine-tuning or sustained batch work. Use RDS PostgreSQL only as a cost-down alternative to Aurora after usage stabilizes.
- **Use direct LLM APIs at launch.** Default: Gemini 2.5 Flash-Lite or GPT-6-luna. Escalation: Claude Sonnet 5.5 or GPT-6.1-terra. Embeddings: Titan Text Embeddings V2.
- **Bedrock is optional for generation.** Titan embeddings are already a natural Bedrock workload. Use Bedrock for Claude/Titan if UPRI wants one AWS bill and IAM-based model access. Verify model availability in the chosen region.
- **Planning OpEx:** USD 250–400/month for the pilot; USD 650–850/month regional; USD 2,800–3,600/month nationwide with the cheap model. Premium nationwide is USD 20,000–26,000/month. These are monthly operating costs, not one-time costs.
- **Unit economics:** roughly USD 0.027–0.030 per query at pilot volume (budget USD 0.025–0.040), and USD 0.27–0.30 per monthly active user at 10 queries/user (budget USD 0.25–0.40). The cloud pilot has no infrastructure capex.
- **Do not buy local LLM hardware for the pilot.** Cloud APIs are 7–20x cheaper at pilot volume. Local hardware is justified only if it is already shared or owned, or for offline/fine-tuning work or sustained high volume with a fast MoE model.
- **Timeline:** 17 weekly reports from November 3, 2026 to February 28, 2027, following the official Gantt chart.

---

## 2. Where to Deploy

### 2.1 Recommendation

Deploy in an **AWS account owned by UPRI/NOAH**.

- **Region:** Start with **Asia Pacific (Singapore), `ap-southeast-1`**, for latency to Philippine users. Use **US East (N. Virginia), `us-east-1`** only if UPRI requires it for credits, model access, or procurement. The cost tables in the main report use `us-east-1` list prices; treat them as a baseline and add a buffer for Singapore.
- **Availability:** Two Availability Zones for the pilot.
- **Network:** CloudFront and WAF at the edge; ALB in public subnets; Fargate tasks, Aurora, and Redis in private subnets.
- **Egress:** Use NAT Gateway or VPC endpoints for image pulls and AWS API access. Compare the two before launch; NAT Gateway data processing can be a hidden cost.
- **Environments:** One production environment and one small staging environment. Do not build separate dev/staging/prod clusters for the pilot.

### 2.2 AWS Service Map

| Layer | AWS service | Pilot configuration | Monthly estimate (USD) | Notes |
|---|---|---|---:|---|
| CDN / WAF | CloudFront + AWS WAF | Small public site | 15 + 29 | WAF is attached to ALB or CloudFront; confirm which |
| Frontend | Next.js on ECS Fargate, or static export on S3 + CloudFront | Same cluster as API, or static | Included in app hosting | Static export is cheaper if the UI is simple |
| API | FastAPI on ECS Fargate | 2 tasks | 72 | See sizing caveat below |
| Ingestion worker | ECS Fargate task, scheduled or queue-driven | 4 vCPU / 16 GB while running | Included in app hosting estimate | Confirm runtime; continuous worker adds cost |
| Database | Aurora Serverless v2 PostgreSQL with pgvector + PostGIS | 2 vCPU / 8 GB, 100 GB | 98 | RDS PostgreSQL is the cost-down alternative |
| Cache | ElastiCache Redis | 1 GB | 23 | Exact and semantic cache |
| Object storage | S3 | Documents, extracted text, artifacts | 4 | Enable lifecycle and encryption |
| Load balancer | ALB | One ALB | Included in ALB + WAF line | |
| Secrets | AWS Secrets Manager | API keys, DB credentials | Included in monitoring line | Never store keys in code |
| Observability | CloudWatch + Langfuse | Logs, metrics, traces | Included in monitoring line | Langfuse Cloud may add a small fee |
| Auth | UPRI SSO or Cognito | Admin access only | Low | Public chat may not require login |
| CI/CD | GitHub Actions | Build, test, deploy | Free or team plan | |
| IaC | Terraform or AWS CDK | Reproducible environments | Free | Use one, not both |
| DNS / TLS | Route 53 + ACM | One domain | About 1–2 | ACM certificate is free |

**Sizing caveat:** Section 12.1 of the main report lists two `2 vCPU / 4 GB` app tasks, while the USD 72 hosting line in Section 13.3 appears to assume smaller tasks. Reconcile these before procurement. Also confirm whether the ingestion worker is included in the monthly estimate or only runs during ingestion.

### 2.3 EC2 vs Fargate vs RDS vs Lambda

| Choice | Use for the pilot? | When to use it |
|---|---|---|
| **ECS Fargate** | **Yes** | Default for the API and ingestion worker. No server patching, simple scaling, good fit for containers. |
| **EC2** | **No** | GPU fine-tuning (`g5`/`g6`), sustained high CPU where Fargate is more expensive, or special networking. Adds patching and operations. |
| **Aurora Serverless v2** | **Yes** | Variable pilot load, managed scaling, pgvector and PostGIS support. |
| **RDS PostgreSQL** | Alternative | Steady low load where a fixed instance is cheaper. Same schema and extensions; less elastic. Revisit after 2–3 months of usage. |
| **Lambda** | No for the API | Long PDF/OCR jobs, SSE streaming, and database connection pooling are awkward. Use only for small scheduled tasks if needed. |
| **AWS Bedrock** | Optional | Single AWS bill, IAM-based model access, and Titan embeddings. Verify model availability and price in the chosen region. |
| **Local LLM** | **No** | Only if hardware is already shared or owned, or for offline/fine-tuning work or sustained high volume after evaluation. |

### 2.4 WebGIS and Bedrock Note

I assumed that NOAH may use WebGIS and AWS Bedrock, so I researched both. My findings:

- **WebGIS:** The NOAH WebGIS or website can pass a location context to Katatagan: latitude/longitude, barangay/city/province, PSGC code, selected hazard layer, or map viewport. Katatagan uses that location to filter **documents**. Map rasters and hazard layers are not evidence under the current document-only scope.
- **Bedrock:** Bedrock is a procurement and governance path, not an architectural requirement. Direct provider APIs are faster to start and easier to fall back from. Move Claude and Titan to Bedrock if UPRI prefers a single AWS bill and IAM-based access.

---

## 3. Cost Summary

### 3.1 Assumptions

- FX: **PHP 58 = USD 1**.
- Prices: `us-east-1` list prices, before tax and credits.
- 730 hours per month.
- Average query: 6,000 input tokens and 500 output tokens.
- Rerank: 20 candidates x 400 tokens = 8,000 tokens per query.
- Document average: 15,000 tokens.
- Chunking overhead: 1.3x.
- Costs cover **Katatagan AI only**. Labor, legal review, data acquisition, travel, and contingency are excluded.

### 3.2 How the Cost Is Measured

All run-rate figures are **monthly operating cost (OpEx)**, not one-time cost. "Per user" is not a separate cloud bill; cost is driven by queries, documents, and tokens. The metrics below make the estimate measurable.

| Metric | Unit | What it answers |
|---|---|---|
| Monthly OpEx | USD/month | What UPRI pays each month |
| Fixed OpEx | USD/month | What runs even at zero traffic |
| Variable OpEx | USD/query | What scales with usage |
| Cost per query | USD/query | Which model and scale is cheaper |
| Cost per 1,000 queries | USD/1,000 queries | Procurement and budgeting |
| Cost per 1,000 MAU | USD/1,000 monthly active users | Public-service planning |
| CapEx | USD one-time | Whether to buy hardware |

The key split is **fixed infrastructure** versus **variable usage**:

- **Fixed:** Fargate tasks, Aurora, Redis, S3, CloudFront, ALB/WAF, monitoring, secrets, backup.
- **Variable:** LLM tokens, reranker tokens, query embeddings, and any premium-model routing.

### 3.3 Capital Cost (CapEx)

| Item | Cloud pilot (USD) | Cloud pilot (PHP) | Local pilot (USD) | Local pilot (PHP) |
|---|---:|---:|---:|---:|
| Compute hardware | 0 | 0 | 5,699–22,599 | 330,542–1,310,742 |
| UPS / network | 0 | 0 | Included above | Included above |
| One-time setup (embedding, OCR, optional fine-tuning) | 54–554 | 3,132–32,132 | 54–554 | 3,132–32,132 |
| **Total upfront cash** | **54–554** | **3,132–32,132** | **5,753–23,153** | **333,674–1,342,874** |

All figures are **one-time cash**, not monthly. FX: **PHP 58 = USD 1**. The cloud path has **no server capex**. The one-time setup amount is expensed or capitalized according to UP accounting policy. Labor, legal review, data acquisition, and contingency are excluded.

### 3.4 Monthly Operating Cost (OpEx)

| Scale | Workload | Fixed infrastructure (USD/month) | Variable usage (USD/month) | Point estimate, cheap (USD/month) | Planning range, cheap (USD/month) | Premium (USD/month) | Planning range, cheap (PHP/month) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Pilot** | 10,000 docs / 10,000 queries | 260 | 12–36 | **272–296** | **250–400** | 450–600 | **14,500–23,200** |
| **Regional** | 50,000 docs / 100,000 queries | 523 | 97–306 | **620–829** | **650–850** | 2,400–3,100 | **37,700–49,300** |
| **Nationwide** | 200,000 docs / 1,000,000 queries | 1,582 | 961–1,211 | **2,543–2,793** | **2,800–3,600** | 20,000–26,000 | **162,400–208,800** |

The **point estimate** is fixed infrastructure plus variable usage. The **planning range** adds a buffer and, at the low end, assumes infrastructure optimizations such as RDS PostgreSQL or smaller Fargate tasks. Use the point estimate for unit economics and the planning range for budgeting. Fixed infrastructure includes app hosting, database, Redis, S3, CloudFront, ALB/WAF, and monitoring/secrets/backup.

### 3.5 Unit Economics: Per Query and Per 1,000 Queries

| Scale | Fixed cost/query | Variable cheap cost/query | Point estimate, cheap cost/query | Planning range, cheap cost/query | Premium cost/query | Cost per 1,000 queries, point estimate (cheap) | Cost per 1,000 queries, planning range (cheap) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Pilot** | 0.0260 | 0.0012–0.0036 | **0.0272–0.0296** | **0.025–0.040** | 0.045–0.060 | **27.20–29.60** | **25–40** |
| **Regional** | 0.00523 | 0.00097–0.00306 | **0.00620–0.00829** | **0.0065–0.0085** | 0.024–0.031 | **6.20–8.29** | **6.50–8.50** |
| **Nationwide** | 0.00158 | 0.00096–0.00121 | **0.00254–0.00279** | **0.0028–0.0036** | 0.020–0.026 | **2.54–2.79** | **2.80–3.60** |

Fixed cost per query falls as volume grows. Variable cost per query is roughly flat, so model choice and reranker choice matter most at scale.

### 3.6 Unit Economics: Per 1,000 Monthly Active Users

Cost per user depends on how many queries each user makes. The formula is:

`Monthly cost = fixed infrastructure + (queries per MAU × 1,000 MAU × variable cost per query)`

At **10 queries per MAU**:

| Scale | MAU supported by the workload | Cost per 1,000 MAU, point estimate (cheap) | Cost per 1,000 MAU, planning range (cheap) | Cost per MAU, point estimate (cheap) | Cost per MAU, planning range (cheap) |
|---|---:|---:|---:|---:|---:|
| **Pilot** | 1,000 | **272–296** | **250–400** | **0.27–0.30** | **0.25–0.40** |
| **Regional** | 10,000 | **62–83** | **65–85** | **0.062–0.083** | **0.065–0.085** |
| **Nationwide** | 100,000 | **25.43–27.93** | **28–36** | **0.025–0.028** | **0.028–0.036** |

Pilot sensitivity to queries per MAU:

| Queries per MAU | Queries/month for 1,000 MAU | Monthly cost (USD) | Cost per 1,000 MAU (USD) | Cost per MAU (USD) |
|---:|---:|---:|---:|---:|
| 5 | 5,000 | 266–278 | 266–278 | 0.27–0.28 |
| 10 | 10,000 | 272–296 | 272–296 | 0.27–0.30 |
| 20 | 20,000 | 284–332 | 284–332 | 0.28–0.33 |

Above roughly 10,000 queries/month, move to the regional sizing instead of extrapolating the pilot fixed infrastructure.

### 3.7 What Drives the Cost

1. **LLM generation** is the largest variable cost at regional and nationwide scale. Model routing matters more than prompt tuning.
2. **Reranker pricing** can swing widely. Cohere Rerank 5 Fast at USD 0.02 per 1M tokens is cheap at pilot volume. Per-search pricing or a self-hosted BGE reranker changes the math.
3. **Embeddings are cheap.** Titan V2 at USD 0.02 per 1M tokens makes corpus embedding a single-digit pilot cost. Query embeddings are negligible.
4. **Infrastructure is fixed at pilot.** Two Fargate tasks, Aurora, Redis, S3, CloudFront, and the ALB dominate the pilot bill.
5. **Premium model routing** should be reserved for multi-document synthesis, conflicting sources, and high-stakes answers.

**Component unit costs (pilot):**

| Component | Unit cost | Per 1,000 queries |
|---|---|---:|
| Default LLM | USD 10–15 per 10,000 queries | USD 1.00–1.50 |
| Reranker | USD 2–20 per 10,000 queries | USD 0.20–2.00 |
| Query embeddings | <USD 1 per 10,000 queries | <USD 0.10 |
| Corpus embedding | USD 0.02 per 1M tokens; about 19,500 tokens/document | About USD 0.39 per 1,000 documents |
| Fixed infrastructure | USD 260/month | USD 26.00 per 1,000 queries at 10,000 queries/month |

### 3.8 Local LLM Hardware (CapEx Comparison)

| Option | Price (USD) | Three-year TCO/month | Best use |
|---|---:|---:|---|
| Mac Studio M5 Max 128GB | 5,399 | 246 | 70B-class experiments; 120B MoE; local dev |
| Mac Studio M5 Ultra 96GB | 5,499 | 258 | Best local inference value; 120B MoE |
| Mac Studio M5 Ultra 256GB | 10,799 | 405 | 120B+ MoE with long context |
| Mac Studio M5 Ultra 512GB | 22,299 | 724 | Large-model research only; avoid for this project |
| DGX Spark 128GB | 6,950 | 307 | CUDA development; fine-tuning up to 70B |
| DGX Spark 64GB | 4,999 | 253 | CUDA development; smaller fine-tunes |

**Verdict:** Do not buy local hardware solely for the pilot. At 10,000 queries/month, the cheap API line costs USD 12–35/month while a local box costs USD 246–724/month over three years. Local hardware becomes defensible only if it is already shared or owned, or if a 30B–120B MoE passes evaluation at sustained volume above roughly 100,000 queries/month.

### 3.9 Cost Controls

1. Use the cheapest model that passes evaluation.
2. Route only hard queries to premium models.
3. Cache exact and semantic repeats.
4. Limit retrieved context to 6–8 chunks.
5. Compress context with document summaries.
6. Batch metadata extraction and embedding.
7. Use a local reranker at high volume if API cost grows.
8. Set per-user and per-IP rate limits.
9. Set hard monthly budgets and alerts.
10. Negotiate credits or committed-use discounts if available.

---

## 4. Ecosystem and Operational Costs

| Layer | Choice | Cost treatment |
|---|---|---|
| Source control / CI | GitHub Actions | Free tier or team plan |
| Infrastructure as code | Terraform or AWS CDK | Free |
| Observability | CloudWatch + Langfuse | CloudWatch usage is in the monitoring line; Langfuse Cloud may add a small fee |
| Evaluation | RAGAS + custom harness | Labor only; no license |
| Authentication | UPRI SSO or Cognito | Free tier or low usage cost |
| Secrets | AWS Secrets Manager | Included in the monitoring line |
| Backups | AWS Backup | Included in the monitoring line |
| DNS / TLS | Route 53 + ACM | About USD 1–2/month; ACM certificate is free |
| Alerts | SNS / SES | Negligible at pilot volume |
| Error tracking | Sentry (optional) | Free tier or team plan |
| MCP | Not needed for the pilot | Avoids the GFS MCP host/server complexity |
| Kafka / Cassandra / Solr | Not used | Avoids significant operational and hosting cost |

**GFS lesson:** GFS is a useful reference for retrieval, citations, and access control, but its Java/Spring microservice stack, Kafka, Cassandra, Solr, and MCP host/server are not justified for Katatagan. Copy the patterns, not the platform.

---

## 5. Pilot Deployment Checklist

- [ ] AWS account, budget alerts, and IAM roles confirmed.
- [ ] VPC with two Availability Zones, private subnets, and NAT or VPC endpoints.
- [ ] Terraform or CDK baseline committed.
- [ ] Aurora PostgreSQL with `pgvector` and `PostGIS` enabled.
- [ ] S3 buckets with encryption and lifecycle rules.
- [ ] ECR repositories and ECS cluster created.
- [ ] Fargate services for API and ingestion worker.
- [ ] ALB, CloudFront, WAF, and ACM certificate configured.
- [ ] Secrets Manager entries for model and database credentials.
- [ ] CloudWatch dashboards and alarms; Langfuse tracing.
- [ ] GitHub Actions deployment pipeline.
- [ ] Backup and restore test completed.
- [ ] Load test at the 10,000 queries/month profile.
- [ ] Cost anomaly alerts and monthly budget cap enabled.

---

## 6. Timeline and Weekly Reports

### 6.1 Timeline Assumptions

- The official Gantt covers **November 3, 2026 to February 28, 2027**: **17 weekly reports**.
- **First production ingestion: Week 3, November 16–22, 2026.** Expect **100–500 validated documents** in that window.
- **Cost-model corpus target: 10,000 validated documents by Week 12, January 18–24, 2027.** The pilot can launch in Week 10 with **3,500–5,000** validated documents and continue ingesting during the pilot.
- Ingestion is continuous and gated by validation. Only approved documents become searchable.
- The deck also mentions a **six-month engagement**. Confirm whether reporting continues into March and April 2027.
- The phase table says the pilot runs **January 18–February 28**, while the Gantt says **January 4–31**. This schedule follows the Gantt. Confirm the correct window with the project lead.
- Use `weekly-reports/TEMPLATE.md` for every report. Week 1 is already drafted as `WEEK-01-2026-11-03.md`.

### 6.2 Weekly Architecture Schedule

| Week | Period | Phase | Architecture workstream | Concrete build output | Data ingestion target | Acceptance / exit |
|---:|---|---|---|---|---|---|
| 1 | Nov 3–8, 2026 | Planning | Scope, source inventory, registry schema, deployment decisions | Architecture decision record: FastAPI + Fargate + Aurora/pgvector/PostGIS + S3; source inventory; cost model; evaluation plan; WebGIS location-handoff contract | None; source inventory and access letters only | Scope signed off; pilot LGUs chosen |
| 2 | Nov 9–15, 2026 | Foundation | AWS baseline and repository | VPC, subnets, S3 buckets, ECR, ECS cluster, Aurora cluster, Secrets Manager, GitHub Actions; FastAPI health endpoint; document registry tables | 10–20 sample documents for parser tests | Dev environment deploys end to end |
| 3 | Nov 16–22, 2026 | Foundation | Ingestion pipeline v1 | PyMuPDF/Docling parser, Tesseract OCR, normalization, metadata extraction, chunk schema, Titan embeddings, pgvector index | **100–500 validated documents; first production ingestion** | 20 golden questions answered with citations |
| 4 | Nov 23–29, 2026 | Core build | Hybrid retrieval | Postgres full-text + pgvector search, PSGC/location filters, reranker integration, citation contract, chat UI shell | 500–1,000 cumulative | Retrieval baseline with citations |
| 5 | Nov 30–Dec 6, 2026 | Core build | API and cache | `/chat`, `/documents`, `/feedback` endpoints; SSE streaming; Redis exact/semantic cache; rate limits; admin auth | 1,000–1,500 cumulative | API contract stable; cache hit rate measurable |
| 6 | Dec 7–13, 2026 | Core build | LLM orchestration | Cheap/premium router, prompt templates, structured answer schema, citation verifier, refusal path | 1,500–2,000 cumulative | End-to-end answer with citations |
| 7 | Dec 14–20, 2026 | Core build | Frontend and observability | Chat UI, source cards, location selector, API integration, Langfuse/CloudWatch traces, internal demo, metrics baseline | 2,000–2,500 cumulative | Core build complete; demo works |
| 8 | Dec 21–27, 2026 | Product | Location intelligence and validation | PSGC resolver, geocoder, disambiguation UI, WebGIS location handoff, document validation workflow, evaluation set | 2,500–3,500 cumulative | Location-aware retrieval; validation set ready |
| 9 | Dec 28–Jan 3, 2027 | Product | Evaluation and security | RAGAS + custom harness, golden-set run, WAF/rate limits, secrets review, PII redaction, load test | 3,500–5,000 cumulative; pilot-ready minimum | Metrics compared with targets |
| 10 | Jan 4–10, 2027 | Pilot | Pilot deployment | Production deploy for selected LGUs, telemetry, feedback capture, cost dashboard, incident runbook | 5,000–6,500 cumulative | Pilot live |
| 11 | Jan 11–17, 2027 | Pilot | Quality and cost tuning | Retrieval/reranker tuning, context limits, cache tuning, premium routing review, latency fixes | 6,500–8,000 cumulative | Pilot-ready; metrics meet targets |
| 12 | Jan 18–24, 2027 | Pilot | LGU feedback loop | Weekly feedback triage, document refresh, bug fixes, cost anomaly review | 8,000–10,000 cumulative; cost-model target | Weekly feedback loop operating |
| 13 | Jan 25–31, 2027 | Pilot | Pilot closeout | Pilot report, actual cost vs model, scale-up plan, usage analysis | 10,000+; refresh and fill gaps | Pilot report draft |
| 14 | Feb 1–7, 2027 | Hardening | Security and reliability | Security/privacy review, backup/restore test, failover, prompt-injection tests, rate-limit tuning | 10,000+; fill gaps | Stable pilot |
| 15 | Feb 8–14, 2027 | Hardening | Documentation and cost optimization | Runbook, architecture/API docs, IaC cleanup, Aurora vs RDS review, reranker cost review | 10,000+; stable | Documentation draft |
| 16 | Feb 15–21, 2027 | Hardening / paper | Turnover package | Training, handover checklist, paper draft, final metrics | 10,000+; stable | Turnover package draft |
| 17 | Feb 22–28, 2027 | Turnover | Final turnover | Final report, ownership transfer, closeout | 10,000+; final corpus | Final turnover |

### 6.3 Weekly Report Fields

Each weekly report should follow `weekly-reports/TEMPLATE.md`:

- Name, role, team, period covered, and overall status.
- Assigned tasks with verifiable percentage completion.
- Proof of output: commits, documents, dashboards, screenshots, or demo links.
- Issues encountered and the person or decision needed to unblock them.
- Next week plan.
- Signature, position, project, and date submitted.

---

## 7. Open Decisions

1. **Region:** `ap-southeast-1` for latency vs `us-east-1` for model access or credits.
2. **Bedrock vs direct APIs:** procurement and governance choice, not an architecture change.
3. **Aurora vs RDS:** revisit after 2–3 months of steady usage.
4. **Pilot LGUs:** needed before Week 3.
5. **WebGIS handoff:** confirm that location can be passed while map data remains excluded.
6. **DROMIC PII:** confirm whether DROMIC reports are included and how personal data is handled.
7. **Reporting duration:** 17 weeks (Nov–Feb) vs the deck's six-month engagement.
8. **Fargate sizing and worker cost:** reconcile Section 12.1 and Section 13.3 before procurement.
9. **Budget and credits:** confirm the AWS account, budget owner, and any available credits.

---

## 8. References

- Main report: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`
- GFS comparison: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\GFS-VS-KATATAGAN-IMPLEMENTATION-COMPARISON.md`
- Weekly template: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\weekly-reports\TEMPLATE.md`
- Week 1 report: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\weekly-reports\WEEK-01-2026-11-03.md`
- GFS blueprint: `C:\Users\Kevin Vega\gfs-v2-study\GFS-V2-ARCHITECTURE-AND-BLUEPRINT.md`
- AWS Fargate pricing: https://aws.amazon.com/fargate/pricing/
- Aurora pricing: https://aws.amazon.com/rds/aurora/pricing/
- Amazon Bedrock pricing: https://aws.amazon.com/bedrock/pricing/
- CloudFront pricing: https://aws.amazon.com/cloudfront/pricing/
