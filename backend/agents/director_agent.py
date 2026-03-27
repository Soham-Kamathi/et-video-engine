"""
Director Agent
==============
Orchestrates the full pipeline and yields Server-Sent Events so the
frontend can show live stage-by-stage progress.

Pipeline stages (matching PRD Section 5.2):
  SCRAPE   → Data Ingestion (URL scraping)
  SCRIPT   → Narrative Agent LLM call
  PARSE    → JSON extraction & Pydantic validation
  RENDER   → (Stub) Remotion / Manim / HeyGen placeholders
  COMPOSE  → (Stub) FFmpeg compositing placeholder
  DONE     → Final video brief returned to client
"""

import asyncio
import json
import os
from typing import AsyncGenerator, Optional

from schemas import (
    GenerateRequest,
    VideoBrief,
)
from agents.narrative_agent import scrape_url, build_prompt, parse_video_brief
from agents.audio_agent import process_video_audio
from agents.remotion_agent import render_video
import uuid
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage


def _event(data: dict) -> dict:
    """Return a structured SSE event payload for EventSourceResponse."""
    return {"data": json.dumps(data)}


def _stage(stage: str, label: str, status: str, detail: Optional[str] = None) -> dict:
    return _event({
        "type":   "stage",
        "stage":  stage,
        "label":  label,
        "status": status,
        "detail": detail,
    })


async def run_pipeline(
    req: GenerateRequest,
    api_key: str,
) -> AsyncGenerator[dict, None]:
    """
    Async generator that yields SSE strings.
    Final event is type='done' carrying the full VideoBrief.
    On error yields type='error'.
    """

    # ── Stage: SCRAPE ────────────────────────────────────────────────────────
    yield _stage("scrape", "Fetching news content", "running")
    await asyncio.sleep(0.1)

    try:
        if req.url:
            news_text = await scrape_url(req.url)
            yield _stage("scrape", "Fetching news content", "done", f"Scraped {len(news_text)} chars")
        elif req.text:
            news_text = req.text[:3000]
            yield _stage("scrape", "Fetching news content", "done", f"Using pasted text ({len(news_text)} chars)")
        else:
            yield _stage("scrape", "Fetching news content", "error", "No URL or text provided")
            yield _event({"type": "error", "message": "Provide a URL or news text."})
            return
    except Exception as exc:
        yield _stage("scrape", "Fetching news content", "error", str(exc))
        yield _event({"type": "error", "message": f"Scrape failed: {exc}"})
        return

    # ── Stage: SCRIPT ────────────────────────────────────────────────────────
    yield _stage("script", "Generating script with Mistral AI", "running")
    await asyncio.sleep(0.1)

    try:
        prompt = build_prompt(news_text, req.format, req.language)
        client = MistralClient(api_key=api_key)
        mistral_timeout = float(os.getenv("MISTRAL_TIMEOUT_SECONDS", "60"))
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.chat,
                model=req.model.value,
                messages=[ChatMessage(role="user", content=prompt)],
                max_tokens=2500,
                temperature=0.4,
            ),
            timeout=mistral_timeout,
        )
        raw_response = response.choices[0].message.content
        yield _stage("script", "Generating script with Mistral AI", "done",
                     f"Model: {req.model.value} — {len(raw_response)} chars returned")
    except TimeoutError:
        yield _stage("script", "Generating script with Mistral AI", "error", "Model request timed out")
        yield _event({"type": "error", "message": "Mistral request timed out. Please retry."})
        return
    except Exception as exc:
        yield _stage("script", "Generating script with Mistral AI", "error", str(exc))
        yield _event({"type": "error", "message": f"Mistral API error: {exc}"})
        return

    # ── Stage: PARSE ─────────────────────────────────────────────────────────
    yield _stage("parse", "Parsing & validating scene brief", "running")
    await asyncio.sleep(0.1)

    try:
        brief: VideoBrief = parse_video_brief(raw_response)
        yield _stage("parse", "Parsing & validating scene brief", "done",
                     f"{len(brief.scenes)} scenes · {brief.total_seconds}s · tone: {brief.tone}")
    except Exception as exc:
        yield _stage("parse", "Parsing & validating scene brief", "error", str(exc))
        yield _event({"type": "error", "message": f"JSON parse error: {exc}"})
        return

    # ── Stage: AUDIO GENERATION ──────────────────────────────────────────────
    yield _stage("audio", "Synthesizing AI voiceover", "running")
    await asyncio.sleep(0.1)

    try:
        job_id = str(uuid.uuid4())
        # Use config.voice if it came through, else default to req.language (not fully mapped here but audio_agent handles fallback)
        voice_pref = getattr(req, "voice", "en-IN") 
        audio_urls = await process_video_audio(brief.scenes, voice_pref, job_id)
        
        # Attach URLs and exact durations to scenes
        for i, scene in enumerate(brief.scenes):
            audio_url, exact_duration = audio_urls[i]
            scene.audio_url = audio_url
            
            # If we got audio, override the guessed duration with the exact TTS duration
            # (plus 0.5s padding so the scene doesn't cut off immediately after speaking)
            if exact_duration > 0:
                scene.duration_seconds = int(exact_duration + 1.0)
            
        # Re-calc total duration
        brief.total_seconds = sum(s.duration_seconds for s in brief.scenes)
            
        yield _stage("audio", "Synthesizing AI voiceover", "done", f"Generated {len(audio_urls)} audio tracks")
    except Exception as exc:
        yield _stage("audio", "Synthesizing AI voiceover", "error", str(exc))
        yield _event({"type": "error", "message": f"Audio generation failed: {exc}"})
        return

    # ── DONE ─────────────────────────────────────────────────────────────────
    yield _event({
        "type":        "done",
        "video_brief": brief.model_dump(),
    })
