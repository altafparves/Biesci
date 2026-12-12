# Biesci

**Turn scattered past exams into a searchable question bank, a topic map and a study plan.**

Biesci reads old exam files (PDF, JPG, PNG, HEIC) with OCR, tags every question by topic with a confidence score, and builds per-course insights: a cross-year **Topic Map**, a **Lecturer Dossier**, ranked **Exam Predictions** and style-matched **Practice Sets**.

Built by **Group Hallow** for *Web Application Development*, DTETI, Universitas Gadjah Mada.

![Biesci workspace](public/screens/workspace.png)

## Links

| | |
|---|---|
| Live website | https://biesci.vercel.app |
| About (team and roles) | https://biesci.vercel.app/about |
| User manual | https://biesci.vercel.app/manual ([PDF](docs/Biesci-Manual.pdf)) |
| Project showcase (ERD, architecture, status) | https://biesci.vercel.app/showcase |
| API documentation (OpenAPI) | https://biesci-be.duckdns.org/docs |
| Figma design | https://www.figma.com/design/hoBu8lkLZ7kClG1wrDoeFZ |

## Team

| Member | Role |
|---|---|
| Deva Zukananda | Frontend (Figma to code, workspace UI) |
| Altaf Parves Shua Ilham | Backend and AI/OCR pipeline, CI/CD, hosting |

## Features

- Accounts with per-user workspace isolation (one workspace per course)
- Batch upload of PDF, JPG, PNG and HEIC exam papers, grouped by year
- OCR question extraction and AI topic tagging, with a human review gate for low-confidence tags
- Exam Context (lecturer, exam date) that steers predictions and practice
- Topic Map heatmap, Lecturer Dossier and ranked Exam Predictions
- Practice Sets with a hidden model answer and self-report (Understood / Unsure / Not Yet)
- Global hybrid search across workspaces, workspace ZIP export, account deletion
- Subscription plans (Free, Cram, Ace) enforced on the server

## Architecture

```mermaid
flowchart LR
    U[Browser] --> V[Vercel: Next.js + Tailwind]
    V -->|HTTPS REST| A[FastAPI on VPS]
    A --> D[(SQL database)]
    A --> S[File storage]
    A --> W[Background worker: OCR, tagging, insights]
    W --> L[LLMs via OpenRouter]
```

### Data model (ERD)

12 tables. Source: [`docs/erd.mmd`](docs/erd.mmd). Rendered image: [`public/erd.svg`](public/erd.svg).

```mermaid
erDiagram
    users ||--o{ workspaces : owns
    workspaces ||--|| exam_contexts : has
    workspaces ||--o{ source_files : contains
    workspaces ||--o{ questions : holds
    workspaces ||--o{ topic_stats : summarizes
    workspaces ||--o{ lecturer_dossiers : profiles
    workspaces ||--o{ predicted_questions : predicts
    workspaces ||--o{ practice_sets : generates
    workspaces ||--o{ practice_items : scopes
    workspaces ||--o{ processing_jobs : runs
    source_files ||--o{ questions : "extracted into"
    questions ||--o{ question_tags : "tagged with"
    practice_sets ||--o{ practice_items : includes
```

## Tech stack

- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, hosted on Vercel
- **Backend:** FastAPI, SQLModel, Pydantic, hosted with Docker on a VPS
- **AI:** OpenRouter LLMs with failover
- **Quality:** GitHub Actions (lint, typecheck, build, pytest), protected `main`

## Run locally

Frontend (repo root):

```bash
npm ci
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local
npm run dev        # http://localhost:3000
```

Without a reachable backend the frontend falls back to built-in sample data.

Backend:

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000   # docs at http://localhost:8000/docs
pytest                                       # backend tests
```

See [`backend/README.md`](backend/README.md) for configuration such as `DEMO_PLAN`.

## Git workflow

`feat/*` or `fix/*` → pull request into `dev` (CI + Vercel preview) → milestone pull request `dev` → `main` (production). Direct pushes to `main` are blocked. Enable the local hook once per clone: `git config core.hooksPath .githooks`.

## Documentation

- Design specs and plans: [`docs/superpowers/`](docs/superpowers)
- Original stack decision RFC: [`docs/rfc-stack-decision.md`](docs/rfc-stack-decision.md)
