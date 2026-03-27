"""
Narrative Agent
===============
Responsible for:
  1. Scraping a URL (if provided) with httpx + BeautifulSoup
  2. Calling the Mistral API with a structured prompt
  3. Parsing and validating the returned JSON into a VideoBrief

This agent is intentionally stateless — it takes inputs, returns outputs.
"""

import json
import os
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from json_repair import repair_json
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage

from schemas import (
    VideoBrief,
    VideoFormat,
    Language,
    MistralModel,
)

# ─── Format specs ─────────────────────────────────────────────────────────────

FORMAT_SPECS: dict = {
    "daily_wrap": {
        "label":    "Daily Market Wrap",
        "duration": 90,
        "scenes":   "5-6",
        "desc":     "intro, 2 stock picks, sector overview, macro commentary, outro",
    },
    "breakout": {
        "label":    "Breakout Alert",
        "duration": 20,
        "scenes":   "2-3",
        "desc":     "price ticker, chart pattern, call-to-action outro",
    },
    "sector": {
        "label":    "Sector Rotation",
        "duration": 45,
        "scenes":   "3-4",
        "desc":     "intro, sector bar chart, FII/DII flow gauge, outlook outro",
    },
    "ipo": {
        "label":    "IPO Tracker",
        "duration": 30,
        "scenes":   "3",
        "desc":     "intro, subscription gauge, GMP/allotment update, outro",
    },
    "earnings": {
        "label":    "Earnings Result",
        "duration": 60,
        "scenes":   "4-5",
        "desc":     "intro, P&L highlights, segment breakdown, guidance, outro",
    },
}


