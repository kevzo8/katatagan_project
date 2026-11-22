# Katatagan RAG API — Integration Guide (v1, prototype)

For frontend and backend developers integrating Katatagan answers into another app (e.g. NOAH).

> **Prototype — not an official NOAH product.** Every answer is restricted to one LGU's indexed documents and cites document and page. Answers are not validated DRRM guidance; keep the disclaimer visible when you render them.

- **Base URL:** `http://<host>:8790/api/v1`. The port is set by `KATATAGAN_PORT`; it defaults to 8790 so it doesn't clash with `cool-UP`'s 8765.
- **Interactive docs:** `GET /api/v1/docs` (Swagger UI, FastAPI server).
- **Machine-readable spec:** `GET /api/v1/openapi.json` (OpenAPI 3.1). FastAPI generates it from the code; the stdlib fallback serves a hand-written copy with the same contract.
- **Format:** JSON, UTF-8.
- **Languages:** English and Filipino/Taglish. The answer comes back in the question's language.

## Three ways to integrate

| Option | Effort on your side | When to use |
|---|---|---|
| **1. Deep link** | One `<a href>` | Fastest. Send users to the Katatagan page already scoped to a place. |
| **2. Call the API from your frontend** | Render the JSON in your UI | You want answers inside your own design. Needs a CORS allowlist entry. |
| **3. Call the API from your backend** | Proxy route + API key | You want to hide Katatagan behind your own API, add your auth, or cache. |

### 1. Deep link

```text
https://<katatagan-host>/?psgc=1380900000                       # city
https://<katatagan-host>/?psgc=<barangay code>&src=noah         # barangay -> its city
https://<katatagan-host>/?lgu=Navotas&q=What%20flood%20hazards%20are%20documented%3F
```

| Param | Meaning |
|---|---|
| `psgc` | 10-digit PSGC city or barangay code. Preferred over a name: no spelling ambiguity. |
| `lgu` | LGU name (`Navotas`, `Navotas City`, `Paranaque` and `Parañaque` all work). |
| `q` | Pre-fills the question box. It is **never auto-sent**, so a link can't spend tokens on its own. |
| `src` | Caller label shown to the user ("Opened from NOAH…"). |

If the code or name isn't covered, the page opens the default LGU and says so.

### 2. Frontend (browser) calls

Ask the Katatagan operator to add your origin to `KATATAGAN_CORS_ORIGINS`, e.g. `https://noah.up.edu.ph,http://localhost:4200`. Origins must match exactly, with no trailing slash. Then:

```ts
const res = await fetch("https://<katatagan-host>/api/v1/chat", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    psgc: "1380900000",            // or: location: "Navotas"
    question: "What drainage or flood-control projects are mentioned?",
    telemetry: false               // omit run details you don't need
  })
});
const data = await res.json();
```

Don't put an API key in browser code. Browser access is controlled by the CORS allowlist.

### 3. Backend (server-to-server) calls

If the operator sets `KATATAGAN_API_KEYS`, send one of the keys:

```bash
curl -X POST https://<katatagan-host>/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $KATATAGAN_API_KEY" \
  -d '{"psgc":"1380900000","question":"Ano ang mga panganib sa pagbaha?"}'
```

If your backend proxies many users, ask the operator to set `KATATAGAN_TRUST_PROXY=true` and forward `X-Forwarded-For`. Otherwise all your users share one rate-limit bucket.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness, API version, engine info. Always public. |
| GET | `/locations` | Covered LGUs with `psgc`, document and page counts, and not-yet-searchable documents. |
| GET | `/resolve?psgc=…` | PSGC city/barangay → LGU. `404 psgc_not_covered` / `400 psgc_invalid`. |
| POST | `/chat` | Ask a question scoped to one LGU. |
| GET | `/stats` | Cumulative LLM usage since server start. |

### `POST /chat` request

| Field | Type | Notes |
|---|---|---|
| `question` | string, ≤ 500 chars | Required. English or Filipino. |
| `psgc` *or* `location` | string | One is required. `location` is one of the names in `/locations`. |
| `use_llm` | bool, default `true` | `false` forces the local extractive engine: no tokens, nothing sent to the LLM provider. |
| `telemetry` | bool, default `true` | `false` drops the `telemetry` object. |
| `persona` | string, optional | Personality preset for AI answers: `formal`, `kapitbahay`, `explainer`, `barangay`, `calm`. It changes tone only; grounding and citation rules are identical. Only preset names are accepted (no free text). The default comes from the server's `LLM_PERSONA`. The list is in `GET /health` → `llm.personas`. |

