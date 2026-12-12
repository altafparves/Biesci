# Biesci

**Turn scattered past exams into a searchable question bank, a topic map, and a study plan.**

Biesci extracts questions from past exam files (PDF, JPG, PNG, HEIC) with OCR, tags every question by topic with a confidence score, and flags uncertain tags for human review. From the reviewed bank, it generates per-course study insights: a cross-year **Topic Map**, a **Lecturer Dossier**, ranked **Exam Predictions**, and style-matched **Practice Sets**.

Built by **Group Hallow**.

![Biesci workspace](public/screens/workspace.png)

## Deliverables & Links

| Deliverable | Link | Notes |
|---|---|---|
| Live Website | https://biesci.vercel.app | Production deployment on Vercel |
| Demo Video | https://youtu.be/ef7gvOsCss0 | YouTube walkthrough of the live app |
| About (Team & Roles) | https://biesci.vercel.app/about | Group Hallow members, roles, and tech stack |
| User Manual (Web) | https://biesci.vercel.app/manual | Interactive step-by-step guide |
| User Manual (PDF) | [docs/Biesci-Manual.pdf](docs/Biesci-Manual.pdf) | Short 3-page printable manual |
| Sample Exam Papers (ZIP) | https://biesci.vercel.app/biesci-demo-papers.zip | 4 sample PDFs (2022 to 2025) for upload testing |
| Project Showcase | https://biesci.vercel.app/showcase | Architecture, ERD, screenshots, feature status |
| API Documentation (OpenAPI) | https://biesci-be.duckdns.org/docs | Live FastAPI Swagger UI |
| Figma Design | https://www.figma.com/design/hoBu8lkLZ7kClG1wrDoeFZ | Design tokens and screen layouts |

## Quick Try (Demo Accounts & Sample Files)

You can test Biesci immediately using one of the three seeded accounts below (one for each subscription tier):

| Plan | Email | Password | Workspace State |
|---|---|---|---|
| **Ace** | `altaface@mail.com` | `biesci123` | Clean (0 workspaces). Best for testing the full upload-to-practice flow with no plan limits. |
| **Cram** | `devacram@mail.com` | `biesci123` | Pre-loaded with a completed *Data Engineering* workspace (4 past exams, Topic Map, Lecturer Dossier, Exam Predictions, and Practice Set). |
| **Free** | `freeaccount@mail.com` | `biesci123` | Clean (0 workspaces). Best for verifying server-enforced free-tier limits and upgrade prompts. |

> **Note:** Newly registered accounts via **Sign up** are automatically assigned the **Ace** plan so evaluators can try every feature without hitting paywalls. Use `freeaccount@mail.com` or `devacram@mail.com` if you want to test Free or Cram plan limits.

### Test the upload pipeline in 3 steps

