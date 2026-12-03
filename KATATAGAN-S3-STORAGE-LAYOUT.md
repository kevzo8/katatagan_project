# Katatagan AI - S3 Storage and Ingestion Layout

**Prepared by:** Kevin G. Vega, AI Engineer  
**Project:** Katatagan AI Component, Project NOAH  
**Date:** November 5, 2026  
**Status:** Design draft for review

---

## 1. Purpose

This document defines the S3 bucket and prefix layout for Katatagan's document ingestion, parsing, retrieval, evaluation, and reporting workflow.

The goals are:

- Make every document easy to locate, parse, reprocess, and audit.
- Keep original documents immutable.
- Keep derived artifacts rebuildable.
- Avoid using S3 prefixes as the primary metadata database.
- Support the document registry, validation workflow, and citation requirements in the main architecture plan.

S3 has **keys and prefixes**, not real folders. The structure below is a naming convention, not a filesystem hierarchy.

---

## 2. Design Principles

1. **Raw documents are immutable.** A new document version gets a new prefix.
2. **Processed artifacts are disposable.** They can be deleted and regenerated from `raw/`.
3. **PostgreSQL is the source of truth.** `doc_id`, versions, location codes, validation status, license, and PII flags live in the document registry.
4. **Every key is deterministic.** Given a `doc_id` and version, the parser can derive the expected paths.
5. **No personal data in keys.** Keys appear in logs and inventory reports; use IDs instead of names.
6. **Only approved documents are searchable.** S3 does not decide publication status; the registry does.
7. **Use separate buckets per environment.** Do not mix dev, staging, and production under one bucket.

---

## 3. Buckets

Use separate buckets for environment and data sensitivity:

```text
s3://noah-katatagan-prod/
s3://noah-katatagan-staging/
s3://noah-katatagan-restricted-prod/
```

- **`noah-katatagan-prod`**: public and internal documents approved for the production knowledge base.
- **`noah-katatagan-staging`**: test corpus, parser experiments, and staging deployments.
- **`noah-katatagan-restricted-prod`**: DROMIC reports or other documents that may contain personal data. Use a separate KMS key and stricter bucket policy.

Bucket names must be globally unique. Add an account or region suffix if the preferred name is unavailable.

---

## 4. Prefix Layout

```text
incoming/{batch_id}/{upload_id}/original.pdf

quarantine/{batch_id}/{upload_id}/
  original.pdf
  reason.json

raw/{source_org}/{doc_type}/{doc_id}/v{version}/
  original.pdf
  source.json
  checksum.sha256

processed/{doc_id}/v{version}/
  parsed/
    text.json
    layout.json
    tables.json
    ocr.json
  chunks/
    chunks.jsonl
    chunk_manifest.json
  embeddings/{embedding_model}/
    vectors.parquet
  metadata.json
  validation.json

manifests/{batch_id}.json
manifests/{batch_id}.done

evals/
  golden/{version}.jsonl
  runs/{run_id}/results.jsonl

reports/{yyyy}/{mm}/...
exports/{yyyy}/{mm}/...
tmp/...
```

### Example keys

```text
raw/dswd/dromic/018f3c2e-7a1b-7c2d-9e4f-123456789abc/v001/original.pdf
raw/ndrrmc/drrm-plan/018f3c2e-7a1b-7c2d-9e4f-123456789abd/v001/original.pdf
processed/018f3c2e-7a1b-7c2d-9e4f-123456789abc/v001/chunks/chunks.jsonl
```

---

## 5. Key Naming Rules

- Use lowercase ASCII.
- Use hyphens for slugs, not spaces or underscores.
- Use UUIDs for `doc_id`; prefer UUIDv7 for time-sortable identifiers.
- Use zero-padded versions: `v001`, `v002`, `v010`.
- Never overwrite `raw/`; create a new version prefix instead.
- Store the original filename in `metadata.json`, not in the key.
- Do not put personal names, addresses, case IDs, or location names in keys.
- Keep location codes in metadata using PSGC codes.

### Suggested slugs

