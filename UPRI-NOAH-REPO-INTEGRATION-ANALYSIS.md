# UPRI-NOAH Repository Analysis and Katatagan Integration

**Date:** 13 November 2026  
**Scope:** All 17 public repositories under `https://github.com/UPRI-NOAH`  
**Method:** GitHub API metadata, README review, and shallow clones of 16 repositories. `dengue-rainfall-dataset` was reviewed from its README only. No code was executed and no application build was run.  
**Local clone cache:** `C:\Users\KEVINV~1\AppData\Local\Temp\opencode\upri-noah-repos\`

## Bottom Line

There is **no production RAG, LLM, OCR, document-ingestion, embedding, or vector-search implementation** anywhere in the UPRI-NOAH organization.

The two "AI" chat widgets are keyword routers:

- `noah-flood-intelligence/index.html:2761` - `generateResponse()` uses a hardcoded keyword-to-answer map.
- `bulkan/frontend/js/lahar-chat.js:28` - `laharResponse()` uses the same pattern.

The most valuable reusable asset is **`noah-frontend`**, the current Angular 21 NOAH web shell. It has a maintained location/search/map experience and an S3 + CloudFront deployment pattern. It does **not** currently support URL-based location deep links or `postMessage`, which is the main integration gap.

**Recommended integration:** keep Katatagan as a separate chat application, add a small query-parameter handoff to `noah-frontend` for location context, and optionally add an iframe/`postMessage` mode later. Do not fork the NOAH WebGIS. Treat map layers as display context, not as evidence for RAG answers.

## 1. Repository Inventory

| Repository | Stack / evidence | Last push | Relevance | Decision |
|---|---|---|---|---|
| `noah-frontend` | Angular 21.2.24, TypeScript 5.9, Mapbox GL 3.32, Node 22/24 | 2026-11-12 | High | Reuse location/search UX and S3/CloudFront pattern; add deep-link PR; do not fork |
| `noah-flood-intelligence` | Single-file HTML, D3, Leaflet, embedded JS | 2026-02-06 | Medium | Reuse floating-chat visual pattern only; do not reuse model or answers |
| `bulkan` | Static HTML/JS, Leaflet, Chart.js, GitHub Pages | 2026-11-12 | Medium | Reuse scheduled snapshot/deploy pattern; not the keyword chat |
| `BAHAR-QC` | Swift/iOS AR, JS, Mapbox Tilequery, Netlify proxy | 2026-10-20 | Low-Medium | Reuse server-side Tilequery proxy/caching pattern; not core |
| `historical-rainfall-fe` | Vue 3, Vite, TypeScript, Leaflet | 2026-09-11 | Low-Medium | Reuse async job/polling UI pattern; not production code |
| `mmda-noah` | Angular 12, Mapbox 2, TypeScript | 2026-03-11 | Low | Stale duplicate of an older NOAH frontend; do not use |
| `turbo_api` | Django REST Framework, GeoJSON, Overpass | 2023-08-18 | Low | Optional POI connector; old, no auth/tests |
| `raspberryshake_api` | Django REST Framework, GeoJSON, Raspberry Shake | 2023-08-18 | Low | Optional earthquake connector; old |
| `app-test-ecs` | Python/Flask, Docker, ECS Fargate | 2021-05-27 | Low | ECS reference only; modernize |
| `mapbox-processor` | Python, shapefile -> GeoJSON -> Mapbox tilesets | 2024-01-17 | Out of scope | Do not reuse |
| `hazard_post_processor` | Python, GeoPandas, Google Drive upload | 2022-07-28 | Out of scope | Do not reuse; contains credential files |
| `community-pantry-ph` | HTML/JS, Supabase, Leaflet | 2026-04-06 | Out of scope | Not an auth/security model |
| `demo-mapbox-intersect` | HTML, Mapbox GL 2, Turf, jQuery | 2023-03-03 | Out of scope | Old demo; hardcoded token |
| `dengue-rainfall-dataset` | R, Excel/CSV, shapefiles | 2026-08-17 | Out of scope | Data product only |
| `2024-foss4g-asia` | Jupyter notebooks | 2025-03-31 | Out of scope | Training material |
| `foss-4g-asia-2023` | Jupyter notebooks | 2023-11-27 | Out of scope | Training material |
| `upri-internship-2025` | Static HTML/CSS/JS template site | 2025-04-08 | Out of scope | No reusable application code |

## 2. The "AI" Repositories Are Not RAG

### 2.1 `noah-flood-intelligence`

This is a single 3,184-line `index.html` file. It loads D3 and Leaflet from CDNs and has no backend, build system, tests, or package manifest.

The chatbot is a keyword router:

```js
// noah-flood-intelligence/index.html:2761
function generateResponse(message) {
  const lower = message.toLowerCase();
  const responses = {
    'noah|what is noah|about noah': `...`,
    'flood|flooding|what causes': `...`,
    // ...
  };
  for (const [keywords, response] of Object.entries(responses)) {
    if (keywordList.some(kw => lower.includes(kw.trim()))) {
      return response;
    }
  }
  return responses.default;
}
```

There is no retrieval, no document corpus, no citations, no confidence score, and no refusal path. The chat UI is reusable as a visual pattern, but the answer logic is not.

The dashboard calls itself a "Bayesian Network," but `computeProbabilities()` at `noah-flood-intelligence/index.html:2196` is a set of hand-coded deterministic formulas:

```js
// noah-flood-intelligence/index.html:2199
p.rainfall = Math.min(state.rainfall / 800, 1.0);
p.antecedent = Math.min(state.antecedent / 150, 1.0);
p.flood_hazard = Math.min(
  (p.rainfall * 0.7 + p.antecedent * 0.3) *
  (1 + state.impervious / 200) *
  (state.catchment / 50),
  1.0
);
```

There is no probabilistic inference library, calibration dataset, uncertainty quantification, or validation. Do not present this as a validated Bayesian model or use its numeric claims as authoritative.

### 2.2 `bulkan`

`bulkan` is a volcano monitoring dashboard with a floating "Lahar" chat widget. The chat is also a keyword router:

```js
// bulkan/frontend/js/lahar-chat.js:28
function laharResponse(msg) {
  const m = msg.toLowerCase();
  if (m.match(/school|priority|critical|classification/)) return '...';
  if (m.match(/alert|level/)) return '...';
  // ...
}
```

The dashboard itself is useful as a pattern: daily Google Sheets sync -> static JSON snapshots -> GitHub Pages deploy. See `bulkan/scripts/sync-sheets.mjs` and `.github/workflows/sync-data.yml`. That pattern is suitable for public, non-sensitive reference data, not for the Katatagan corpus or citations.

## 3. Best Reusable Asset: `noah-frontend`

`noah-frontend` is the only actively maintained, modern application in the organization:

- Angular `21.2.24`
- TypeScript `5.9.3`
- Mapbox GL JS `3.32.0`
- Node `^22.13.0 || ^24.0.0`
- Active development; last push 12 November 2026
- 43 open issues, so integration should be coordinated rather than assumed

### 3.1 Routes and app structure

From `noah-frontend/src/app/app-routing.module.ts:4`:

- `/` - home/landing page
- `/know-your-hazards` - hazard map and location assessment
- `/weather-updates` - rainfall, typhoon, temperature, satellite
- `/noah-studio` - map playground / NOAH Studio

There is no chat route and no document/Q&A feature.

### 3.2 Location services

The frontend already has the pieces needed for a location handoff:

- Browser geolocation: `noah-frontend/src/app/core/services/location.service.ts:7`
- Map center and current coordinates: `noah-frontend/src/app/features/know-your-hazards/services/kyh.service.ts:139`
- Internal place selection from landing page: `noah-frontend/src/app/features/home/pages/landing-page/landing-page.component.ts:26`
- Marker drag + reverse geocode: `noah-frontend/src/app/features/know-your-hazards/components/map-kyh/map-kyh.component.ts:404`
- Mapbox Searchbox forward/retrieve: `noah-frontend/src/app/core/services/map.service.ts:402`
- Reverse geocode: `noah-frontend/src/app/core/services/map.service.ts:446`

### 3.3 Critical integration gap: no URL deep link

`BaseComponent.ngOnInit()` only subscribes to the store:

```ts
// noah-frontend/src/app/features/know-your-hazards/pages/base/base.component.ts:18
ngOnInit(): void {
  this.currentLocation$ = this.kyhService.currentLocation$;
  this.bibliographyUrl = this.router.serializeUrl(
    this.router.createUrlTree(['/bibliography'])
  );
}
```

There is no `ActivatedRoute` query-parameter handling, no route resolver, and no `postMessage` listener. A URL such as:

```text
https://noah.up.edu.ph/know-your-hazards?lat=14.6577&lng=121.0709&label=UP%20Diliman
```

currently does nothing; the map opens at the default center.

### 3.4 Hazard data path is browser-side

`HazardsService` calls Mapbox Tilequery directly from the browser:

```ts
// noah-frontend/src/app/features/know-your-hazards/services/hazards.service.ts:77
const baseURL = `https://api.mapbox.com/v4/${payload.tilesetName}/tilequery/${payload.coords.lng},${payload.coords.lat}.json`;
const params = new HttpParams()
  .set('radius', payload.radius ? String(payload.radius) : '0')
  .set('limit', payload.limit ? String(payload.limit) : '20')
  .set('access_token', environment.mapbox.accessToken);