1. Download the sample exam bundle: [biesci-demo-papers.zip](https://biesci.vercel.app/biesci-demo-papers.zip) (contains 4 *UAS Data Engineering* PDFs from 2022 to 2025).
2. Extract the ZIP, log in with the **Ace** account (`altaface@mail.com` / `biesci123`), and click **New workspace**.
3. Drag and drop the 4 PDFs into the **Sources** panel, wait for OCR and tagging to finish, then open **Topic Map**, **Lecturer Dossier**, **Exam Prediction**, and **Practice Set**.

## Product Screens

<details>
<summary>View Landing and Home screenshots</summary>

### Landing page
![Biesci landing page](public/screens/landing.png)

### Home (course workspaces & global search)
![Biesci home page](public/screens/home.png)

</details>

## Team: Group Hallow

| Member | NIM | Role | Email | Focus Areas |
|---|---|---|---|---|
| **Altaf Parves Shua Ilham** | `24/536741/TK/59565` | Backend & System Architect | altafparvesh@gmail.com | Product and UI design direction, repo setup, branching workflow, system architecture, FastAPI backend, relational data model, AI/OCR extraction and tagging pipeline, insights engine, practice generator, hybrid search, ZIP export, subscription plans, CI/CD, and cloud infrastructure (Vercel, Supabase, Tencent Lighthouse VPS). |
| **Deva Zukananda** | `24/546873/TK/60780` | Frontend Developer | zukananda7@gmail.com | Figma-to-code implementation, landing page, auth screens, design tokens, 3-panel workspace UI (Sources, Insight Feed, Studio), Topic Map, Lecturer Dossier, Prediction, and Practice Set views. |

## Core Features

- **Ingestion & OCR:** Batch drag-and-drop upload for PDF, JPG, PNG, and HEIC exam papers grouped by year, with non-exam document guardrails and background OCR extraction.
- **AI Tagging with Human Review:** Automatic 5-tag classification per question with confidence scores; items below 75% confidence enter a review gate before shaping insights.
- **Per-Course Insights:** Exam Context (lecturer, exam type, date, syllabus) feeds a cross-year Topic Map heatmap, Lecturer Dossier, and ranked Exam Predictions.
- **Active Practice & Search:** Style-matched Practice Sets with hidden solutions and self-report ratings (`Understood` / `Unsure` / `Not Yet`), plus global hybrid search across workspaces.
- **Isolation, Portability & Plans:** Per-user workspace isolation, portable workspace ZIP export, account deletion, and server-enforced subscription tiers (`Free`, `Cram`, `Ace`).

## Architecture

```mermaid
flowchart LR
    U[Browser] --> V[Vercel: Next.js + Tailwind]
    V -->|HTTPS REST| A[FastAPI on Tencent Lighthouse VPS]
    A --> D[(Supabase PostgreSQL)]
    A --> S[Supabase Storage]
    A --> W[Background Worker: OCR, Tagging, Insights]
    W --> L[OpenRouter LLMs with Failover]
```

### Data Model (ERD)

12 tables centered on `users` and `workspaces` for strict per-user isolation. Source: [`docs/erd.mmd`](docs/erd.mmd). Rendered SVG: [`public/erd.svg`](public/erd.svg).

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

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js (App Router), React, TypeScript, Tailwind CSS |
| Frontend Hosting | Vercel (PR previews, production from `main`) |
| Backend | FastAPI (Python), SQLModel, Pydantic |
| Database & Storage | Supabase (PostgreSQL, Auth, Storage bucket `exam-papers` with local fallback) |
| AI / OCR | OpenRouter LLMs with failover, embeddings for hybrid search |
| Backend Hosting | Tencent Lighthouse VPS (Docker, Caddy HTTPS) |
| Quality & CI/CD | GitHub Actions (lint, typecheck, build, pytest), protected `main` branch |
| Design | Figma design system, Instrument Serif and Instrument Sans |

## Run Locally

### Prerequisites

- **Git**
- **Node.js 20+** and **npm** (for the Next.js frontend)
- **Python 3.12+** (for the FastAPI backend)
- An **OpenRouter API key** (optional; required only if you want live OCR, tagging, and insight generation locally)

### 1. Clone the repository

```bash
git clone https://github.com/altafparves/Biesci.git
cd Biesci
```

### 2. Start the backend (FastAPI)

Open a terminal in the `backend/` directory, create a virtual environment, install dependencies, and start the API server:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Add OPENROUTER_API_KEY if you want live AI calls
uvicorn app.main:app --reload --port 8000
```

- API base URL: `http://localhost:8000/api/v1`
- Interactive OpenAPI docs: `http://localhost:8000/docs`
- Run the backend test suite:

```bash
pytest
```

The backend automatically initializes a local SQLite database and seeds the three demo tier accounts (`altaface@mail.com`, `devacram@mail.com`, `freeaccount@mail.com`, all with password `biesci123`). See [`backend/README.md`](backend/README.md) for all environment variables.

### 3. Start the frontend (Next.js)

Open a second terminal at the repository root:

```bash
npm ci
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local
npm run dev
```

Open `http://localhost:3000` in your browser and sign in with any of the seeded accounts above (or register a new account). Without a reachable backend, the frontend automatically falls back to built-in sample data so you can still preview the UI.

## Git Workflow

`feat/*` or `fix/*` -> pull request into `dev` (CI + Vercel preview) -> milestone pull request `dev` -> `main` (production). Direct pushes to `main` are blocked. Enable the local hook once per clone:

```bash
git config core.hooksPath .githooks
```

## Documentation

- Original stack decision RFC: [`docs/rfc-stack-decision.md`](docs/rfc-stack-decision.md)
- Entity relationship diagram source: [`docs/erd.mmd`](docs/erd.mmd)
