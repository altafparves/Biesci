# Biesci FastAPI Backend (`backend/`)

FastAPI + Supabase (PostgreSQL, Auth, Storage) + Multi-Provider Vision/LLM (`OpenRouter :free` / `Google Gemini Free Tier` / `Deterministic Fallback`) backend for **Biesci**.

---

## Quick Start (Local Development)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Copy environment template and configure Supabase + OpenRouter / Gemini keys
cp .env.example .env

# Run dev server on http://localhost:8000
uvicorn app.main:app --reload --port 8000
```

- **Swagger UI:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/api/v1/health`

---

## Multi-Provider LLM Configuration (`LLM_PROVIDER=auto`)

When `meta` or paid credits run out, `app/services/llm.py` automatically chains through OpenAI-compatible endpoints:
1. **OpenRouter (`OPENROUTER_API_KEY`)** — defaults to `:free` vision & text models (`qwen/qwen2.5-vl-72b-instruct:free`, `google/gemma-3-27b-it:free`).
2. **Google Gemini AI Studio Free Tier (`GEMINI_API_KEY`)** — uses `gemini-2.5-flash` via Google's OpenAI-compatible endpoint.
3. **Deterministic Local Fallback** — zero-key fallback so demos and CI tests never fail when offline or out of credits.

---

## Running Tests

```bash
PYTHONPATH=backend pytest backend/tests -v
```