```

This is fine for display context. It is not a document-grounded evidence source and should not be used to answer DRRM questions without a separate, validated data contract.

### 3.5 Security and deployment notes

- `noah-frontend/src/environments/environment.ts:8` contains a Mapbox public token. Public tokens are designed to be exposed, but they should be URL/scoped and not copied into Katatagan.
- `noah-frontend/src/environments/environment.prod.ts:4` has an empty production token, so the production build expects injection/configuration.
- `noah-frontend/.github/workflows/deploy_production.yml:47` uses `jakejarvis/s3-sync-action` with `--acl public-read` and long-lived `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`.
- `noah-frontend/.github/workflows/deploy_staging.yml:52` deploys via SSH/rsync to a server. That conflicts with the Katatagan "no EC2 at launch" architecture; do not copy the staging workflow.

## 4. Recommended Integration Design

### 4.1 V1: separate chat app + deep-link handoff

Keep Katatagan as its own chat application. Add a "View on NOAH map" action that opens:

```text
https://noah.up.edu.ph/know-your-hazards?lat=<lat>&lng=<lng>&label=<label>&src=katatagan
```

Small PR proposal for `noah-frontend`:

1. In `BaseComponent` or a route resolver, read `lat`, `lng`, `label`, `zoom`, and `src`.
2. Validate `lat` in `[-90, 90]`, `lng` in `[-180, 180]`, `label` length <= 120, and `src` against an allowlist.
3. Call `kyhService.setCurrentLocation(label)`, `setCenter({lat, lng})`, and `setCurrentCoords({lat, lng})`.
4. If invalid or missing, keep the existing default center.
5. Add a unit test for valid, invalid, and missing parameters.

This is a small, low-risk change that gives Katatagan a real integration without forking or changing NOAH's map data.

### 4.2 V1.5: iframe + `postMessage`

If NOAH approves an embedded experience:

- Katatagan provides a location picker/search.
- Katatagan sends `{ type: 'katatagan:set-location', lat, lng, label }` to the iframe.
- NOAH sends `{ type: 'katatagan:ready' }` when the map is ready.
- Both sides validate `event.origin` against an allowlist.
- NOAH must update `Content-Security-Policy: frame-ancestors` and remove/adjust `X-Frame-Options` for the Katatagan origin.

Do not rely on iframe embedding until NOAH confirms the CSP and branding requirements.

### 4.3 V2: same-origin reverse proxy

Only needed if Katatagan requires cookies, SSO, or same-origin API access. Put the NOAH route behind a controlled same-origin path such as `/noah/`. This is more operational work and is not needed for V1.

### 4.4 What not to do

- Do not fork `noah-frontend` or `mmda-noah`.
- Do not modify NOAH hazard/weather layers as part of Katatagan.
- Do not use hazard maps or live weather data as RAG evidence unless the scope and validation plan change.
- Do not copy the keyword chatbots or present their answers as AI.
- Do not copy hardcoded tokens or AWS keys.

## 5. Reusable Patterns, Not Code

### 5.1 Mapbox token proxy and caching

`BAHAR-QC/netlify/functions/tilequery.js` keeps the Mapbox token server-side and uses a tight query:

```js
const TILESET_ID = 'upri-noah.mm_fh_100yr_tls';
// ...
const url =
  `https://api.mapbox.com/v4/${TILESET_ID}/tilequery/${lon},${lat}.json` +
  `?radius=5&limit=1&access_token=${token}`;