| Field | Suggested values |
|---|---|
| `source_org` | `ndrrmc`, `dswd`, `pagasa`, `phivolcs`, `upri`, `lgu-<slug>` |
| `doc_type` | `disaster-profile`, `dromic`, `drrm-plan`, `law`, `situation-report`, `hazard-report`, `other` |
| `version` | `v001`, `v002`, ... |
| `embedding_model` | `titan-v2`, `bge-m3`, etc. |

---

## 6. What Goes in Each Prefix

| Prefix | Contents | Mutable? | Notes |
|---|---|---|---|
| `incoming/` | New uploads awaiting scan and validation | Yes | Untrusted; expire after processing |
| `quarantine/` | Failed malware, duplicate, or validation cases | No | Keep for audit |
| `raw/` | Original files and source metadata | No | Immutable source of truth |
| `processed/` | Parsed text, layout, tables, OCR, chunks, embeddings | Yes | Rebuildable from `raw/` |
| `manifests/` | Batch inventory, checksums, counts, errors | No | Used for reconciliation |
| `evals/` | Golden sets and evaluation runs | No | Supports regression testing |
| `reports/` | Generated reports and dashboards | Yes | Can be regenerated |
| `exports/` | User-facing exports | Yes | Can be regenerated |
| `tmp/` | Temporary uploads and scratch files | Yes | Short lifecycle |

---

## 7. Metadata and Manifests

### 7.1 Per-document metadata

Store `metadata.json` next to the processed artifacts:

```json
{
  "doc_id": "018f3c2e-7a1b-7c2d-9e4f-123456789abc",
  "version": 1,
  "title": "DROMIC Report example",
  "source_org": "dswd",
  "source_url": "https://example.gov.ph/report.pdf",
  "doc_type": "dromic",
  "psgc_codes": ["PSGC-137404000"],
  "location_names": ["Quezon City"],
  "hazard_types": ["flood"],
  "published_date": "2026-10-30",
  "retrieved_at": "2026-11-05T09:00:00+08:00",
  "language": "en",
  "license": "public",
  "confidentiality": "public",
  "checksum_sha256": "...",
  "parser_version": "pymupdf-docling-tesseract-v1",
  "chunker_version": "layout-chunker-v1",
  "embedding_model": "titan-v2",
  "validation_status": "approved"
}
```

### 7.2 Batch manifest

Store `manifests/{batch_id}.json` after every ingestion batch:

```json
{
  "batch_id": "2026-11-16-batch-001",
  "source_org": "dswd",
  "document_count": 120,
  "approved_count": 112,
  "rejected_count": 8,
  "parser_version": "pymupdf-docling-tesseract-v1",
  "embedding_model": "titan-v2",
  "started_at": "2026-11-16T08:00:00+08:00",
  "completed_at": "2026-11-16T11:30:00+08:00",
  "errors": []
}
```

Write `manifests/{batch_id}.done` only after the batch completes successfully.

---

## 8. Ingestion Flow

1. The API issues a presigned upload URL for `incoming/{batch_id}/{upload_id}/`.
2. S3 emits an event to EventBridge or SQS.
3. The scan worker checks:
   - SHA-256 duplicate against the registry.
   - Malware.
   - Personal data exposure.
4. Approved uploads are copied to `raw/{source_org}/{doc_type}/{doc_id}/v{version}/`.
5. The worker writes `source.json` and `checksum.sha256`.
6. An S3 event on `raw/` triggers the parser worker.
7. The parser writes `processed/{doc_id}/v{version}/`.
8. The validator writes `validation.json` and updates PostgreSQL.
9. Only `approved` documents are indexed for retrieval.
10. The batch manifest is written and reconciled.

Failed uploads go to `quarantine/` with a `reason.json`. They are never silently deleted.

---

## 9. AWS Features to Use