def _extract_disclaimer_from_text(text: str) -> Optional[str]:
    """Best-effort extraction of disclaimer from malformed text fragments."""
    if not isinstance(text, str) or not text.strip():
        return None

    patterns = [
        r'disclaimer\s*"?\s*:\s*"([^"]+)"',
        r"disclaimer\s*'?\s*:\s*'([^']+)'",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return None


def _normalize_video_payload(payload: dict) -> dict:
    """Best-effort normalization for common LLM schema drift before validation."""
    scenes = payload.get("scenes")
    extracted_disclaimer: Optional[str] = None
    if not isinstance(scenes, list):
        scenes = []

    allowed_scene_types = {"intro", "stock", "sector", "ipo", "chart", "outro"}
    visual_to_scene = {
        "price_ticker": "stock",
        "bar_chart": "chart",
        "gauge": "ipo",
        "text_reveal": "sector",
        "outro_card": "outro",
    }

    normalized_scenes = []
    for scene in scenes:
        if isinstance(scene, str):
            if not extracted_disclaimer:
                extracted_disclaimer = _extract_disclaimer_from_text(scene)

            # Sometimes a full scene is emitted as JSON-like string. Try to repair and parse it.
            try:
                parsed_scene = json.loads(repair_json(scene))
            except Exception:
                continue

            if isinstance(parsed_scene, dict):
                scene = parsed_scene
            else:
                continue

        if not isinstance(scene, dict):
            continue

        scene_type = scene.get("type")
        if scene_type not in allowed_scene_types:
            inferred = visual_to_scene.get(scene.get("visual_type"), "chart")
            scene["type"] = inferred

        chart_data = scene.get("chart_data")
        if isinstance(chart_data, list):
            for bar in chart_data:
                if not isinstance(bar, dict) or "value" not in bar:
                    continue
                try:
                    val = float(bar["value"])
                except (TypeError, ValueError):
                    continue
                bar["value"] = max(0, min(100, val))

        normalized_scenes.append(scene)

    payload["scenes"] = normalized_scenes

    if not payload.get("disclaimer"):
        fallback = extracted_disclaimer or _extract_disclaimer_from_text(json.dumps(payload, ensure_ascii=False))
        payload["disclaimer"] = fallback or (
            "Investments are subject to market risks. Please consult a certified advisor before investing."
        )

    return payload


# ─── Scraper ──────────────────────────────────────────────────────────────────

async def scrape_url(url: str) -> str:
    """Fetch and extract readable text from a financial news URL."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0 Safari/537.36"
        )
    }
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")

    # Remove noise
    for tag in soup(["script", "style", "nav", "footer", "aside", "header", "form"]):
        tag.decompose()

    # Prefer article body; fall back to whole body
    article = soup.find("article") or soup.find("main") or soup.body
    text = article.get_text(separator="\n", strip=True) if article else soup.get_text()

    # Trim to ~3 000 chars so it fits the prompt
    return text[:3000]


# ─── Prompt builder ───────────────────────────────────────────────────────────

def build_prompt(news_text: str, fmt: VideoFormat, language: Language) -> str:
    spec = FORMAT_SPECS[fmt.value]
    return f"""You are a financial video script engine for ET Markets India.
Generate a STRICTLY VALID JSON video brief from the news below. Output ONLY raw JSON — no markdown, no backticks, no preamble.

FORMAT: {spec['label']} | TARGET DURATION: {spec['duration']}s | SCENES: {spec['scenes']}
SCENE STRUCTURE: {spec['desc']}
LANGUAGE: {language.value} — ALL narration fields MUST be in {language.value}

VISUAL TYPES:
- price_ticker      → individual stock (requires ticker_data)
- bar_chart         → comparisons, max 5 bars (requires chart_data[])
- line_chart        → data trends, max 10 points (requires line_data[])
- sparkline         → multiple stock trends, max 4 (requires sparkline_data[])
- comparison_table  → row-by-row metric comparison (requires comparison_data)
- gauge             → single metric like IPO subscription (requires gauge_data)
- number_card       → large single metric (requires number_data)
- text_reveal       → macro commentary, guidance, analyst view
- outro_card        → final closing scene with CTA

TOP-LEVEL SCHEMA:
{{
  "title": "<punchy video title max 6 words>",
  "total_seconds": {spec['duration']},
  "tone": "bullish|bearish|neutral|urgent|exciting",
  "scenes": [ <scene objects> ],
  "disclaimer": "<SEBI-compliant one-line disclaimer>"
}}

SCENE OBJECT SCHEMA:
{{
  "id": 1,
  "type": "intro|stock|sector|ipo|chart|outro",
  "duration_seconds": <integer — all scenes MUST sum to total_seconds>,
  "headline": "<max 8 words>",
  "subline": "<1-2 sentences>",
  "narration": "<exact spoken words in {language.value}>",
  "visual_type": "price_ticker|bar_chart|line_chart|sparkline|comparison_table|gauge|number_card|text_reveal|outro_card",
    "image_query": "<3-6 word Unsplash query using concrete scene keywords (company/sector/event), e.g. 'NSE trading floor', 'Indian bank stocks', 'IPO listing bell'>",
  "transition_type": "fade|slideLeft|slideUp|zoomIn|zoomOut|wipe|crossFade|pushLeft|reveal",
  "ticker_data":  {{ "symbol": "RELIANCE", "price": "2980.50", "change": "+3.2%", "direction": "up" }},
  "chart_data":   [ {{ "label": "Reliance", "value": 85, "color": "green", "display": "₹2980" }} ],
  "line_data":    [ {{ "label": "Q1", "value": 42 }} ],
  "sparkline_data": [ {{ "label": "RELIANCE", "value": 3.2, "trend": "up", "points": [40, 42, 45, 50, 48] }} ],
  "comparison_data": {{ "col_a": "Q4", "col_b": "Q3", "rows": [{{ "label": "Revenue", "a": "12000", "b": "10000", "highlight": "a" }}] }},
  "gauge_data":   {{ "label": "IPO Subscription", "value": 72, "color": "green", "low": "0x", "high": "142x" }},
  "number_data":  {{ "value": 21243, "label": "Net Profit", "prefix": "₹", "suffix": "Cr" }},
  "logo": "ET MARKETS"
}}

RULES:
- Include ticker_data ONLY for price_ticker scenes
- Include chart_data ONLY for bar_chart scenes (max 5 items)
- Include line_data ONLY for line_chart scenes (max 10 points)
- Include sparkline_data ONLY for sparkline scenes (max 4 items)
- Include comparison_data ONLY for comparison_table scenes
- Include gauge_data ONLY for gauge scenes
- Include number_data ONLY for number_card scenes
- ALWAYS include image_query for atmospheric background imagery
- image_query must be scene-specific; avoid generic words like "business", "analysis", or "finance" unless paired with concrete nouns
- Use dramatic transitions (zoomIn/zoomOut/reveal) for intro/outro/ipo, slideLeft/pushLeft for data
- Omit unused data fields entirely (do NOT include lower_third)
- scene duration_seconds must be integers and sum to exactly {spec['duration']}
- Last scene MUST use outro_card visual_type
- Do NOT wrap in ```json or any markdown

NEWS TEXT:
{news_text}"""


# ─── JSON parser ──────────────────────────────────────────────────────────────

def parse_video_brief(raw: str) -> VideoBrief:
    """Extract and validate the JSON payload from Mistral's raw response."""
    # Strip any stray markdown fences
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()
    start = cleaned.find("{")
    end   = cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model response")

    candidate = cleaned[start : end + 1]

    try:
        payload = json.loads(candidate)
    except json.JSONDecodeError:
        # LLMs can emit almost-JSON (missing commas, trailing commas, bad escapes).
        # Repair it instead of failing the whole generation request.
        repaired = repair_json(candidate)
        payload = json.loads(repaired)

    payload = _normalize_video_payload(payload)

    return VideoBrief(**payload)


# ─── Main agent entry point ───────────────────────────────────────────────────

async def run_narrative_agent(
    api_key: str,
    fmt: VideoFormat,
    language: Language,
    model: MistralModel,
    url: Optional[str] = None,
    text: Optional[str] = None,
) -> tuple[str, VideoBrief]:
    """
    Returns (news_text_used, video_brief).
    Raises on any failure so the caller can surface it to the SSE stream.
    """
    # Stage 1 — get news text
    if url:
        news_text = await scrape_url(url)
    elif text:
        news_text = text[:3000]
    else:
        raise ValueError("Either url or text must be provided")

    # Stage 2 — build prompt and call Mistral
    prompt = build_prompt(news_text, fmt, language)

    client = MistralClient(api_key=api_key)
    response = client.chat(
        model=model.value,
        messages=[ChatMessage(role="user", content=prompt)],
        max_tokens=2500,
        temperature=0.4,
    )

    raw = response.choices[0].message.content

    # Stage 3 — parse & validate
    brief = parse_video_brief(raw)
    return news_text, brief