```

`BAHAR-QC/BAHAR QC/FloodData.swift:139` caches results on a ~5 m grid to avoid hammering the API. This is a good pattern for any Katatagan location lookup: keep the token server-side, constrain the query, and cache.

### 5.2 Async ingestion/job UI

`historical-rainfall-fe/src/api/client.ts:47` starts a job, then polls:

- `202` -> pending with status/progress
- `200` -> complete with a blob
- `DELETE` -> cancel

The implementation is tied to ngrok and has no auth, but the UX pattern is directly applicable to Katatagan document ingestion: submit -> poll status -> show progress -> download/report.

### 5.3 S3 + CloudFront deployment

`noah-frontend/.github/workflows/deploy_production.yml` shows the right shape:

- build with Node 22
- sync `dist/noah-frontend` to S3
- invalidate CloudFront

For Katatagan, modernize it:

- GitHub OIDC -> short-lived AWS role, not long-lived keys
- CloudFront Origin Access Control (OAC), not `--acl public-read`
- separate staging and production distributions
- no SSH/rsync staging deploy

### 5.4 Scheduled public-data snapshots

`bulkan` syncs Google Sheets to static JSON on a schedule and deploys via GitHub Pages. This is a reasonable pattern for public, non-sensitive reference data. It is not a substitute for the Katatagan ingestion pipeline, access control, provenance, or evaluation.

### 5.5 ECS Fargate reference

`app-test-ecs/task-definition.json` is a minimal Fargate task:

- 0.25 vCPU / 512 MB
- `awsvpc`
- container port 8080

`app-test-ecs/.github/workflows/aws.yml` builds/pushes to ECR and deploys to ECS. It is from 2021, uses older action versions, hardcodes `us-east-1`, and embeds an AWS account ID. Use it only as a checklist, not a template.

## 6. Optional Data Connectors (Out of Scope)

- `turbo_api` - Django DRF views return GeoJSON for Overpass POIs (shelters, fire, police). `api/myapp/views.py:30` writes `data.json` to disk on each request; no auth, no tests. Optional POI context only.
- `raspberryshake_api` - Django DRF views return GeoJSON for Philippine Raspberry Shake stations and earthquakes. `api/stations/views.py:24` is the same pattern. Optional live-hazard context only.
- `mapbox-processor` - bulk shapefile -> GeoJSON -> Mapbox tileset tooling. Useful only if Katatagan starts publishing map layers.
- `hazard_post_processor` - dissolves hazard shapefiles and uploads to Google Drive. Out of scope, and it contains credential files.
- `demo-mapbox-intersect` - old Mapbox/Turf intersection demo. Not production.
- `community-pantry-ph` - Supabase-backed crowdsourced map. It has a client-side "manager password" and anonymous insert policy; it is not an auth model for Katatagan.

## 7. Security and Legal Findings

| Finding | Evidence | Action |
|---|---|---|
| No declared license in the 16 cloned repos | No `LICENSE` file in any clone; GitHub license field empty | Treat code as all-rights-reserved; obtain written permission from NOAH before copying |
| `dengue-rainfall-dataset` declares ODC-ODbL v1.0 | README | Data-only; not relevant to Katatagan code reuse |
| Credential files committed | `hazard_post_processor/client_secrets.json`, `hazard_post_processor/mycreds.txt` | Treat as compromised; notify NOAH; do not copy |
| Hardcoded Mapbox token | `noah-frontend/src/environments/environment.ts:8`, `demo-mapbox-intersect/index.html:239` | Do not copy; scope/rotate; proxy server-side |
| Long-lived AWS keys and public ACL | `noah-frontend/.github/workflows/deploy_production.yml:47` | Use OIDC and OAC in Katatagan |
| Client-side manager password | `community-pantry-ph/data.html:387`, `supabase-setup.sql:32` | Not a security boundary; do not model Katatagan auth on it |
| ngrok bypass header, no auth | `historical-rainfall-fe/src/api/client.ts:74` | Not production |
| Hardcoded AWS account ID | `app-test-ecs/task-definition.json:25` | Parameterize in Katatagan |
| Unsourced numeric claims and "NOAH AI" branding | `noah-flood-intelligence/index.html` | Do not reuse content or product name without review |
| Sparse tests | Only `noah-frontend` and `BAHAR-QC` have meaningful test folders; most repos have none | Add contract tests for any integration |

The license issue is the biggest legal blocker. No NOAH code should be copied into Katatagan until ownership and permission are confirmed in writing.

## 8. What Katatagan Should Pick Up

### P0 - do now

1. **Deep-link contract with `noah-frontend`**
   - Add `lat`, `lng`, `label`, `src` query parameters to `/know-your-hazards`.
   - Validate inputs and write tests.
   - Use it for "View on NOAH map" after a location-specific answer.

2. **Server-side Mapbox proxy**
   - Do not expose a Mapbox token in Katatagan.
   - Reuse the BAHAR-QC pattern: server-side token, tight radius/limit, cache.
   - Use Mapbox Searchbox for the chat location picker.

3. **S3 + CloudFront deployment**
   - Reuse the shape of the NOAH frontend workflow.
   - Replace long-lived keys with GitHub OIDC.
   - Replace public ACL with CloudFront OAC.

### P1 - after the integration contract is approved

4. **Floating chat UI pattern**
   - Borrow the layout and interaction from `noah-flood-intelligence` and `bulkan`.
   - Replace keyword routing with grounded RAG: retrieve -> answer -> cite -> refuse when evidence is insufficient.

5. **Async ingestion status UI**
   - Borrow the 202/200 polling pattern from `historical-rainfall-fe`.
   - Back it with FastAPI jobs, database status, and signed S3 URLs, not ngrok.

### P2 - optional, only if scope expands

6. **POI/earthquake connectors**
   - `turbo_api` and `raspberryshake_api` are old but show the GeoJSON shape.
   - Rebuild as authenticated FastAPI connectors if needed; do not deploy the old Django apps as-is.

7. **Map layer publishing**
   - `mapbox-processor` / `hazard_post_processor` are only relevant if Katatagan publishes its own layers.
   - Current scope does not require this.

## 9. Suggested Week 2 Actions

1. Ask NOAH who owns `noah-frontend`, which branch is production, and whether Katatagan has permission to reuse code/design.
2. Propose the query-parameter contract as a small PR; add it to the Week 2 NOAH integration task.
3. Build a one-page spike: Katatagan button -> `know-your-hazards?lat=14.6577&lng=121.0709&label=UP%20Diliman&src=katatagan`; verify the map centers correctly.
4. If iframe is requested, get CSP/`X-Frame-Options` approval before building it.
5. Implement the Mapbox proxy in the Katatagan backend; do not ship a client-side token.
6. Do not reuse the keyword chatbots; build the grounded RAG skeleton with citations and refusal.
7. Reuse the S3/CloudFront deployment pattern, but with OIDC and OAC.

## 10. Open Questions for NOAH

- Is `noah-frontend` the current production frontend? Which branch/release is deployed?
- Can Katatagan add `lat`/`lng`/`label` query parameters and an optional `postMessage` listener? Who reviews the PR?
- Is `noah-api.up.edu.ph` accessible to Katatagan? What are the auth, rate-limit, and timeout expectations?
- Which map layers may Katatagan display, and which must not be treated as authoritative?
- May Katatagan use NOAH/UPRI logos and the Katatagan name in the UI?
- Are there existing DRRM document repositories, metadata standards, or content APIs?
- What are the data-privacy and retention rules for DROMIC and pilot-LGU documents?
- Can NOAH confirm a license or written permission for reuse of `noah-frontend` code and design patterns?

## Appendix: Evidence Locations

- `noah-frontend` routes: `src/app/app-routing.module.ts:4`
- `noah-frontend` location state: `src/app/features/know-your-hazards/services/kyh.service.ts:139`
- `noah-frontend` map page: `src/app/features/know-your-hazards/components/map-kyh/map-kyh.component.ts:371`
- `noah-frontend` Mapbox search: `src/app/core/services/map.service.ts:402`
- `noah-frontend` hazard tilequery: `src/app/features/know-your-hazards/services/hazards.service.ts:74`
- `noah-frontend` S3/CloudFront deploy: `.github/workflows/deploy_production.yml:47`
- `noah-frontend` staging SSH deploy: `.github/workflows/deploy_staging.yml:52`
- `noah-flood-intelligence` keyword chat: `index.html:2761`
- `noah-flood-intelligence` deterministic "Bayesian" formulas: `index.html:2196`
- `bulkan` keyword chat: `frontend/js/lahar-chat.js:28`
- `bulkan` scheduled sheet sync: `.github/workflows/sync-data.yml:3`
- `BAHAR-QC` tilequery proxy: `netlify/functions/tilequery.js:1`
- `BAHAR-QC` flood cache: `BAHAR QC/FloodData.swift:139`
- `historical-rainfall-fe` job polling: `src/api/client.ts:47`
- `app-test-ecs` Fargate task: `task-definition.json:1`
- `app-test-ecs` ECS deploy: `.github/workflows/aws.yml:44`
- `hazard_post_processor` credentials: `client_secrets.json`, `mycreds.txt`
- `community-pantry-ph` RLS: `supabase-setup.sql:29`
- `community-pantry-ph` client-side manager gate: `data.html:387`

## Addendum — 23 November 2026 re-check

**Method:** GitHub API only: repo list, commits since 12 November, README and file tree of the new repo, and code search. Nothing was cloned or executed.

### What changed

| Repository | Change since 12 Nov | Relevance to Katatagan |
|---|---|---|
| `cool-UP` (**new**, created 19 Nov) | Static Leaflet PWA mapping heat-relief spots around UP campuses (UPRI + YouthMappers, El Niño). OpenStreetMap/Overpass data pipeline, offline service worker, "Near me" geolocation. | Low-Medium: patterns only (see below) |
| `noah-frontend` | 2 commits: basemap R&D (#490/#491), SRTM revert (#502) | **The deep-link gap is still open.** `queryParams` / `ActivatedRoute` appear only in the login components and the weather page; there is no `postMessage`. |
| `bulkan` | Daily automated sheet snapshots only | None new |

The bottom line is unchanged: there is still **no RAG, LLM, OCR, embedding or document-ingestion code** in the organisation. The prototype's retrieval, guardrails, LLM layer and Filipino handling are net-new.

### Licence finding (applies to all 18 repos)

**None of the 18 repositories has a licence file** (GitHub reports `license: none` for every repo). Public visibility does not grant reuse rights; without a licence the default is all rights reserved. Treat everything here as *patterns to learn from, not code to copy* until NOAH/UPRI grants written permission. This matches constraint 5 of the prototype prompt and Open Question 10.3.

### New integration lead: PSGC codes

- **Our side:** the inventory PDFs are keyed by 10-digit PSGC city codes, e.g. `1380900000` = Navotas.
- **NOAH's side:** `noah-frontend` already joins data on PSGC *barangay* codes:
  - `map-playground.component.ts:4930` fetches `https://webgis-static.up.edu.ph/api/4As/affected_psgc.json`
  - it matches on `Bgy_Codes`
