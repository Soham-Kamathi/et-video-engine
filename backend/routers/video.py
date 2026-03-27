"""
Video Router
============
Exposes:
  POST /api/video/generate  — SSE stream of pipeline events + final brief
  GET  /api/video/formats   — returns format spec metadata for the UI
  GET  /api/health          — liveness probe
"""

import os
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from schemas import GenerateRequest, VideoFormat
from agents.director_agent import run_pipeline

router = APIRouter()

FORMAT_META = {
    "daily_wrap": {"label": "Daily Market Wrap", "duration": 90, "scenes": "5-6"},
    "breakout":   {"label": "Breakout Alert",    "duration": 20, "scenes": "2-3"},
    "sector":     {"label": "Sector Rotation",   "duration": 45, "scenes": "3-4"},
    "ipo":        {"label": "IPO Tracker",        "duration": 30, "scenes": "3"},
    "earnings":   {"label": "Earnings Result",   "duration": 60, "scenes": "4-5"},
}


@router.get("/health")
async def health():
    return {"status": "ok", "service": "ET AI Market Video Engine"}


@router.get("/api/video/formats")
async def get_formats():
    return FORMAT_META


@router.get("/api/images/unsplash")
async def get_unsplash_image(query: str, width: int = 400, height: int = 720):
    """
    Returns a single Unsplash image URL for the given query.
    Uses server-side API key so credentials are never exposed in the frontend.
    """
    access_key = os.getenv("UNSPLASH_ACCESS_KEY", "").strip().strip('"').strip("'")
    if not access_key:
        raise HTTPException(
            status_code=503,
            detail="Missing UNSPLASH_ACCESS_KEY in backend .env",
        )

    q = (query or "").strip()
    if not q:
        raise HTTPException(status_code=422, detail="Query is required")

    safe_w = min(max(width, 240), 1920)
    safe_h = min(max(height, 240), 1920)

    headers = {
        "Authorization": f"Client-ID {access_key}",
        "Accept-Version": "v1",
    }
    params = {
        "query": q,
        "orientation": "portrait" if safe_h >= safe_w else "landscape",
        "content_filter": "high",
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                "https://api.unsplash.com/photos/random",
                headers=headers,
                params=params,
            )

        if resp.status_code in (401, 403):
            raise HTTPException(status_code=502, detail="Unsplash API authorization failed")

        resp.raise_for_status()
        payload = resp.json()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Unsplash API request failed: {exc}") from exc

    urls = payload.get("urls", {})
    raw_url = urls.get("raw") or urls.get("regular") or urls.get("full")
    if not raw_url:
        raise HTTPException(status_code=502, detail="Unsplash response did not include an image URL")

    separator = "&" if "?" in raw_url else "?"
    optimized_url = (
        f"{raw_url}{separator}w={safe_w}&h={safe_h}&fit=crop&crop=entropy&auto=format&q=80"
    )

    return {
        "image_url": optimized_url,
        "query_used": q,
        "photographer": (payload.get("user") or {}).get("name"),
    }


@router.post("/api/video/generate")
async def generate_video(
    req: GenerateRequest,
    x_mistral_api_key: str | None = Header(default=None, description="Mistral API key"),
):
    """
    Server-Sent Events endpoint.
    Each event is a JSON object with a `type` field:
      - type=stage   → pipeline progress update
      - type=done    → contains video_brief
      - type=error   → error message
    """
    # Accept key from request header first; fallback to .env for local runs.
    api_key = (x_mistral_api_key or os.getenv("MISTRAL_API_KEY", "")).strip().strip('"').strip("'")
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing Mistral API key. Provide header 'x-mistral-api-key' or set MISTRAL_API_KEY in backend .env",
        )

    if not req.url and not req.text:
        raise HTTPException(status_code=422, detail="Provide either 'url' or 'text' in the request body")

    async def event_stream() -> AsyncGenerator[dict, None]:
        async for chunk in run_pipeline(req, api_key):
            yield chunk

    return EventSourceResponse(event_stream())
