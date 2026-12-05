from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.pipeline import generate_brochure_events
from app.schemas import BrochureRequest
from app.scraper import ScrapeError, UnsafeURLError

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

app = FastAPI(
    title="Sales Brochure Generator",
    description="Turn a company website into a short brochure with a multi-step LLM pipeline.",
    version="1.0.0",
)


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "has_api_key": bool(settings.openai_api_key),
        "link_model": settings.openai_link_model,
        "brochure_model": settings.openai_brochure_model,
    }


@app.post("/api/brochure")
def create_brochure(payload: BrochureRequest) -> StreamingResponse:
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured on the server.",
        )

    def event_stream():
        try:
            for item in generate_brochure_events(
                payload.company_name.strip(),
                str(payload.url),
                payload.tone,
            ):
                yield sse(item["event"], item["data"])
        except UnsafeURLError as exc:
            yield sse("error", {"message": str(exc)})
        except ScrapeError as exc:
            yield sse("error", {"message": str(exc)})
        except Exception as exc:  # noqa: BLE001 — surface a clean client error
            yield sse("error", {"message": f"Generation failed: {exc}"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


if STATIC.exists():
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
