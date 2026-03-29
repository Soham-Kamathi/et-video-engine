"""
ET AI Market Video Engine — FastAPI Backend
===========================================
Run with:
    uvicorn main:app --reload --port 8000
"""

import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.video import router as video_router
from routers.marketgpt import router as marketgpt_router

load_dotenv()

app = FastAPI(
    title="ET AI Market Video Engine",
    description="Autonomous multi-agent pipeline for financial news → short-form video briefs",
    version="1.0.0",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
origins_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
origins = [o.strip() for o in origins_raw.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(video_router)
app.include_router(marketgpt_router)


@app.get("/")
async def root():
    return {
        "service":  "ET AI Market Video Engine",
        "version":  "1.0.0",
        "docs":     "/docs",
        "generate": "POST /api/video/generate",
    }
