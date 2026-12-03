# Katatagan AI - NOAH Website Tech Stack and Integration Analysis

**Prepared by:** Kevin G. Vega, AI Engineer  
**Project:** Katatagan AI Component, Project NOAH  
**Date:** November 5, 2026  
**Status:** Analysis draft for review  
**Scope:** Public, unauthenticated review of `https://noah.up.edu.ph/` and its shipped front-end bundles.

---

## 1. Executive Summary

- **Angular is confirmed.** The public site is an Angular single-page application. The page contains `<noah-root>`, loads `runtime.js`, `polyfills.js`, and `main.js` as ES modules, and lazy-loads route chunks.
- **Django is strongly indicated, but not fully confirmed for `noah-api.up.edu.ph`.** The front-end code explicitly opens a WebSocket and logs `Connected to Django relay` for the ULAP lightning service. The IoT API also returns DRF-style pagination (`results`, `next`, `previous`). However, `noah-api.up.edu.ph` timed out from the current network, so its framework was not directly verified.
- **NOAH is not a single application.** It is an Angular front end served by nginx, with several separate services: `noah-api` for sensors, `webgis-static` for hazard/weather assets, `iot-noah` for IoT sensors and login, `ulap-api` for the lightning relay, and `panahon` for affected-barangay data.
- **The main architecture plan assumes a React/Next.js chat UI. NOAH is Angular.** A React chat cannot be dropped directly into the existing Angular shell. For the pilot, use a separate chat app with a deep-link handoff and an optional iframe panel. Build a native Angular component only if NOAH requires tighter visual integration.
- **Recommended integration:** additive, not a fork of WebGIS. NOAH passes location context (latitude, longitude, PSGC, viewport) to Katatagan. Katatagan uses location to filter and rank **documents**. Map layers remain display context, not evidence.
- **Recommended MVP:** a Katatagan chat page that accepts a location payload, plus an optional embedded panel inside NOAH. Use a same-origin reverse proxy such as `https://noah.up.edu.ph/katatagan/` or an allowlisted CORS origin to avoid cross-origin problems.
- **Do not depend on undocumented NOAH APIs without an agreement.** The endpoints visible in the bundle are production endpoints, but they have no public contract. Treat them as integration candidates, not stable interfaces.

**Direct answer:** Angular: **yes, confirmed**. Django: **yes for the NOAH backend ecosystem based on strong front-end evidence, but not yet directly confirmed for the `noah-api` host**.

---

## 2. What Was Reviewed

| Item | Method | Result |
|---|---|---|
| Public homepage | HTTP GET | HTTP 200, nginx/1.24.0 (Ubuntu) |
| HTML shell | Source inspection | Angular root element and module scripts |
| JavaScript bundles | Downloaded and searched | Routes, API hosts, WebSocket URLs, framework evidence |
| API hosts | DNS and HTTP probes | Some reachable; `noah-api` blocked from this network |
| Endpoint paths | Static search of bundles | Sensor, IoT, lightning, WebGIS, and affected-barangay paths |
| Authenticated behavior | Not tested | No login, no write actions, no crawl |
| Security testing | Not performed | No vulnerability scan or penetration test |

This is a public-surface review. It does not prove how the backend is implemented internally, and it is not a security assessment.

---

## 3. Confirmed Frontend Stack

| Layer | Evidence | Assessment |
|---|---|---|
| SPA framework | `<noah-root>`, `runtime.js`, `polyfills.js`, `main.js`, route chunks | **Angular confirmed** |
| Routing | Client-side routes such as `know-your-hazards`, `weather-updates`, `noah-studio`, `noah-playground` | Angular Router |
| Build style | Module scripts, lazy-loaded chunks, critical CSS inlining | Modern Angular production build |
| PWA | `<link rel="manifest" href="manifest.webmanifest">` | Installable/offline-capable shell |
| Map rendering | Mapbox GL JS references in the bundle | Mapbox-based WebGIS |
| Web server | `Server: nginx/1.24.0 (Ubuntu)` | nginx front end |
| Fonts and UI | Nunito, Material Icons, CSS variables | Existing NOAH design system |
| API style | Separate service hosts and JSON endpoints | Decoupled front end and backends |

The exact Angular major version is not exposed in the production HTML. The route structure, module scripts, and compiled output are sufficient to confirm Angular, but not to pin the version.