- **The link:** a barangay PSGC code contains its city code. NOAH could hand off a city or barangay code and Katatagan could map it to an LGU scope deterministically.

Proposed handoff contract for the V1 deep link (Section 4.1):

```text
https://<katatagan-host>/?psgc=1380900000            # city: Navotas
https://<katatagan-host>/?psgc=<barangay code>       # barangay -> resolves to its city (illustrative)
```

Prefer this over passing a city *name*: there is no spelling ambiguity (Parañaque / Paranaque), it is the government standard, and NOAH already has the codes in its data. The barangay-to-city derivation must be checked against the PSA PSGC publication before relying on it, since the 2023+ PSGC revision changed some code structures.

### Patterns worth borrowing from `cool-UP` (ideas, not code)

1. **Offline-capable PWA shell.** A versioned service worker caches the app shell (stale-while-revalidate) and caches map tiles as you browse, capped at 400. For Katatagan this could cache the UI and the inventory list for field use. The answers still need the server, so the app should show a clear offline state.
2. **Geolocation with graceful fallback.** It tries high accuracy (8 s), then retries with network location (15 s), and shows specific error messages for permission, timeout and https-only cases. This would back a future "Use my location → pick my LGU" feature: point-in-polygon against city boundaries, then auto-select the LGU scope.
3. **Reproducible public-data pipeline.** `fetch_overpass.sh` retries across Overpass mirrors and `build_data.py` applies deterministic tagging rules. This is a model for a later evacuation-centre or critical-facility layer from OSM, which would be *display context only*, not RAG evidence.
4. **Provisional-tag governance.** `TAGS.md` marks the scheme as a draft and says not to bulk-edit OSM until the PH OSM community agrees. The same discipline applies if Katatagan proposes metadata tags for LGU documents.

