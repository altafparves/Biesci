# Biesci Backend Service (`backend/`)

FastAPI backend for **Biesci** under the **Root-Frontend + `/backend` Subfolder Monorepo** architecture:

- **Frontend (`/` Root Directory):** Next.js (App Router, TypeScript) + Tailwind CSS.
- **Backend (`/backend` Directory):** Isolated FastAPI + SQLModel Python service (`app/main.py`, `requirements.txt`, `Dockerfile`).

---

## Interactive API Documentation (Swagger / ReDoc)

Once the server is running, interactive API documentation is available at:

| Endpoint | Purpose |
| :--- | :--- |
| `GET /` | Service discovery JSON with links to docs & health endpoints |
| `GET /docs` | **Swagger UI** (interactive request/response explorer with Bearer Auth) |
| `GET /redoc` | **ReDoc** (clean reference documentation) |
| `GET /openapi.json` | Raw **OpenAPI 3.x** JSON specification |

---

## Health Status & Probes

| Endpoint | Purpose | Status Codes |
| :--- | :--- | :--- |
| `GET /api/v1/health` | Full health status: DB latency (`SELECT 1`), storage backend, active LLM provider, OpenRouter models, version, and uptime | `200 OK` (`ok`), `503 Service Unavailable` (`degraded`) |
| `GET /api/v1/health/live` | Fast liveness probe with no external dependency calls | `200 OK` |
| `GET /api/v1/health/ready` | Readiness probe verifying database connectivity | `200 OK` (`ok`), `503 Service Unavailable` (`degraded`) |

Example `GET /api/v1/health` response:

```json
{
  "status": "ok",
  "service": "biesci-fastapi",
  "version": "1.0.0",
  "environment": "development",
  "timestamp": "2026-12-11T07:30:00+00:00",
  "uptimeSeconds": 12.45,
  "activeLlmProvider": "heuristic",
  "openrouterVisionModel": "google/gemini-2.5-flash-lite",
  "openrouterReasoningModel": "deepseek/deepseek-v4.1-flash",
  "openrouterEmbeddingModel": "qwen/qwen3-embedding-8b",
  "checks": {
    "database": { "status": "ok", "latencyMs": 0.42, "details": { "dialect": "sqlite" } },
    "storage": { "status": "ok", "details": { "backend": "local" } },
    "llm": { "status": "unconfigured", "details": { "provider": "heuristic", "mode": "heuristic-fallback" } }
  }
}
```

---

## Local Development Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional: configure DATABASE_URL, OPENROUTER_API_KEY, etc.
uvicorn app.main:app --reload --port 8000
```

Run tests:

```bash
cd backend
.venv/bin/pytest -v
```

Build & run with Docker:

```bash
cd backend
docker build -t biesci-backend .
docker run --rm -p 8000:8000 --env-file .env biesci-backend
```

---

## Directory Structure

```text
backend/
├── app/
│   ├── main.py                # FastAPI app factory, OpenAPI metadata, CORS, lifespan
│   ├── config.py              # Pydantic Settings (.env / environment variables)
│   ├── api/
│   │   ├── deps.py            # Shared route dependencies (workspace & export access)
│   │   └── v1/                # Versioned REST & WebSocket routers (/api/v1/*)
│   ├── schemas/               # Pydantic v2 camelCase request/response DTOs
│   ├── services/              # Business logic (auth, ingestion, insights, practice, plans)
│   ├── infrastructure/
│   │   ├── db/                # SQLModel tables, session, seeding
│   │   ├── ai/                # OpenRouter / Gemini / Groq / heuristic adapters
│   │   └── storage/           # Supabase Storage with local .storage fallback
│   └── worker/                # In-process job queue & WebSocket/SSE Processing Hub
├── tests/                     # Pytest integration & unit test suite
├── requirements.txt
└── Dockerfile
```

---

## Authentication & Error Conventions

- **Bearer JWT:** Obtain tokens via `POST /api/v1/auth/register` or `POST /api/v1/auth/login`, then send `Authorization: Bearer <accessToken>`.
- **Demo Fallback:** Workspace routes fall back to the seeded demo user (`user-deva-demo`) when no Bearer token is provided.
- **Plan Enforcement (`402`):** Blocked actions return HTTP `402` with:
  ```json
  {"detail": {"code": "upgrade_required", "feature": "...", "requiredPlan": "cram", "message": "..."}}
  ```

---

## API Endpoint Groups (`/api/v1`)

| Tag | Base Prefix | Description |
| :--- | :--- | :--- |
| `health` | `/api/v1/health` | Service health, liveness, and readiness probes |
| `auth` | `/api/v1/auth` | Register, login, refresh, logout, `/me` |
| `users` | `/api/v1/users` | User profile & account deletion |
| `plans` | `/api/v1/plans` | Public subscription plan catalog & limits |
| `workspaces` | `/api/v1/workspaces` | Course workspace CRUD |
| `exam-context` | `/api/v1/workspaces/{id}/exam-context` | Exam date, lecturer, syllabus context |
| `sources` | `/api/v1/workspaces/{id}/sources` | Multi-file upload, OCR status, metadata, retry |
| `questions` | `/api/v1/workspaces/{id}/questions` | Extracted questions & tag review |
| `insights` | `/api/v1/workspaces/{id}/insights` | Topic Map, Lecturer Dossiers, Exam Predictions |
| `practice-sets` | `/api/v1/workspaces/{id}/practice-sets` | Practice set generation, answers, ratings |
| `search` | `/api/v1/search` | Cross-workspace question search |
| `export` | `/api/v1/workspaces/{id}/export` | Workspace / account ZIP export |
| `processing-hub` | `/api/v1/hubs/processing` | WebSocket, SSE stream, job & event inspection |

---

## Subscription plans & the demo account

Plans (`free`, `cram`, `ace`) live in one config, `app/services/plans.py`, and are served publicly at `GET /api/v1/plans`. Limits are enforced server-side; a blocked action returns HTTP 402 with
`{"detail": {"code": "upgrade_required", "feature": "...", "requiredPlan": "cram", "message": "..."}}`. There is no checkout: new signups are `free`, and `plan` is exposed on `/users/me`.

To run the demo as **Ace**:

- The built-in demo user (`user-deva-demo`, used when no token is sent) is put on `DEMO_PLAN` (default `ace`) on every startup. Set `DEMO_PLAN=free|cram|ace` to change it.
- To also promote registered accounts for a demo, set `DEMO_PLAN_EMAILS=alice@example.com,bob@example.com` (applied on startup).
- To start **every new account** on a plan (for example so a lecturer trying the app gets everything open), set `DEFAULT_SIGNUP_PLAN=ace` and restart. The default is `free`; an unknown value falls back to `free`. It only affects accounts created afterwards, existing users keep their plan.
- Or set one user directly: `UPDATE users SET plan = 'ace' WHERE email = 'you@example.com';`

Existing databases are migrated automatically on startup (the new `users.plan`, `users.practice_month`, `users.practice_used` and `workspaces.prediction_runs` columns are added if missing).