---

## 4. Backend and Service Map

| Host | Role | Evidence | Status |
|---|---|---|---|
| `noah.up.edu.ph` | Angular front end and reverse proxy | HTML shell; `/api/` returns 502; `/admin/` returns the Angular app | Reachable |
| `noah-api.up.edu.ph` | Sensor API | Bundle sets `BASE_URL="https://noah-api.up.edu.ph"` and calls `/api/sensors/` and `/api/sensor-data/` | DNS resolves; TCP 443 timed out |
| `webgis-static.up.edu.ph` | Static WebGIS and hazard assets | GeoJSON, PNG, WebM, wind, rainfall, volcano, typhoon, critical-facility paths | Referenced by the front end |
| `iot-noah.up.edu.ph` | IoT sensor API and login | `POST /login/`; `/api/iot-sensors/`; `/api/iot-data/`; `/api/iot-data-latest/` | Referenced by the front end |
| `ulap-api.up.edu.ph` | Lightning relay and WebSocket | `/api/lightning/start/`, `/api/lightning/stop/`, `wss://ulap-api.up.edu.ph/ws/` | Root returned 404 behind Cloudflare |
| `panahon.up.edu.ph` | Affected-barangay and archive data | `/affected_brgy/?affected=yes`, `/api/latest-results/` | Referenced by the front end |
| `noahcenter.up.edu.ph` | Related NOAH site | Bundle reference | Not analyzed |
| `resilience.up.edu.ph` | Related UP resilience site | Bundle reference | Not analyzed |

### 4.1 Front-end hosting behavior

- `https://noah.up.edu.ph/` returned HTTP 200 with the Angular shell.
- `https://noah.up.edu.ph/api/` returned HTTP 502. This indicates that `/api/` is proxied to a separate backend that was unavailable at the time of testing, or that the route is not configured on the front-end host.
- `https://noah.up.edu.ph/admin/` returned the Angular app, not a Django admin login. The SPA fallback catches unknown paths, so `/admin/` on the front-end host is not evidence of a Django admin.
- The front-end host resolves to `202.92.141.56`; `noah-api` resolves to `202.90.159.10`. They are separately addressed and likely separately deployed.

### 4.2 Static WebGIS assets

The bundle references a large set of static assets under `https://webgis-static.up.edu.ph/api`, including:

- `typhoon_track/multi_typhoon.geojson`
- `critical_facilities/schools.geojson`
- `critical_facilities/hospitals.geojson`
- `volcanoes/active_volcano_rad.geojson`
- `rainfall/rainmap_gtif_day1.png`
- `wind/wind_grid.json`
- `hazards/ph_combined_tileset.json`
- `4As/combined_fl_bgy.json`
- `lightning/lightning.geojson`

These are primarily static or precomputed assets. They are not a general-purpose Django API.

---

## 5. Angular Confirmation

Angular is confirmed by multiple independent signals:

1. **Root element:** the page contains `<noah-root></noah-root>`.
2. **Module bootstrap:** the page loads `runtime.js`, `polyfills.js`, and `main.js` with `type="module"`.
3. **Lazy chunks:** the production bundle loads numbered chunks such as `485.js`, `532.js`, `609.js`, `665.js`, `746.js`, `838.js`, `862.js`, and `76.js`.
4. **Angular Router paths:** the bundle contains client-side routes including `know-your-hazards`, `weather-updates`, `noah-studio`, and `noah-playground`.
5. **Angular runtime strings:** the compiled bundle contains Angular runtime identifiers and route/outlet code.
6. **Critical CSS inlining:** the document contains Angular build artifacts consistent with a production Angular build.

**Conclusion:** Angular is confirmed. The exact Angular version is not confirmed from the public build.

---

## 6. Django Confirmation

### 6.1 Evidence for Django

- **Explicit runtime log:** the lightning service in `532.js` opens:

  ```text
  wss://ulap-api.up.edu.ph/ws/
  ```

  On connection it logs:

  ```text
  Connected to Django relay
  ```

  This is direct evidence that the ULAP real-time lightning relay is Django-based.

- **DRF-style pagination:** the IoT client reads `results`, `next`, and `previous`, and requests pages with `page` and `page_size=1000`. This is the default pagination shape of Django REST Framework.