| Feature | Use |
|---|---|
| **S3 EventBridge + SQS + DLQ** | Trigger ingestion and parsing without polling |
| **S3 Versioning + Object Lock** | Protect original documents from overwrite or deletion |
| **S3 Lifecycle** | Expire `incoming/` and `tmp/`; archive old versions to Glacier |
| **S3 Inventory** | Daily reconciliation between S3 and the PostgreSQL registry |
| **S3 Batch Operations** | Re-run parsing or add tags across many documents |
| **SSE-KMS + bucket policies** | Encrypt at rest; separate key for restricted documents |
| **Block Public Access + presigned URLs** | Keep buckets private; uploads only through the API |
| **VPC Gateway Endpoint for S3** | Keep Fargate-to-S3 traffic private |
| **CloudTrail data events + S3 access logs** | Audit reads, writes, and deletions |
| **Amazon Macie + GuardDuty Malware Protection** | Detect PII and malware before publishing |
| **S3 Access Points** | Separate least-privilege access for ingest, serving, and analytics |

---

## 10. Lifecycle and Retention

Proposed defaults; confirm with UPRI records policy:

| Prefix | Lifecycle |
|---|---|
| `incoming/` | Expire 7 days after processing |
| `tmp/` | Expire 7 days |
| `quarantine/` | Keep 90 days for audit, then review |
| `raw/` | Keep; transition superseded versions to Glacier Instant Retrieval after 90 days |
| `processed/` | Keep current version; expire superseded versions after 30–90 days because they are rebuildable |
| `manifests/` | Keep at least 3 years |
| `evals/` | Keep for the project life plus 1 year |
| `reports/`, `exports/` | Keep per records policy; can be regenerated |

Also:

- Abort incomplete multipart uploads after 7 days.
- Enable versioning on `raw/`, `manifests/`, and `evals/`.
- Consider Object Lock on `raw/` if documents require legal immutability.

---

## 11. Security and PII

- Block all public access on every bucket.
- Use SSE-KMS; use a separate KMS key for the restricted bucket.
- Enforce TLS-only bucket policies.
- Use IAM roles with least privilege; no long-lived access keys.
- Use presigned URLs for uploads; never expose the bucket publicly.
- Put DROMIC or other PII-bearing documents in the restricted bucket.
- Enable Macie on the restricted bucket.
- Enable GuardDuty Malware Protection for S3.
- Enable CloudTrail data events for `raw/` and `restricted/`.
- Do not put personal data in object keys, tags, or bucket names.
- Redact PII before indexing if the document does not require it for retrieval.

---

## 12. Parsing-Friendly Conventions

- Store page-level layout with page numbers and bounding boxes.
- Keep section headings in `layout.json` so chunks can cite the section.
- Store chunks as UTF-8 JSONL with:
  - `chunk_id`
  - `doc_id`
  - `version`
  - `page_start`, `page_end`
  - `section_heading`
  - `char_start`, `char_end`
  - `text`
  - `checksum`
- Write `chunk_manifest.json` with parser version, chunker version, chunk count, and embedding model.
- Store original MIME type and filename in metadata.
- Store embeddings as Parquet per batch at high volume; per-document Parquet is acceptable at pilot scale.
- Keep `processed/` deterministic so a parser rerun produces the same paths.

---

## 13. Open Decisions

1. Are DROMIC reports in scope, and do they require the restricted bucket?
2. What retention period does UPRI require for raw documents and manifests?
3. Is Object Lock required for original documents?
4. Should embeddings be stored per document or per batch at nationwide scale?
5. Which AWS region is final: `ap-southeast-1` or `us-east-1`?
6. Who owns the S3 bucket policies and KMS keys?
7. Are public documents allowed to be downloaded directly, or only served through the API?

---

## 14. References

- Main architecture plan: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\KATATAGAN-AI-ARCHITECTURE-AND-IMPLEMENTATION-PLAN.md`
- GFS comparison: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\GFS-VS-KATATAGAN-IMPLEMENTATION-COMPARISON.md`
- Cost, deployment, and timeline summary: `C:\Users\Kevin Vega\gfs-v2-study\katatagan_project\KATATAGAN-COST-DEPLOYMENT-AND-TIMELINE-SUMMARY.md`
- AWS S3 User Guide: https://docs.aws.amazon.com/AmazonS3/latest/userguide/
- S3 Event Notifications: https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html
- S3 Inventory: https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-inventory.html
- S3 Batch Operations: https://docs.aws.amazon.com/AmazonS3/latest/userguide/batch-ops.html
- S3 Object Lock: https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html
