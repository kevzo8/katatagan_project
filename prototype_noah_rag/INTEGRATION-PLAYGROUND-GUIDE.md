# Katatagan API — Playground and NOAH Integration Guide

**For:** the NOAH web developer integrating Katatagan answers into the NOAH frontend.
**API version:** v1 (prototype). Full reference: [API.md](API.md). OpenAPI spec: `/api/v1/openapi.json`.

> Katatagan is a prototype, not an official NOAH product. Answers come only from one LGU's indexed documents and always cite document and page. Please keep the disclaimer visible wherever answers are shown.

---

## 1. What you can do with it

| You want to… | Use | Effort |
|---|---|---|
| Try queries and see the raw JSON | **Playground** at `/api/v1/docs` (§3) | None |
| Build the NOAH UI before our server is hosted | **Example responses** in [`examples/`](examples/) (§6) | None |
| Send users from NOAH to Katatagan already scoped to a place | **Deep link** `?psgc=…` (§4) | About 1 hour |
| Show Katatagan answers inside NOAH's own design | **API calls** to `POST /api/v1/chat` (§5) | 1–3 days |

---

## 2. Environments

| Environment | Base URL | Status | Access |
|---|---|---|---|
| Local (Kevin's machine) | `http://127.0.0.1:8790` | Working | Kevin's machine only |
| Vercel demo | `https://katatagan.vercel.app` | The page loads, but the API returns `503 index_missing` until the private index is connected (see `DEPLOYMENT-AND-INGESTION-DESIGN.md` §3.2) | Public |
| Staging (to be agreed) | *TBD* | Planned | CORS allowlist + API key |

**Ask Kevin for:**

1. the staging URL;
2. your origins added to the CORS allowlist, e.g. `http://localhost:4200` and the NOAH staging domain;
3. an API key, only if you'll call from a server (never put it in browser code).

---

## 3. Playground: try queries in the browser (5 minutes)

The API has built-in interactive docs (Swagger UI).

1. Open **`<base-url>/api/v1/docs`**.
2. Expand **`POST /api/v1/chat`** and click **Try it out**.
3. Paste a request body:

   ```json
   {
     "psgc": "1381300000",
     "question": "What flood hazards are documented?",
     "persona": "kapitbahay",
     "telemetry": false
   }
   ```

4. Click **Execute**. You'll see the exact `curl` command, the response code and the JSON body.

**Things to try:**

| Try this | Expect `mode` |
|---|---|
| `"question": "What drainage or flood-control projects are mentioned?", "location": "Navotas"` | `generated` (AI summary) |
| Same, with `"use_llm": false` | `extractive` (quoted sentences, no AI) |
| `"question": "Ano ang mga panganib sa pagbaha?"` | `generated`, with `language: "fil"` |
| `"location": "Makati", "question": "What about Navotas flood hazards?"` | `scope-refusal` |
| `"location": "Caloocan", "question": "What hazards are documented?"` | `refusal` (its only document is scanned) |
| `"question": "What is the capital of France?"` | `out-of-scope` |
| `"question": "What documents are available for this LGU?"` | `inventory` |
| `"psgc": "1381200000"` | HTTP 404, `psgc_not_covered` |

**Also useful:**

- **`GET /api/v1/locations`:** covered cities with PSGC codes and document counts
- **`GET /api/v1/resolve?psgc=…`:** check how a city or barangay code resolves
- **`GET /api/v1/health`:** engine info, including `llm.personas`

---

## 4. Option A: deep link (fastest)

Add a link or button in NOAH that opens Katatagan scoped to the place the user is looking at:

```text
https://<katatagan-host>/?psgc=1381300000&src=noah
https://<katatagan-host>/?psgc=<barangay PSGC>&src=noah&q=What%20flood%20hazards%20are%20documented%3F
```

| Param | Notes |
|---|---|
| `psgc` | A 10-digit city **or barangay** code; barangays resolve to their city. NOAH already uses PSGC barangay codes, e.g. `Bgy_Codes` in `affected_psgc.json`. |
| `q` | Optional. Pre-fills the question box; it is **never auto-sent**. |
| `src` | Shows the user "Opened from NOAH". |

```html
<a [href]="'https://<katatagan-host>/?src=noah&psgc=' + barangayPsgc" target="_blank" rel="noopener">
  Ask Katatagan about this area
</a>
```

Covered cities: Caloocan, Makati, Mandaluyong, Manila, Marikina, Navotas, Parañaque, Quezon City. Codes outside these open the default city with a notice.

---

## 5. Option B: call the API from NOAH (Angular)

### 5.1 Request

`POST /api/v1/chat`, `Content-Type: application/json`

| Field | Required | Notes |
|---|---|---|
| `question` | yes | Up to 500 characters, English or Filipino |
| `psgc` or `location` | one of them | `psgc` is recommended (city or barangay code) |
| `use_llm` | no (default `true`) | `false` returns quoted sentences only: instant, no AI cost |
| `persona` | no | `formal`, `kapitbahay`, `explainer`, `barangay`, `calm` (tone only) |
| `telemetry` | no (default `true`) | Send `false`. Telemetry is for debugging, and its shape may change. |

### 5.2 Response fields you need

| Field | Use it for |
|---|---|
| `mode` | Choosing how to render (table below) |
| `bullets[]` → `{text, source_ids}` | **Render these** as the answer list |
| `sources[]` → `{id, title, page, year, snippet, cited}` | Citations; look up each `source_ids` entry by `id`. Show `cited: true` sources; `cited: false` are optional "also retrieved" items. |
| `answer` | The full answer as Markdown, used for refusal and inventory text (where `bullets` is empty) |
| `scope`, `lgu_psgc` | Showing "Answers from Quezon City documents" |
| `language` | `en` or `fil`; the answer matches the question's language |
| `llm_note` | When present, show it as a small notice ("AI summary unavailable; showing quoted sentences") |

| `mode` | Render as |
|---|---|
| `generated` | "AI summary · cited" label + bullets with citation chips |
| `extractive` | "From the documents" label + bullets with citation chips |
| `refusal`, `scope-refusal`, `out-of-scope`, `blocked` | A neutral notice with the `answer` text. Don't hide these; they're intentional. |
| `inventory` | The `answer` text (a document list) |

Refusals are **HTTP 200**. Only bad requests return 4xx (see API.md → Errors).

### 5.3 Angular service

```ts
// katatagan.service.ts
import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface KatataganBullet { text: string; source_ids: number[]; }
export interface KatataganSource {
  id: number; title: string; page: number; year: string; snippet: string; cited?: boolean; filename: string;
}
export interface KatataganAnswer {
  mode: 'generated' | 'extractive' | 'refusal' | 'scope-refusal' | 'out-of-scope' | 'blocked' | 'inventory';
  answer: string;
  bullets: KatataganBullet[];
  sources: KatataganSource[];
  scope: string;
  lgu_psgc: string;
  language: 'en' | 'fil';
  llm_note?: string;
}

@Injectable({ providedIn: 'root' })
export class KatataganService {
  private http = inject(HttpClient);
  private base = 'https://<katatagan-host>/api/v1'; // move to environment.ts

  ask(psgc: string, question: string, persona = 'kapitbahay'): Observable<KatataganAnswer> {
    return this.http.post<KatataganAnswer>(`${this.base}/chat`, {
      psgc, question, persona, telemetry: false,
    });
  }
}
```

### 5.4 Angular component (standalone, Angular 17+ control flow)

```ts
// katatagan-answer.component.ts
import { Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { KatataganAnswer, KatataganService, KatataganSource } from './katatagan.service';

@Component({
  selector: 'app-katatagan-answer',
  standalone: true,
  imports: [FormsModule],
  template: `
    <form (ngSubmit)="submit()">
      <input [(ngModel)]="question" name="q" maxlength="500" placeholder="Ask about flood, drainage, land use…" />
      <button type="submit" [disabled]="loading()">Ask</button>
    </form>

    @if (error()) { <p class="kt-error">{{ error() }}</p> }

    @if (result(); as r) {
      <p class="kt-scope">Answers from {{ r.scope }} documents</p>
      @if (r.llm_note) { <p class="kt-note">{{ r.llm_note }}</p> }

      @if (r.bullets.length) {
        <span class="kt-label">{{ r.mode === 'generated' ? 'AI summary · cited' : 'From the documents' }}</span>
        <ul>
          @for (b of r.bullets; track $index) {
            <li>
              {{ b.text }}
              @for (id of b.source_ids; track id) {
                <span class="kt-cite" [title]="label(r, id)">[{{ id }}]</span>
              }
            </li>
          }
        </ul>
        <ol class="kt-sources">
          @for (s of cited(r); track s.id) {
            <li>[{{ s.id }}] {{ s.title }}, p. {{ s.page }} ({{ s.year }})</li>
          }
        </ol>
      } @else {
        <!-- refusal / scope-refusal / out-of-scope / blocked / inventory -->
        <p class="kt-notice">{{ r.answer }}</p>
      }

      <p class="kt-disclaimer">Katatagan prototype. Not official DRRM guidance. Verify against the cited page.</p>
    }
  `,
})
export class KatataganAnswerComponent {
  private api = inject(KatataganService);
  psgc = input.required<string>();          // e.g. the selected barangay's PSGC from NOAH
  question = '';
  loading = signal(false);
  result = signal<KatataganAnswer | null>(null);
  error = signal('');

  submit() {
    if (!this.question.trim()) return;
    this.loading.set(true); this.error.set('');
    this.api.ask(this.psgc(), this.question.trim()).subscribe({
      next: (r) => { this.result.set(r); this.loading.set(false); },
      error: (e) => {
        this.error.set(e.error?.error ?? 'Katatagan is unavailable right now.');
        this.loading.set(false);
      },
    });
  }

  cited(r: KatataganAnswer): KatataganSource[] { return r.sources.filter((s) => s.cited); }
  label(r: KatataganAnswer, id: number): string {
    const s = r.sources.find((x) => x.id === id);
    return s ? `${s.title}, p. ${s.page}` : '';
  }
}
```

**Security note:** render `bullets[].text` and `answer` with normal interpolation (`{{ }}`), which Angular escapes. Don't bind the answer with `[innerHTML]`. If you want Markdown formatting for `answer`, use a sanitising Markdown renderer.

### 5.5 Calling from a server instead

If NOAH proxies requests through its own backend, send the API key and forward the user's IP so rate limits stay per user:

```bash
curl -X POST https://<katatagan-host>/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $KATATAGAN_API_KEY" \
  -H "X-Forwarded-For: <end-user-ip>" \
  -d '{"psgc":"1381300000","question":"What flood hazards are documented?","telemetry":false}'
```

Ask Kevin to enable `KATATAGAN_TRUST_PROXY=true` for your server. Without it, `X-Forwarded-For` is ignored.

---

## 6. Example responses (build without a server)

[`examples/`](examples/) contains real responses captured from the running system on 23 Nov 2026. Each file is `{ request, status, response }`.

| File | What it shows |
|---|---|
| `chat-generated-en.json` | AI summary in English (Quezon City, `kapitbahay` persona) |
| `chat-generated-fil.json` | AI summary in Filipino (Navotas) |
| `chat-extractive.json` | Quoted-sentence answer (`use_llm: false`) |
| `chat-with-telemetry.json` | The full `telemetry` object, for reference only |
| `chat-refusal-scanned.json` | Honest refusal (Caloocan, scanned documents) |
| `chat-scope-refusal.json` | Asked about another city |
| `chat-out-of-scope.json` | Off-topic question |
| `chat-blocked.json` | Prompt-injection attempt |
| `chat-inventory.json` | "What documents are available?" |
| `locations.json`, `resolve-city.json`, `health.json` | Supporting endpoints |
| `error-psgc-not-covered.json`, `error-question-required.json`, `error-invalid-persona.json` | Error shapes |

Mock the service in Angular:

```ts
import generated from './examples/chat-generated-en.json';
// in a spec or a dev-only provider:
of(generated.response as KatataganAnswer)
```

(Enable `resolveJsonModule` in `tsconfig.json` to import JSON.)

---

## 7. Behaviour to expect

| Topic | Behaviour |
|---|---|
| Speed | Refusals and quoted answers take about 10 ms; AI answers about 1–1.5 s (2–3 s in Filipino). Show a loading state. |
| Rate limit | 6 AI answers per minute per user. Beyond that, the API still returns 200 with an extractive answer and `llm_note`. |
| Caching | A repeated AI question for the same city and persona returns instantly with `cached: true`. Quoted and refusal answers are always fast, so they aren't cached. |
| Coverage | 8 NCR cities. Caloocan always refuses until OCR is added. |
| Language | The answer follows the question's language; in Filipino, quoted document text stays in English. |
| Stability | `/api/v1` fields are stable. `telemetry` is not, so don't build UI on it. |

---

## 8. Integration checklist

- [ ] The playground works against the staging URL
- [ ] Your origin is in the CORS allowlist (`localhost:4200` and the NOAH staging domain)
- [ ] The deep link from a barangay opens the right city
- [ ] All seven `mode` values render correctly (use `examples/`)
- [ ] Citations show title and page; `[n]` chips match the source list
- [ ] Refusals are shown, not hidden
- [ ] `llm_note` is shown when present
- [ ] The disclaimer is visible next to answers
- [ ] Errors (4xx, network) show a friendly message
- [ ] No API key in browser code
- [ ] Answer text is rendered with interpolation, not `[innerHTML]`

---

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Browser console: *blocked by CORS policy* | Your origin isn't allowlisted | Send Kevin the exact origin (scheme + host + port, no trailing slash) |
| `401 unauthorized` | API keys are on and the request has no valid `X-API-Key` and no allowlisted origin | Use an allowlisted origin, or send the key from your server |
| `503 index_missing` | The server has no search index loaded | Server-side issue; tell Kevin |
| `404 psgc_not_covered` | The city isn't in the prototype yet | Expected; show "not covered yet" |
| Answers always "From the documents", never AI | LLM off on that server, rate limit hit, or provider error | Check `llm_note`; `GET /health` shows whether the LLM is enabled |
| `400 invalid_json` | Body isn't a JSON object or `Content-Type` is missing | Send `Content-Type: application/json` |

Contact: Kevin (Katatagan prototype).