- **Django-style endpoints:** the front end calls `POST https://iot-noah.up.edu.ph/login/` with `username` and `password`, plus `/api/iot-sensors/`, `/api/iot-data/`, and `/api/iot-data-latest/`. These are consistent with Django and DRF conventions.

- **NOAH API shape:** the sensor client calls `https://noah-api.up.edu.ph/api/sensors/` and `/api/sensor-data/?sensor=...`. The path structure is consistent with a Django/DRF backend, but this host was not directly reachable.

### 6.2 What is confirmed and what is not

| Claim | Status | Reason |
|---|---|---|
| NOAH front end is Angular | **Confirmed** | Multiple front-end signals |
| ULAP lightning relay is Django | **Confirmed** | Runtime log says `Connected to Django relay` |
| IoT API uses DRF-style pagination | **Strongly indicated** | `results`, `next`, `previous`, `page_size` |
| `noah-api.up.edu.ph` is Django | **Not directly confirmed** | Host resolved but TCP 443 timed out |
| NOAH back end as a whole is Django | **Strongly indicated** | Multiple Django/DRF-style services in the same front end |

**Conclusion:** Django is the most likely backend framework for the NOAH service family. The `noah-api` host should still be confirmed directly before it is written into a formal architecture document as fact.

### 6.3 How to close the gap

Run these checks from a network that can reach `noah-api.up.edu.ph`:

```bash
curl -i https://noah-api.up.edu.ph/
curl -i https://noah-api.up.edu.ph/api/
curl -i https://noah-api.up.edu.ph/admin/
curl -i https://noah-api.up.edu.ph/api/schema/
```

Look for:

- A Django admin login page at `/admin/`.
- A DRF browsable API at `/api/`.
- `Server` headers such as `WSGIServer` or `gunicorn`.
- A DRF authentication response such as `{"detail":"Authentication credentials were not provided."}`.
- CSRF cookies or Django session cookies.

The simplest path is to ask the NOAH team directly which framework and API gateway serve `noah-api.up.edu.ph`.

---

## 7. Integration Constraints

1. **Document-only evidence stays.** Location can filter documents, but hazard rasters, map tiles, and sensor readings are not document evidence. This preserves the scope in the main architecture plan.
2. **Do not fork the WebGIS.** The integration should add a chat entry point and a location handoff, not replace or restructure the Angular app.
3. **Location is a filter, not a fact.** A location selects and ranks documents. It does not create a citation.
4. **The chat UI must fit Angular.** A React/Next.js chat is not a native Angular component. Use a separate app or an Angular wrapper.
5. **The NOAH APIs are undocumented.** Treat them as integration candidates, not guaranteed contracts.
6. **No write access by default.** Katatagan should not create, update, or delete NOAH data during the pilot.
7. **Do not put precise location in logs.** Use a request ID and coarse location fields in logs; keep precise coordinates in the request body only.
8. **PWA caching needs care.** A service worker may cache the NOAH shell. Version the chat assets and never cache chat responses or API responses.

---

## 8. Integration Options

| Option | How it works | Coupling | Effort | Recommendation |
|---|---|---|---|---|
| **A. Deep-link handoff** | NOAH opens `https://katatagan.example/chat?lat=...&lon=...&psgc=...` or passes a short-lived session token | Low | Low | **Recommended MVP** |
| **B. Embedded iframe panel** | NOAH opens a side panel or modal containing the Katatagan chat app | Low to medium | Medium | **Recommended if iframe policy is acceptable** |
| **C. Native Angular component** | Build the chat as an Angular component that calls the Katatagan API | Medium | High | Later, if NOAH requires a fully native look |
| **D. Same-origin reverse proxy** | Serve Katatagan at `https://noah.up.edu.ph/katatagan/` through nginx or CloudFront | Medium | Low to medium | **Recommended for CORS and CSP simplicity** |
| **E. Backend-to-backend integration** | NOAH server calls Katatagan API; browser never sees the API key | High | High | Later, for SSO, audit, and rate control |

### 8.1 Recommended combination

For the pilot, use **A + B + D**:

- Deep link is the fallback and the simplest entry point.
- An iframe panel gives an in-page experience without rewriting the Angular app.
- A same-origin reverse proxy avoids CORS and simplifies CSP.