### Practical note

`cool-UP`'s README runs it on **port 8765**. **Resolved 23 Nov:** the Katatagan prototype now defaults to **8790** (`KATATAGAN_PORT` in `config.env`).

### Updated P0 for Katatagan

- Draft the `?psgc=` deep-link contract and send it to the `noah-frontend` maintainers. This is a small Angular change: read `psgc` in a route and set the location state in `kyh.service.ts`.
- Ask for a licence, or written reuse permission, covering all UPRI-NOAH repos.
- ~~Accept `?psgc=` on the prototype's own page.~~ **Done 23 Nov:** the page accepts `?psgc=` (city or barangay), `?lgu=`, `?q=` (pre-fill only) and `?src=`. A versioned API (`/api/v1/chat`, `/resolve`, `/locations`) with a CORS allowlist and optional API keys is documented in `prototype_noah_rag/API.md`.

## Assessment of these recommendations — 23 November 2026

A review of Sections 4–9 against what the prototype has become: an API-first service with a working UI, not just a chat page.

| Recommendation | Verdict | Notes |
|---|---|---|
| Keep Katatagan separate; don't fork NOAH | **Agree** | Still right. It also sidesteps the licence blocker. |
| V1 deep link into NOAH with `lat`/`lng`/`label` | **Agree, but key it on PSGC** | Ask for `?psgc=` (plus optional `lat`/`lng`). A code is unambiguous, NOAH already uses PSGC data, and it maps 1:1 to Katatagan's scope. `label` is free text and needs sanitising on NOAH's side. |
| V1.5 iframe + `postMessage` | **Defer; offer the API first** | An iframe needs NOAH to change CSP/`frame-ancestors`, which is a policy decision. `/api/v1/chat` lets NOAH render answers natively with no CSP change. Keep the iframe as a fallback if NOAH prefers zero frontend work. |
| P0: server-side Mapbox proxy | **Downgrade to P2** | The prototype shows no map, and the deep link means NOAH does the mapping. Only needed if Katatagan adds its own map. |
| P0: S3 + CloudFront deployment | **Downgrade to P1, and adjust** | S3/CloudFront only fits the static UI. The answers need a Python process (SQLite FTS5, LLM calls), so the backend needs App Runner / ECS Fargate / Lambda. The OIDC + OAC advice is correct when that happens. Nothing should be deployed before NOAH agrees the integration and data-sharing terms. |
| P1: floating chat widget pattern | **Agree, re-scoped** | Best delivered as a small embeddable widget that calls `/api/v1/chat`. It's an easy add-on for NOAH, and the visual idea can be borrowed without copying their code. |
| P1: async ingestion/job UI | **Agree, when ingestion exists** | Becomes relevant with OCR and document upload. Not before. |
| Replace the local server with FastAPI + AWS | **Agree for production, not yet** | The stdlib server is fine for the demo and keeps dependencies at zero. Port when deploying; the `/api/v1` contract and OpenAPI spec carry over. |
| "Don't use hazard maps / live weather as RAG evidence" | **Strongly agree** | Matches the prototype's design: documents are the only evidence. |
| Get a licence or written permission | **Agree, raise priority to P0** | All 18 repos are unlicensed. This blocks even small copied snippets. |
| Section 7 credential findings (`hazard_post_processor`, hardcoded tokens) | **Agree, and act** | Report these to NOAH privately rather than in a public issue. |

**What's missing from the original plan:**

1. **Data-sharing approval for the LLM path.** With the LLM on, document passages go to Groq. NOAH or the LGUs should confirm this is acceptable before any shared deployment.
2. **A golden-set evaluation** (P2 in the report). This is what would let NOAH trust the answers, and it matters more than any infrastructure choice.
3. **OCR.** It's the biggest content gap (824 pages, all of Caloocan). It doesn't depend on NOAH and can start now.
