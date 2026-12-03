# NOAH Integration Handoff

**Purpose:** A short coordination packet for the NOAH team. It asks for the minimum approvals needed to connect Katatagan to the NOAH WebGIS without forking or copying the frontend.

**Related analysis:** `UPRI-NOAH-REPO-INTEGRATION-ANALYSIS.md`

## What We Are Asking NOAH to Confirm

1. **Repository and ownership**
   - Is `noah-frontend` the current production frontend?
   - Which branch or release is deployed to `noah.up.edu.ph`?
   - Who reviews a small frontend PR?

2. **Deep-link contract**
   - Approve `lat`, `lng`, `label`, and `src` query parameters on `/know-your-hazards`.
   - The behavior is: center the map on the coordinates, set the current location label, and keep the default view if the parameters are invalid.
   - No change to hazard layers, weather layers, or data sources.

3. **API access**
   - Is `https://noah-api.up.edu.ph` available to Katatagan?
   - What are the expected authentication, rate-limit, and timeout rules?

4. **Optional iframe mode**
   - If NOAH wants an embedded experience, confirm the allowed parent origin and whether `Content-Security-Policy: frame-ancestors` can be updated.
   - This is not required for V1.

5. **Reuse permission**
   - The 16 inspected repos have no declared `LICENSE` file.
   - Katatagan will not copy NOAH code or design assets until NOAH confirms permission in writing.
   - The first requested reuse is limited to the deep-link integration pattern, not the full frontend.

## Proposed V1 Contract

### URL

```text
https://noah.up.edu.ph/know-your-hazards?lat=<lat>&lng=<lng>&label=<label>&src=katatagan
```

Example:

```text
https://noah.up.edu.ph/know-your-hazards?lat=14.6577&lng=121.0709&label=UP%20Diliman&src=katatagan
```

### Parameters

| Parameter | Required | Rule |
|---|---|---|
| `lat` | Yes | Number in `[-90, 90]` |
| `lng` | Yes | Number in `[-180, 180]` |
| `label` | No | Max 120 characters; encode with `encodeURIComponent` |
| `src` | No | Allowlist: `katatagan` |
| `zoom` | No | Optional integer, reasonable map bounds only |

### Behavior

1. If `lat`/`lng` are present and valid, center the map and set the current location.
2. If `label` is present, use it as the display label; otherwise reverse-geocode or show coordinates.
3. If parameters are missing or invalid, keep the current default behavior.
4. Do not change hazard/weather layer selection based on the query string.
5. Do not log coordinates together with personal data.

### Minimal Frontend Change Areas

These are review targets, not code to copy:

- `noah-frontend/src/app/features/know-your-hazards/pages/base/base.component.ts`
- `noah-frontend/src/app/features/know-your-hazards/services/kyh.service.ts`
- `noah-frontend/src/app/app-routing.module.ts`

Suggested implementation: a small route resolver or `ngOnInit` query-param parser that calls the existing `setCurrentLocation`, `setCenter`, and `setCurrentCoords` methods. Add unit tests for valid, invalid, and missing parameters. No new backend service is required.

### Optional `postMessage` Contract

If iframe mode is approved later:

```js
// Parent -> iframe
{ type: 'katatagan:set-location', lat: 14.6577, lng: 121.0709, label: 'UP Diliman' }

// Iframe -> parent
{ type: 'katatagan:ready' }
```

Both sides must validate `event.origin`. NOAH must confirm the CSP `frame-ancestors` change before this is built.

## Acceptance Tests

- Valid URL centers the map on the expected coordinates.
- Label appears in the location field.
- Invalid `lat`/`lng` leaves the default view unchanged.
- Missing parameters leave the default view unchanged.
- A hazard layer selected by the user is not silently changed by the query string.
- The page still loads if `src` is absent or unknown.
- Unit tests cover valid, invalid, and missing parameters.

## Effort Estimate

- Frontend change: roughly 0.5-1 developer day, including tests and review.
- NOAH review: 1-2 review cycles.
- Backend change: none.
- Map data change: none.
- iframe/CSP work: separate estimate, only if requested.

## Suggested Message to NOAH

> Hi [name],
>
> We are finishing the Katatagan AI integration analysis. We would like to connect the Katatagan chat to the NOAH hazard map without forking the WebGIS.
>
> The minimal request is a small `noah-frontend` change that accepts `lat`, `lng`, `label`, and `src` query parameters on `/know-your-hazards`, validates them, and centers the map. Default behavior would be unchanged when the parameters are missing or invalid.
>
> Example:
> `https://noah.up.edu.ph/know-your-hazards?lat=14.6577&lng=121.0709&label=UP%20Diliman&src=katatagan`
>
> Could you confirm:
> 1. Is `noah-frontend` the current production repo, and which branch is deployed?
> 2. Who should review a small PR for this contract?
> 3. Is `noah-api.up.edu.ph` available to Katatagan, and what auth/rate limits apply?
> 4. May we use the NOAH/UPRI name and map link in the Katatagan UI?
>
> We are not copying NOAH code or changing map layers. We can share the one-page contract and test cases before opening the PR.
>
> Thanks,
> Kevin

## Non-Goals

- No fork of `noah-frontend` or `mmda-noah`.
- No change to NOAH hazard or weather data.
- No use of map layers as RAG evidence.
- No client-side Mapbox token in Katatagan.
- No copy of NOAH code or assets before written permission.
- No iframe work until CSP and branding are approved.

## Open Questions

- Does NOAH prefer a query-param handoff, an iframe, or both?
- Should the map link open in a new tab by default?
- Is there an existing analytics or privacy policy for outbound links?
- Does NOAH want a `src=katatagan` marker for attribution or referral tracking?
- Are there accessibility or mobile layout requirements for the location label?