If NOAH rejects iframes, use **A + D** and open Katatagan in a new tab or a full-page route.

### 8.2 Why not a native Angular component now

A native component means rewriting the chat UI in Angular, duplicating design tokens, and coupling the release cycle to the NOAH app. That is justified only if the chat must be visually indistinguishable from NOAH or if iframes are prohibited. The separate app is faster to ship and easier to test.

---

## 9. Recommended Integration Architecture

```mermaid
flowchart LR
    U[User] --> N[NOAH Angular SPA]
    N -->|location context| K[Katatagan chat panel]
    K -->|POST /v1/chat| A[Katatagan API]
    A --> R[RAG orchestrator]
    R --> D[(Document registry + pgvector)]
    R --> M[LLM and embedding APIs]
    N --> W[NOAH WebGIS APIs]
    W -. display only .-> N
    K -->|answer + citations| U
```

The integration boundary is the location payload and the chat API. Katatagan does not read NOAH map layers directly.

### 9.1 Handoff sequence

```mermaid
sequenceDiagram
    participant U as User
    participant N as NOAH Angular
    participant K as Katatagan panel
    participant A as Katatagan API

    U->>N: Select a location or open chat
    N->>K: postMessage(location)
    U->>K: Ask a question
    K->>A: POST /v1/chat with question + location
    A-->>K: Answer + citations + location used
    K-->>U: Render answer and sources
```

---

## 10. Interface Contract

### 10.1 Location payload

```json
{
  "lat": 14.5995,
  "lon": 120.9842,
  "psgc": "133900000",
  "display_name": "Manila, Metro Manila",
  "source": "noah_webgis",
  "confidence": 0.98,
  "viewport": {
    "zoom": 12,
    "bbox": [120.90, 14.52, 121.08, 14.68]
  },
  "display_context": {
    "hazard_layers": ["flood"],
    "note": "Display context only; not evidence."
  }
}
```

| Field | Required | Purpose |
|---|---|---|
| `lat`, `lon` | Yes, unless `psgc` is present | Geocoding and document filtering |
| `psgc` | Preferred | Stable Philippine location identifier |
| `display_name` | Yes | User-facing confirmation |
| `source` | Yes | `noah_webgis`, `geolocation`, `manual`, or `url` |
| `confidence` | Optional | Triggers disambiguation below a threshold |
| `viewport` | Optional | Display and ranking context |
| `display_context` | Optional | Map layers shown to the user; never treated as evidence |

Rules:

- Prefer PSGC over free-text names.
- If the location is ambiguous, ask the user to confirm the province or city.
- Do not use map layers as citations.
- Do not store precise coordinates longer than needed.

### 10.2 `postMessage` events

| Event | Direction | Purpose |
|---|---|---|
| `katatagan:ready` | Katatagan to NOAH | Panel is ready to receive location |
| `noah:location` | NOAH to Katatagan | Location changed or selected |
| `katatagan:ask` | NOAH to Katatagan | Open chat with a preselected question |
| `katatagan:resize` | Katatagan to NOAH | Request a panel height change |
| `katatagan:error` | Katatagan to NOAH | Report a recoverable error |

Validate `event.origin` on both sides. Do not accept wildcard origins in production.

### 10.3 Chat API request

```json
{
  "question": "What should I prepare for flooding in this barangay?",
  "location": {
    "psgc": "133900000",
    "display_name": "Manila, Metro Manila"
  },
  "locale": "en",
  "session_id": "optional"
}
```

### 10.4 Chat API response

```json
{
  "answer": "Grounded answer text.",
  "citations": [
    {
      "doc_id": "DOC-000123",
      "title": "Barangay Disaster Preparedness Guide",
      "publisher": "Example LGU",
      "date": "2025-06-01",
      "page": 12,
      "section": "Flood Preparedness",
      "url": "https://example.gov.ph/document",
      "excerpt": "Short supporting excerpt."
    }
  ],
  "location_used": {
    "psgc": "133900000",
    "display_name": "Manila, Metro Manila"
  },
  "refusal": null,
  "request_id": "req_01J...",
  "latency_ms": 1840
}
```

If no document supports the answer, return a refusal with a reason instead of generating an unsupported answer.

---

## 11. Phased Implementation Plan

