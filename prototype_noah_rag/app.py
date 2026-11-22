#!/usr/bin/env python3
"""Katatagan RAG — FastAPI server (preferred).

Same UI, same /api/v1 contract and same answers as server.py (the stdlib fallback).
All retrieval, guardrail, LLM and Filipino logic is imported from server.py / llm.py /
i18n.py unchanged; this file only replaces the HTTP layer.

Run:
    .venv\\Scripts\\python app.py            # host/port from config.env (default 127.0.0.1:8790)
Docs:
    http://127.0.0.1:8790/api/v1/docs        # interactive Swagger UI
    http://127.0.0.1:8790/api/v1/openapi.json
"""

from __future__ import annotations

import hmac
import re
import time
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import llm
import server as core  # retrieval + guardrails + answer building (unchanged)

SETTINGS = core.SETTINGS
API_VERSION = core.API_VERSION


# --------------------------------------------------------------------------- errors

class APIError(Exception):
    def __init__(self, status: int, code: str, message: str, **extra) -> None:
        self.status, self.code, self.message, self.extra = status, code, message, extra


def error_response(status: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse({"error": message, "error_code": code, **extra}, status_code=status)


# --------------------------------------------------------------------------- models (for docs + parsing)

LguName = Literal["Caloocan", "Makati", "Mandaluyong", "Manila", "Marikina", "Navotas", "Parañaque", "Quezon City"]


class ChatRequest(BaseModel):
    """Provide `question` and exactly one of `location` or `psgc`."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={"examples": [
            {"psgc": "1380900000", "question": "What drainage or flood-control projects are mentioned?"},
            {"location": "Navotas", "question": "Ano ang mga panganib sa pagbaha?", "use_llm": False},
        ]},
    )
    # Lenient types on purpose: semantic checks below return the documented error codes
    # (question_required, question_too_long, ...) instead of FastAPI's generic 422.
    question: str = Field("", description="English or Filipino, max 500 characters.")
    location: str | None = Field(None, description="LGU name, e.g. Navotas.", examples=["Navotas"])
    psgc: str | None = Field(None, description="10-digit PSGC city or barangay code.", examples=["1380900000"])
    use_llm: bool = Field(True, description="false = local extractive engine only (no tokens).")
    telemetry: bool = Field(True, description="false = omit the telemetry object.")
    persona: str | None = Field(None, description="Personality preset (LLM answers only): formal, kapitbahay, explainer, barangay, calm. Custom text is not accepted from clients.", examples=["kapitbahay"])


class Bullet(BaseModel):
    text: str
    source_ids: list[int]


class Source(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: int
    doc_id: str
    filename: str
    title: str
    classification: str
    year: str
    lgu: str
    page: int
    snippet: str
    cited: bool | None = None


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    mode: Literal["generated", "extractive", "refusal", "scope-refusal", "out-of-scope", "blocked", "inventory"]
    answer: str = Field(description="Ready-to-render Markdown with [n] citation markers.")
    bullets: list[Bullet] = Field(description="Structured answer; empty for refusals and inventory.")
    sources: list[Source]
    scope: str
    lgu: str
    lgu_psgc: str
    language: Literal["en", "fil"]
    llm_note: str | None = None
    cached: bool | None = None
    api_version: str
    telemetry: dict | None = Field(None, description="Diagnostics; shape may change between prototype versions.")


class ErrorBody(BaseModel):
    error: str
    error_code: str
    covered: list[dict] | None = None


ERRORS = {code: {"model": ErrorBody} for code in (400, 401, 404, 413, 500, 503)}


# --------------------------------------------------------------------------- app

app = FastAPI(
    title="Katatagan RAG API (prototype)",
    version=API_VERSION,
    summary="Location-scoped, citation-backed answers from NCR LGU disaster-risk documents.",
    description=(
        "Prototype — not an official NOAH product. Every answer is restricted to one LGU's indexed "
        "documents and every claim cites a document and page. Answers are not validated DRRM guidance. "
        "Integration guide: API.md."
    ),
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url=None,
)

if SETTINGS["cors_origins"]:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(SETTINGS["cors_origins"]),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key"],
        max_age=600,
    )


@app.middleware("http")
async def common_headers_and_limits(request: Request, call_next):
    if request.method == "POST":
        try:
            length = int(request.headers.get("content-length", "0"))
        except ValueError:
            length = 0
        if length < 0 or length > core.MAX_BODY_BYTES:
            return error_response(413, "body_too_large", "Request body too large.")
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-store")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Katatagan-API-Version"] = API_VERSION
    return response


@app.exception_handler(APIError)
async def api_error_handler(_: Request, exc: APIError):
    return error_response(exc.status, exc.code, exc.message, **exc.extra)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    # Malformed JSON or a non-object body: keep the documented contract.
    return error_response(400, "invalid_json", "Invalid JSON body.")


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return error_response(404, "not_found", "Not found.")
    if exc.status_code == 405:
        return error_response(405, "method_not_allowed", "Method not allowed.")
    return error_response(exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(Exception)
async def unhandled_handler(_: Request, exc: Exception):
    print(f"[app] unhandled error: {type(exc).__name__}: {exc}")
    return error_response(500, "internal_error", "Something went wrong answering that. Please try again.")


# --------------------------------------------------------------------------- auth + helpers

def client_id(request: Request) -> str:
    if SETTINGS["trust_proxy"]:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def require_access(request: Request) -> None:
    """Same policy as server.py: open when no keys are set; otherwise a valid X-API-Key,
    this server's own page, or an allowlisted browser origin.
    Origin / Sec-Fetch-Site can be forged by scripts; spend is bounded by LLM rate limits."""
    keys = SETTINGS["api_keys"]
    if not keys:
        return
    supplied = request.headers.get("x-api-key", "")
    if supplied and any(hmac.compare_digest(supplied, k) for k in keys):
        return
    if request.headers.get("sec-fetch-site") == "same-origin":
        return
    origin = request.headers.get("origin")
    if origin and (origin in SETTINGS["cors_origins"] or origin.split("://", 1)[-1] == request.headers.get("host", "")):
        return
    raise APIError(401, "unauthorized", "Missing or invalid X-API-Key.")


def uncovered(level: str) -> APIError:
    if level == "not_covered":
        return APIError(404, "psgc_not_covered", "That PSGC code is not covered by this prototype.", covered=core.covered_list())
    return APIError(400, "psgc_invalid", "psgc must be a 10-digit PSGC code.", covered=core.covered_list())


def require_index() -> None:
    if not core.DB_PATH.exists():
        raise APIError(503, "index_missing", "Index not built. Run python build_index.py first.")


# --------------------------------------------------------------------------- routes

router = APIRouter()


@router.get("/health", summary="Liveness and engine info (always public).")
def health():
    return {"ok": core.DB_PATH.exists(), "api_version": API_VERSION, "llm": llm.CONFIG.public()}


@router.get("/locations", summary="Covered LGUs with PSGC codes and searchable document/page counts.",
            dependencies=[Depends(require_access), Depends(require_index)], responses=ERRORS)
def locations():
    with closing(core.connect()) as conn:
        items = core.location_counts(conn)
    for item in items:
        item["psgc"] = core.LGU_PSGC[item["lgu"]]
    return {
        "locations": items,
        "totals": {key: sum(i[key] for i in items) for key in ("documents", "indexed_documents", "pages", "indexed_pages")},
    }


@router.get("/resolve", summary="Resolve a PSGC city or barangay code to a covered LGU.",
            dependencies=[Depends(require_access)], responses=ERRORS)
def resolve(psgc: str = Query("", description="10-digit PSGC code", examples=["1380900000"])):
    lgu, level = core.resolve_psgc(psgc)
    if not lgu:
        raise uncovered(level)
    return {"psgc": re.sub(r"\D", "", psgc), "level": level, "lgu": lgu,
            "lgu_full": core.LGU_FULL[lgu], "lgu_psgc": core.LGU_PSGC[lgu]}


@router.get("/stats", summary="Cumulative LLM usage since server start.", dependencies=[Depends(require_access)])
def stats():
    return {"llm": llm.CONFIG.public(), "usage": llm.STATS.snapshot()}


# Sync (def) on purpose: answering does blocking SQLite + HTTP calls, so FastAPI runs it in its threadpool.
@router.post("/chat", summary="Ask a question scoped to one LGU (English or Filipino).",
             response_model=ChatResponse, response_model_exclude_none=True,
             dependencies=[Depends(require_access), Depends(require_index)], responses=ERRORS)
def chat(body: ChatRequest, request: Request):
    lgu = (body.location or "").strip()
    psgc = (body.psgc or "").strip()
    if psgc and not lgu:
        lgu, level = core.resolve_psgc(psgc)
        if not lgu:
            raise uncovered(level)
    if lgu not in core.LGU_ORDER:
        raise APIError(400, "invalid_location", "Select a valid LGU (location or psgc).", covered=core.covered_list())
    question = body.question.strip()
    if not question:
        raise APIError(400, "question_required", "Question is required.")
    if len(question) > 500:
        raise APIError(400, "question_too_long", "Question is too long for this demo (max 500 characters).")

    persona = (body.persona or "").strip().lower() or None
    if persona and persona not in llm.PERSONA_PRESETS:
        raise APIError(400, "invalid_persona", "Unknown persona preset.", personas=sorted(llm.PERSONA_PRESETS))
    client = client_id(request)
    tele: dict = {}
    started = time.perf_counter()
    with closing(core.connect()) as conn:
        result = core.build_answer(conn, lgu, question, client=client, use_llm=body.use_llm, tele=tele, persona=persona)
    result.setdefault("bullets", [])
    result["lgu"] = lgu
    result["lgu_psgc"] = core.LGU_PSGC[lgu]
    result["api_version"] = API_VERSION
    telemetry = core.finalize_telemetry(tele, result, client, body.use_llm, (time.perf_counter() - started) * 1000)
    if body.telemetry:
        result["telemetry"] = telemetry
    return result


# Public, versioned API (in the OpenAPI spec) and the unversioned alias used by the bundled page.
app.include_router(router, prefix="/api/v1", tags=["Katatagan API v1"])
app.include_router(router, prefix="/api", include_in_schema=False)


@app.get("/", include_in_schema=False)
def index():
    if not core.INDEX_HTML.exists():
        return Response("index.html missing", status_code=500, media_type="text/plain")
    return FileResponse(core.INDEX_HTML, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-store"})


MASCOTS = ("pati-cartoon.svg", "pati-icon.svg", "bapel-cartoon.svg", "bapel-icon.svg")


@app.get("/static/mascots/{name}", include_in_schema=False)
def mascot(name: str):
    if name not in MASCOTS:  # allowlist: no path traversal, nothing else under static/ exposed
        raise StarletteHTTPException(status_code=404)
    return FileResponse(core.BASE_DIR / "static" / "mascots" / name, media_type="image/svg+xml",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/static/fonts/InterVariable.woff2", include_in_schema=False)
def font():
    path, content_type = core.STATIC_FILES["/static/fonts/InterVariable.woff2"]
    return FileResponse(path, media_type=content_type, headers={"Cache-Control": "public, max-age=86400"})


# --------------------------------------------------------------------------- entry point

def main() -> None:
    import uvicorn

    if not core.DB_PATH.exists():
        raise SystemExit("Index not found. Run: python build_index.py")
    host, port = SETTINGS["host"], SETTINGS["port"]
    shown = "127.0.0.1" if host in ("0.0.0.0", "") else host
    print(f"Katatagan RAG (FastAPI): http://{shown}:{port}")
    print(f"API docs: http://{shown}:{port}/api/v1/docs   spec: /api/v1/openapi.json")
    if SETTINGS["cors_origins"]:
        print(f"CORS allowed origins: {', '.join(sorted(SETTINGS['cors_origins']))}")
    print(f"API keys: {'on (non-browser clients must send X-API-Key)' if SETTINGS['api_keys'] else 'off (open API)'}")
    if host not in ("127.0.0.1", "localhost") and not SETTINGS["api_keys"]:
        print("WARNING: listening beyond localhost with no API keys. Set KATATAGAN_API_KEYS before exposing this.")
    info = llm.CONFIG.public()
    print(f"LLM answer layer: {'ON (' + info['provider'] + ' · ' + info['model'] + ')' if info['enabled'] else 'OFF (extractive only)'}")
    uvicorn.run(app, host=host, port=port, log_level="info", server_header=False)


if __name__ == "__main__":
    main()
