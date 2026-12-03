# Katatagan AI - Week 2 Tasks

**Owner:** Kevin Vega  
**Role:** AI Engineer / Senior Programmer  
**Project:** Project NOAH - Katatagan AI Component  
**Period:** November 9-15, 2026  
**Basis:** Detailed 17-week schedule in `KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md` Section 6.2, Week 1 report Next Week Plan, and architecture plan Section 19.

> The older "first two weeks" list in the architecture plan is more aggressive and overlaps Week 3-4. The detailed 17-week schedule is treated as authoritative here.

## Tasks

| # | Task | Priority | Output / Acceptance |
|---:|---|---|---|
| 1 | Finalize AI pipeline and architecture v1.1 | P0 | Close the region, model, Fargate, and ingestion decisions; update the architecture doc/ADR; project-lead review |
| 2 | Lock the NOAH integration contract | P0 | Confirm `noah-api` stack/API access with NOAH; choose deep link vs iframe vs native Angular; approve the `lat`/`lng`/`label`/`src` handoff contract; see `UPRI-NOAH-REPO-INTEGRATION-ANALYSIS.md`; keep map data excluded |
| 3 | Stand up the AWS dev baseline | P0 | VPC/subnets, S3 buckets, ECR, ECS cluster, Aurora, Secrets Manager, GitHub Actions, FastAPI `/health`; end-to-end dev deploy; budget alarm |
| 4 | Create document registry and ingestion schema | P0 | Migrations for documents, chunks, ingestion runs, validation, access labels, and indexes; verified sample insert |
| 5 | Build the parser test harness | P1 | PyMuPDF/Docling parsing, Tesseract fallback, metadata extraction, and chunking tested on 10-20 sample documents; parse-quality report |
| 6 | Draft the golden set and book expert review | P1 | 20-30 questions with expected answers and citations; first DRRM expert review scheduled with Erica |
| 7 | Reconcile cost/timeline and submit the Week 2 report | P1 | Fix Fargate sizing, AWS region/budget, and timeline conflicts; update cost summary; submit weekly report |
| 8 | Stretch: baseline RAG spike | P2 | One end-to-end path: embed -> pgvector search -> answer with citations/refusal; 5 sample questions; only if tasks 3-5 are ready |

## Exit Criteria

- Dev environment deploys end to end.
- 10-20 sample documents parsed.
- Document registry tables ready.
- 20-30 golden questions drafted.
- NOAH integration and pilot scope signed off.
- Week 2 report submitted.

## Dependencies

- AWS account, budget owner, region, and credits must be confirmed before task 3.
- Sample documents and data-access letters are needed for tasks 4-5.
- DRRM expert availability is needed for task 6.
- NOAH team contact is needed for task 2; send `NOAH-INTEGRATION-HANDOFF.md` as the approval packet.
- Pilot LGU shortlist and data-request letters are shared dependencies with the project lead and Erica.