The integration should fit inside the existing 17-week Katatagan schedule and land before the pilot launch.

| Phase | Work | Output |
|---|---|---|
| **0. Discovery** | Confirm NOAH owners, API access, SSO, CSP/CORS policy, and whether iframes are allowed | Integration decision record |
| **1. Contract** | Freeze location payload, `postMessage` events, chat request/response, citation schema | Versioned interface spec |
| **2. Deep-link MVP** | Add a Katatagan route that accepts a location payload and opens a chat session | Working handoff demo |
| **3. Embedded panel** | Add an iframe or web component to a NOAH page; sync location and panel size | In-page pilot experience |
| **4. Same-origin proxy** | Route `/katatagan/` and `/katatagan-api/` through nginx or CloudFront | No CORS; simpler CSP |
| **5. Hardening** | Add rate limits, request IDs, telemetry, accessibility, and mobile checks | Pilot-ready integration |
| **6. Evaluation** | Test ambiguous locations, missing documents, slow API, and offline shell behavior | Signed-off acceptance report |

### 11.1 Dependencies

- NOAH team must approve the entry point and the location handoff.
- NOAH team must confirm whether the chat may be iframed and which origin to allow.
- UPRI must provide the production domain and TLS certificate.
- Katatagan must expose a stable API and a public health endpoint.
- The pilot LGUs and document owners must be confirmed before location coverage is advertised.

---

## 12. Security and Privacy

| Control | Requirement |
|---|---|
| Transport | HTTPS only; HSTS at the edge |
| Origin control | Allowlist `https://noah.up.edu.ph`; no wildcard CORS |
| Framing | `Content-Security-Policy: frame-ancestors https://noah.up.edu.ph` if iframing |
| Authentication | UPRI SSO/OIDC for staff; anonymous public chat only if approved |
| Authorization | No write access to NOAH systems during the pilot |
| Secrets | Store LLM/API keys in Secrets Manager; never in the browser |
| Rate limiting | Per IP and per session at CloudFront/WAF and at the API |
| Logging | Request ID and coarse location; no full question text or precise coordinates by default |
| PII | Do not ingest DROMIC or personal data without a separate policy |
| Retention | Short retention for chat logs; documented deletion policy |
| Audit | Log admin actions, document approvals, and configuration changes |

If the chat is embedded in an iframe, the Katatagan response must not send `X-Frame-Options: DENY`. Use CSP `frame-ancestors` instead of a blanket deny.

---

## 13. Risks and Open Questions

| Risk | Impact | Mitigation |
|---|---|---|
| `noah-api` cannot be reached from this network | Django confirmation remains partial | Run probes from UP network or ask the NOAH team |
| NOAH APIs are undocumented | Integration may break without notice | Get an API contract or use only the location handoff |
| React/Next.js chat does not fit Angular | Rework or awkward embedding | Use a separate app with iframe/deep link for the pilot |
| CORS or CSP blocks the panel | Chat fails in production | Use a same-origin proxy and test preflight requests |
| iframes are prohibited | In-page panel is not possible | Fall back to a new-tab deep link or native Angular component |
| Precise location in URLs | Privacy leak through logs/referrers | Use a short-lived token or POST body |
| Map data is mistaken for evidence | Scope violation and weak citations | Keep `display_context` separate; never cite map layers |
| PWA cache serves a stale shell | Users see an old chat version | Version assets; skip caching for API and chat routes |
| API rate limits or model quotas | Pilot outage | Add retries, queues, and a graceful fallback message |
| No owner for the integration | Schedule slip | Name a NOAH front-end owner and a Katatagan owner |

### 13.1 Questions for the NOAH team

1. Which framework and API gateway serve `noah-api.up.edu.ph`?
2. Can the NOAH Angular app add a chat route or a side panel?
3. Is iframing allowed? Which origin should be allowlisted?
4. Is there an existing SSO/OIDC provider for staff and LGU users?
5. Which NOAH APIs are stable enough to integrate with?
6. Can NOAH pass PSGC and coordinates from the WebGIS?
7. What are the CSP and CORS policies for `noah.up.edu.ph`?
8. Who approves the chat copy, branding, and disclaimer?
9. What is the policy for precise location and chat transcript retention?

---

## 14. Acceptance Criteria