### `POST /chat` response (200)

```json
{
  "mode": "generated",
  "language": "en",
  "lgu": "Navotas",
  "lgu_psgc": "1380900000",
  "scope": "Navotas City",
  "answer": "Summary of the indexed documents for **Navotas City**:\n\n- Construction of additional “Bombastik” pumping stations [1][2]\n...",
  "bullets": [
    { "text": "Construction of additional “Bombastik” pumping stations", "source_ids": [1, 2] }
  ],
  "sources": [
    { "id": 1, "title": "CLUP 2016-2025 - DRR and CCA Profile", "page": 51, "year": "2013",
      "filename": "1380900000_18.pdf", "snippet": "…", "cited": true, "lgu": "Navotas City" }
  ],
  "llm_note": null,
  "api_version": "1.0"
}
```

There are two ways to render it:

- **Quick:** render `answer` as Markdown. It contains bold, italics, bullets and `[n]` markers.
- **Custom:** render `bullets[]` and look up each `source_ids` entry in `sources[]` by `id`. Show sources with `cited: false` as "also retrieved", or hide them.

| `mode` | Meaning | `bullets` |
|---|---|---|
| `generated` | LLM summary of the retrieved passages, grounding-checked | filled |
| `extractive` | Sentences quoted from the documents (LLM off or fell back) | filled |
| `refusal` | Nothing in this LGU's documents supports an answer | empty |
| `scope-refusal` | The question names a different LGU | empty |
| `out-of-scope` | Not a disaster-risk / DRRM / land-use question | empty |
| `blocked` | Prompt-injection attempt | empty |
| `inventory` | "What documents are available?" listing | empty |

Refusals are **HTTP 200** with a refusal `mode`. Show `answer` to the user as-is.

`llm_note`, when present, explains why an AI summary wasn't produced (rate limit, provider error, failed grounding check). The answer is still valid; it's the extractive version.

### Errors

Every error response is `{ "error": "<message>", "error_code": "<code>" }`. The `psgc_*` and `invalid_location` errors also include a `covered` list.

| HTTP | `error_code` |
|---|---|
| 400 | `invalid_json`, `invalid_location`, `invalid_persona`, `psgc_invalid`, `question_required`, `question_too_long` |
| 401 | `unauthorized` (missing/invalid `X-API-Key`, or origin not allowlisted) |
| 404 | `psgc_not_covered`, `not_found` |
| 413 | `body_too_large` (> 8 KB) |
| 500 | `internal_error` (unexpected server error; safe to retry) |
| 503 | `index_missing` |

## Limits and behaviour

- **Rate limit:** LLM answers are limited to 6 per minute per client and 300 per day in total; both are configurable. Over the limit, answers fall back to extractive (still HTTP 200, with `llm_note`). Refusals and extractive answers aren't limited.
- **Cache:** identical (LGU, question) pairs return the cached AI answer, with `cached: true` and 0 tokens.
- **Latency:** extractive and refusal answers take about 10 ms. AI answers take about 1–1.5 s, or 2–3 s in Filipino because of the extra translation step.
- **Coverage:** 8 NCR LGUs (see `/locations`). Caloocan's only document is scanned, so it always refuses until OCR is added.

## Security notes for operators

- The default bind is `127.0.0.1`. Exposing the service requires `KATATAGAN_HOST`, and you should then set `KATATAGAN_API_KEYS` and an HTTPS reverse proxy.
- CORS stops *other websites* from calling the API through their visitors' browsers. It does **not** stop scripts: `Origin` and `Sec-Fetch-Site` headers can be forged outside a browser. Token spend is bounded by the LLM rate limit and daily cap. For real public exposure, put an API gateway with per-client quotas in front.
- No API keys, LLM keys or personal data are ever returned by the API.
- With the LLM on, questions and retrieved passages go to the configured LLM provider (currently Groq).

## Versioning

- `/api/v1/*` is the stable path. Breaking changes will go to `/api/v2`.
- The unversioned `/api/*` paths are used by the bundled page and may change.
- The `telemetry` object is diagnostic and may change shape between prototype versions, so don't build UI that depends on it.
