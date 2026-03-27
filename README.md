# ET AI Market Video Engine

> Autonomous multi-agent pipeline: financial news → structured video brief → animated 9:16 player  
> Stack: **FastAPI + Python** (backend) · **React + Vite + Tailwind** (frontend) · **Mistral AI**

---

## Project Structure

```
et-video-engine/
├── backend/
│   ├── main.py                    # FastAPI app entry point
│   ├── schemas.py                 # Pydantic models for the full pipeline
│   ├── requirements.txt
│   ├── .env.example
│   ├── agents/
│   │   ├── narrative_agent.py     # URL scraping + Mistral LLM call + JSON parsing
│   │   └── director_agent.py     # Pipeline orchestrator → SSE event stream
│   └── routers/
│       └── video.py              # FastAPI router (POST /api/video/generate)
│
└── frontend/
    ├── index.html
    ├── vite.config.js
    ├── tailwind.config.js
    ├── package.json
    └── src/
        ├── main.jsx
        ├── App.jsx                # Root component + all state
        ├── index.css
        ├── api/
        │   └── videoApi.js       # SSE fetch client
        ├── hooks/
        │   └── usePlayback.js    # Scene playback timer logic
        └── components/
            ├── InputPanel.jsx    # Config + news input
            ├── VideoPlayer.jsx   # Phone frame + controls + timelines
            ├── SceneCanvas.jsx   # Renders correct visual for current scene
            ├── SceneList.jsx     # Scene navigator
            ├── PipelineStatus.jsx# Live SSE stage tracker
            └── visuals/
                ├── PriceTicker.jsx
                ├── BarChart.jsx
                ├── Gauge.jsx
                ├── TextReveal.jsx
                ├── IntroScene.jsx
                └── OutroCard.jsx
```

---

## Quick Start

### 1 — Backend

```bash
cd backend

# Copy and fill in your key
cp .env.example .env
# Edit .env: MISTRAL_API_KEY=sk-...

python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

uvicorn main:app --reload --port 8000
```

API docs available at **http://localhost:8000/docs**

---

### 2 — Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

---

## How It Works

### Pipeline (Server-Sent Events)

```
POST /api/video/generate
  Header: x-mistral-api-key: sk-...
  Body:   { url?, text?, format, language, model }

  SSE stream:
    → { type: "stage", stage: "scrape", status: "running", ... }
    → { type: "stage", stage: "scrape", status: "done",    ... }
    → { type: "stage", stage: "script", status: "running", ... }
    → { type: "stage", stage: "script", status: "done",    ... }
    → { type: "stage", stage: "parse",  status: "done",    ... }
    → { type: "stage", stage: "render", status: "done",    ... }
    → { type: "stage", stage: "compose",status: "done",    ... }
    → { type: "done",  video_brief: { ... } }
```

### Agents

| Agent | File | Responsibility |
|---|---|---|
| Narrative Agent | `agents/narrative_agent.py` | Scrape URL · Build prompt · Call Mistral · Parse JSON |
| Director Agent | `agents/director_agent.py` | Orchestrate stages · Yield SSE events |

### Visual Types (V1)

| Visual | Scene Type | Data Required |
|---|---|---|
| `price_ticker` | Stock | `ticker_data` |
| `bar_chart` | Sector / Comparison | `chart_data[]` |
| `gauge` | IPO / Single metric | `gauge_data` |
| `text_reveal` | Macro / Guidance | None extra |
| `outro_card` | Closing | `disclaimer` |

---

## Environment Variables

```env
# backend/.env
MISTRAL_API_KEY=sk-...
UNSPLASH_ACCESS_KEY=your_unsplash_access_key
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# Phase 2 (optional)
ELEVENLABS_API_KEY=
HEYGEN_API_KEY=
SARVAM_API_KEY=
```

---

## Roadmap (from PRD)

| Phase | Features |
|---|---|
| **V1 (current)** | News-to-brief pipeline, all 5 visual types, Hinglish/Hindi/English, Web Speech voiceover |
| **Phase 2** | Sarvam AI / ElevenLabs TTS, Remotion MP4 export, FFmpeg compositing, download button |
| **Phase 3** | NSE/BSE live data at 3:35 PM IST, user watchlist, push notifications |
| **Phase 4** | YouTube Shorts auto-upload, WhatsApp Business API, HeyGen avatar |
| **Phase 5** | Manim-powered chart pattern explainers |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite + Tailwind CSS |
| Backend | Python 3.11 + FastAPI + asyncio |
| AI | Mistral AI (`mistral-small-latest` / `mistral-large-latest`) |
| Streaming | Server-Sent Events (SSE) via `sse-starlette` |
| Scraping | `httpx` + `BeautifulSoup4` + `lxml` |
| Voice | Web Speech API (`SpeechSynthesisUtterance`, en-IN) |
| Animation | CSS transitions + JS intervals |