| Area | Criterion |
|---|---|
| Entry point | A user can open Katatagan from NOAH in one click |
| Location | The selected NOAH location appears in Katatagan and is used for document filtering |
| Answer quality | Every answer has citations or an explicit refusal |
| Scope | No map layer or sensor reading is cited as document evidence |
| Latency | First token within 3 seconds at pilot volume; full answer within 10 seconds |
| Mobile | The panel works on a phone-width viewport |
| Accessibility | Keyboard navigation and screen-reader labels are present |
| Security | No CORS errors; no secrets in the browser; rate limits active |
| Observability | Each request has a request ID and latency metric |
| Fallback | If the API is down, the user sees a clear retry message |

---

## 15. Recommendation

1. **Write Angular into the architecture as confirmed.** The public NOAH site is Angular.
2. **Describe Django as strongly indicated, not fully confirmed for `noah-api`.** The ULAP relay is explicitly Django; the IoT API is DRF-style; `noah-api` needs a direct check.
3. **Do not rebuild NOAH.** Add a Katatagan entry point, a location handoff, and a chat panel.
4. **Use a separate chat app for the pilot.** Avoid a React-inside-Angular rewrite.
5. **Start with a deep link and an iframe panel.** Add a native Angular component only if required.
6. **Serve Katatagan under the NOAH domain through a reverse proxy.** This removes CORS and simplifies CSP.
7. **Keep the document-only rule.** Location filters documents; map layers remain display context.

---

## 16. Evidence Log

### 16.1 URLs

- `https://noah.up.edu.ph/` - HTTP 200, Angular shell, nginx/1.24.0 (Ubuntu)
- `https://noah.up.edu.ph/api/` - HTTP 502
- `https://noah.up.edu.ph/admin/` - HTTP 200, Angular SPA fallback
- `https://noah-api.up.edu.ph/` - DNS resolves to `202.90.159.10`; TCP 443 timed out
- `https://noah-api.up.edu.ph/api/sensors/` - transport error from this network
- `https://webgis-static.up.edu.ph/api` - static WebGIS asset base
- `https://iot-noah.up.edu.ph/` - IoT API and login host
- `https://ulap-api.up.edu.ph/` - HTTP 404 at root, Cloudflare, `X-Frame-Options: DENY`
- `https://ulap-api.up.edu.ph/api/lightning/start/` - lightning start endpoint
- `https://ulap-api.up.edu.ph/ws/` - WebSocket endpoint
- `https://panahon.up.edu.ph/affected_brgy/?affected=yes` - affected-barangay endpoint

### 16.2 Front-end files

- `https://noah.up.edu.ph/runtime.js`
- `https://noah.up.edu.ph/polyfills.js`
- `https://noah.up.edu.ph/main.js`
- Lazy chunks: `485.js`, `532.js`, `609.js`, `665.js`, `746.js`, `838.js`, `862.js`, `76.js`, `common.js`

### 16.3 Key strings

- `<noah-root></noah-root>`
- `Connected to Django relay`
- `const D="ulap-api.up.edu.ph"`
- `new WebSocket(wss://${D}/ws/)`
- `BASE_URL="https://noah-api.up.edu.ph"`
- `QCBASE_URL="https://iot-noah.up.edu.ph"`
- `UPRI_S3_BASE_URL="https://webgis-static.up.edu.ph/api"`
- `API_BASE_URL="https://panahon.up.edu.ph"`
- `page_size=1000`, `results`, `next`, `previous`

### 16.4 Commands used

```bash
curl -I https://noah.up.edu.ph/
curl -I https://noah.up.edu.ph/api/
curl -I https://noah.up.edu.ph/admin/
curl -I https://noah-api.up.edu.ph/
curl -I https://noah-api.up.edu.ph/api/
curl -I https://noah-api.up.edu.ph/admin/
```

---

## 17. Bottom Line

The NOAH website is an Angular PWA backed by a set of Django-style services. Angular is confirmed. Django is strongly indicated and explicitly confirmed for the ULAP lightning relay, but the `noah-api` host must be probed from an allowed network before the architecture document states it as fact.

The safest integration is additive: NOAH passes location context to a separate Katatagan chat app, and Katatagan returns document-grounded answers with citations. This preserves the existing WebGIS, avoids a React-in-Angular rewrite, and keeps the document-only scope intact.
