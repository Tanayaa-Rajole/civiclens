# CivicLens AI 🏛️

**People's Priorities, powered by AI.**

CivicLens AI turns citizen suggestions into structured, explainable development priorities.

## Features

- Citizen submissions with category, language and location
- AI-assisted classification, keyword extraction and summaries
- Priority scoring using urgency, impact and demand frequency
- Issue intelligence and recurring-needs clustering
- Geographic demand hotspot map
- Budget allocation signals
- Demo dataset for presentations
- Optional Gemini integration through `GEMINI_API_KEY`
- SQLite persistence for a zero-config local demo
- Docker setup

## Run locally

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal. The frontend expects `http://localhost:8000`.

## Optional Gemini AI

Copy `.env.example` to `.env` and add your Gemini API key. Without a key, the local deterministic analysis engine keeps the prototype functional.

## API

`GET /api/health` · `GET /api/stats` · `GET /api/submissions` · `POST /api/submissions` · `GET /api/priorities` · `GET /api/issues` · `GET /api/heatmap` · `GET /api/budget` · `POST /api/seed` · `DELETE /api/reset`

FastAPI docs: `http://localhost:8000/docs`

## Hackathon demo

1. Start backend and frontend.
2. Click **Load Demo Data**.
3. Show top priorities, recurring issues and demand hotspots.
4. Submit a new citizen request.
5. Show the refreshed ranking and budget signal.

This is decision-support software, not an automated public-policy decision maker.
