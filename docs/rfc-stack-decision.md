# Biesci — Project Brief & Tech Stack Architecture RFC (archived)

> **Course:** Web Application Development (DTETI UGM)  
> **Team (Group Hallow):**  
> - Deva Zukananda (`24/546873/TK/60780`)  
> - Altaf Parves Shua Ilham (`24/536741/TK/59565`)  
> **Status:** Architecture Discussion & Prototype Slicing Brief (Target: Live Prototype on **Vercel** by Next Week)

---

## 1. Context & Immediate Goal (For Tomorrow's Sync)

**Biesci** turns scattered past exam files (`PDF`, `JPG`, `PNG`, `HEIC`) into a searchable per-course question bank with AI-extracted questions, confidence-scored topic tags, a cross-year **Topic Map** heatmap, a **Lecturer Dossier**, ranked **Exam Predictions** with an exam countdown, and style-matched **Practice Sets** with self-report tracking (`Understood` / `Unsure` / `Not Yet`).

### What Changed & Why We Are Reviewing the Stack
1. **Next Week's Deliverable:** We must turn our presented **Figma design** into a working **website prototype** and **deploy it live**.
2. **Deployment Hint from Lecturer:** Yesterday, the lecturer specifically mentioned deploying on **Vercel**—even though class sessions covered the Microsoft ecosystem (`ASP.NET Core`, `Blazor`, etc.).
3. **Important Technical Fact:** Vercel natively hosts **Next.js / React** (and static frontends), but **cannot natively run a long-running ASP.NET Core Web API / Background Worker / SignalR server**.

---

## 2. Core Consensus (TL;DR Decision)

> [!IMPORTANT]
> **We will use `Next.js (App Router, TypeScript) + Tailwind CSS` deployed on `Vercel` for the Frontend.**  
> Regardless of whether our final backend is **Full-Stack Next.js (Option B)**, **ASP.NET Core Web API (Option C)**, or **Python FastAPI (Option D)**, they **all share the exact same Next.js frontend**.

### Why Locking `Next.js` for the Frontend is the Best Move Right Now:
1. **1-Week Slicing Speed (Figma → Code):** Our Figma UI is visually rich—dark & light modes, radial glow surfaces, serif display headers + sans UI typography, a color-graded Topic Map heatmap, a 3-panel simultaneous Workspace (`Sources` | `Workshop` | `Studio`), inline low-confidence tag editing, and expandable practice cards. Slicing this pixel-for-pixel in **React + Tailwind CSS** is **3–4x faster** than fighting custom CSS in Blazor/Razor.
2. **Native Vercel Deployment:** Every `git push` automatically builds and deploys a live production + preview URL on Vercel with zero cold-start delay during class presentations.
3. **Zero-Regret Backend Flexibility:** By building the Next.js UI with a clean, typed data/service layer (`/api/v1` contract), we can ship next week's interactive prototype on Vercel immediately using realistic mock state—and plug in our final backend right after confirming the grading rubric with the lecturer.

---

## 3. The 4 Architecture Options (A, B, C, D) & Tradeoffs

### Option A — Full Microsoft Ecosystem *(Original PRD Baseline)*
**Stack:** `Blazor WebAssembly` (or `Blazor Web App .NET 8/9`) + `ASP.NET Core Web API` + `BackgroundService (Channel<T>)` + `SignalR` + `EF Core (Npgsql)` + `Supabase` + `OpenRouter`

* **Sub-variant A1 (PRD Split):** `Biesci.Client` (Blazor WASM on Cloudflare Pages/Vercel static) + `Biesci.Api` & `Biesci.Worker` (Docker on Render/Azure).
* **Sub-variant A2 (Blazor Monolith):** Single `.NET 8/9 Blazor Web App` hosted on Azure App Service or Render Docker (cannot be hosted on Vercel).

| Pros (Why it was in the PRD) | Tradeoffs / Risks (Why it's risky for next week) |
| :--- | :--- |
| • 100% aligned with Microsoft `.NET` material taught in class.<br>• Strong shared C# typing (`Biesci.Shared` DTOs) across client & server.<br>• `BackgroundService` + `Channel<T>` + `SignalR` handles long OCR & LLM jobs cleanly without serverless timeouts. | • **Slowest Figma slicing:** Translating our custom dark/light Figma design system, heatmap, and 3-panel layout into Razor components takes much longer than React + Tailwind.<br>• **Cannot run backend on Vercel:** Still requires Render/Azure Docker hosting.<br>• **Demo risk:** Render free-tier Docker containers sleep after 15 mins of inactivity (~30–60s cold start) and Blazor WASM has a heavier initial download. |

---

### Option B — Full-Stack Next.js on Vercel *(Fastest 1-Repo Velocity)*
**Stack:** `Next.js (App Router, TypeScript)` + `Tailwind CSS / shadcn/ui` + `Next.js Route Handlers` + `Supabase (Auth, Postgres, Storage, Realtime)` + `OpenRouter (Vercel AI SDK)` — **100% deployed on Vercel**.

```mermaid
flowchart LR
    subgraph Vercel["Vercel (Single Repo & Deployment)"]
        UI["Next.js App Router (React + Tailwind)\nPublic Zone + Home + 3-Panel Workspace"]
        API["Next.js Route Handlers (/api/v1/*)\nAuth, Workspaces, Insights, Practice Generation"]
        UI <--> API
    end

    subgraph External["Managed Cloud Services"]
        SB[("Supabase\nPostgres + Storage + Realtime")]
        OR["OpenRouter API\nVision OCR + LLM Tagging"]
    end

    API <--> SB
    API <--> OR
    UI <-->|"Live Status"| SB
```

| Pros | Tradeoffs / Risks |
| :--- | :--- |
| • **Fastest time-to-prototype & final delivery:** 1 repo, 1 language (`TypeScript`), 1 deployment (`Vercel`).<br>• **Zero DevOps friction:** No CORS issues, no separate backend Docker container, no Render cold-start sleep.<br>• Directly matches the lecturer's mention of deploying on Vercel. | • **No Microsoft/.NET code:** If the lecturer strictly grades on using C# / ASP.NET Core in the final submission, this doesn't include `.NET`.<br>• **Serverless execution limits:** Vercel Hobby functions have short timeouts, so batch uploads (F2–F4) must be triggered **per-file asynchronously** from the client rather than running a long in-memory background queue. |

---

### Option C — Hybrid: Next.js Frontend (Vercel) + ASP.NET Core Web API (Render/Azure) *(Best Academic + UI Balance)*
**Stack:** `Next.js + Tailwind CSS` (hosted on **Vercel**) + `ASP.NET Core Web API` & `BackgroundService Worker` (hosted on **Render / Azure for Students**) + `Supabase` + `OpenRouter`.

```mermaid
flowchart LR
    subgraph Vercel["Vercel (Frontend)"]
        UI["Next.js (TypeScript + Tailwind)\nLanding, Home, 3-Panel Workspace"]
    end

    subgraph DotNet["Render / Azure (Microsoft .NET Backend)"]
        API["ASP.NET Core Web API (/api/v1)\nControllers + Application Services + LINQ Analytics"]
        Worker["Biesci.Worker (BackgroundService)\nChannel<T> Queue: OCR -> Classify -> Refresh Insights"]
        API --> Worker
    end

    subgraph External["Managed Services"]
        SB[("Supabase Postgres & Storage")]
        OR["OpenRouter (Vision + LLM)"]
    end

    UI <-->|"REST /api/v1 + SignalR / Polling"| API
    API <--> SB
    Worker <--> SB
    Worker <--> OR
```

| Pros | Tradeoffs / Risks |
| :--- | :--- |
| • **Best of both worlds for our course:** Uses **Next.js on Vercel** for fast Figma slicing & next week's prototype, while keeping our **ASP.NET Core C# backend** (`Biesci.Api` + `Biesci.Worker`) from the PRD.<br>• C# `LINQ` is great for F6–F8 analytics (Topic Map matrix, Lecturer Dossier stats, Prediction ranking) and `BackgroundService` handles OCR jobs cleanly.<br>• Clean 2-person split (Frontend UI vs .NET API). | • **Two deployments to maintain:** Vercel (frontend) + Render/Azure (backend), requiring CORS configuration and keeping TypeScript & C# DTOs in sync.<br>• Need to handle `.heic` conversion and PDF page rendering via C# libraries (`PdfPig` / `Magick.NET`). |

---

### Option D — Industry Best-Practice / Fittest AI Stack: Next.js (Vercel) + FastAPI (Python) *(Best Technical Fit for OCR & AI)*
**Stack:** `Next.js + Tailwind CSS` (hosted on **Vercel**) + `FastAPI (Python)` (hosted on **Railway / Render / Fly.io**) + `Supabase (Postgres, Storage, Realtime)` + `OpenRouter`.

```mermaid
flowchart LR
    subgraph Vercel["Vercel (Frontend)"]
        UI["Next.js (TypeScript + Tailwind)\n3-Panel Workspace UI"]
    end

    subgraph PythonAPI["Render / Railway (AI & Document Backend)"]
        API["FastAPI (Python)\nREST /api/v1 + BackgroundTasks"]
        Doc["PyMuPDF + pillow-heif\nPDF Page Slicing & HEIC Conversion"]
        LLM["Pydantic / Instructor + OpenRouter\nVision OCR + Validated JSON Tagging"]
        API --> Doc
        API --> LLM
    end

    subgraph Supabase["Supabase"]
        DB[("Postgres + Storage")]
        RT["Supabase Realtime\nLive Job Status Updates"]
    end

    UI <-->|"REST / Auto OpenAPI Types"| API
    UI <-->|"Live Status"| RT
    API <--> DB
```

| Pros (Why this is the real-world industry standard) | Tradeoffs / Risks |
| :--- | :--- |
| • **Unbeatable for F2 & F3 (PDF, Images, `.HEIC`, OCR):** Python's `PyMuPDF (fitz)` and `pillow-heif` make converting iPhone `.heic` photos and slicing multi-page exam PDFs trivial.<br>• **Guaranteed Structured LLM Outputs (F4, F7, F8, F9):** `FastAPI` is built on `Pydantic`. Pairing Pydantic schemas with OpenRouter guarantees strictly validated JSON for confidence scores (`99%`, `62% Low`), heatmaps, and generated questions.<br>• **Auto-generated TypeScript client:** FastAPI exports `openapi.json` automatically so Next.js gets exact TypeScript types. | • **Two languages (`TypeScript` + `Python`):** Requires deploying FastAPI on Render/Railway alongside Next.js on Vercel.<br>• Like Option B, it does not use `.NET / C#` if the lecturer strictly requires Microsoft backend code. |

> **Why `FastAPI (Python)` over `Go (Golang)` for Option D?**  
> While `Go` has tiny RAM usage (~20MB) and great concurrency (`goroutines`), Go's ecosystem for **PDF layout parsing, `.heic` decoding, and LLM structured schema extraction** is weak and verbose compared to Python. Because Biesci's hardest backend work is document preprocessing + OCR + LLM prompt orchestration (not 100k req/sec raw routing), **FastAPI is significantly faster to build and maintain than Go**.

---

## 4. Side-by-Side Comparison Matrix

| Evaluation Criteria | **Option A**<br>Blazor + .NET API *(All-MS)* | **Option B**<br>Next.js Full-Stack *(All-Vercel)* | **Option C**<br>Next.js + .NET API *(Hybrid MS)* | **Option D**<br>Next.js + FastAPI *(AI Best-Practice)* |
| :--- | :---: | :---: | :---: | :---: |
| **Next Week Prototype Speed** | Slow | **Fastest** | **Fast** *(Next.js UI first)* | **Fast** *(Next.js UI first)* |
| **Figma Slicing Accuracy** | Hard (Manual CSS) | **Best (Tailwind)** | **Best (Tailwind)** | **Best (Tailwind)** |
| **Deploys on Vercel?** | Static client only | **100% on Vercel** | Frontend on Vercel | Frontend on Vercel |
| **Uses Microsoft .NET (Class)?** | **100% (.NET)** | No | **Yes (Backend .NET API)** | No |
| **PDF / HEIC / OCR Handling (F2–F3)** | Medium (`PdfPig`/`Magick`) | Medium (Node libs) | Medium (`PdfPig`/`Magick`) | **Best (`PyMuPDF` + `pillow-heif`)** |
| **LLM Structured JSON (F4, F8, F9)** | Good (`Extensions.AI`) | **Great (`Zod` / AI SDK)** | Good (`Extensions.AI`) | **Best (`Pydantic` / `Instructor`)** |
| **Long Background Jobs** | **Great (`BackgroundService`)** | Needs per-file async calls | **Great (`BackgroundService`)** | **Great (`BackgroundTasks`)** |
| **Infra / DevOps Simplicity** | High complexity | **Simplest (1 Repo/Host)** | Medium (Vercel + Render) | Medium (Vercel + Render/Railway) |

---

## 5. Recommended Action Plan (Phase 1 vs Phase 2)

Because **Options B, C, and D all use `Next.js + Tailwind CSS` on Vercel for the frontend**, we can start building immediately without waiting:

### Phase 1 — This Week (For Next Week's Prototype Presentation)
1. **Scaffold `Next.js (App Router, TypeScript) + Tailwind CSS`** in this repository and connect it to **Vercel**.
2. **Slice All Figma Screens & Components** (from `.figma-inspect/` & Figma file):
   * **Design System:** Dark & Light theme tokens, serif display headings + sans UI font pairing, custom Biesci SVG logo, status/confidence badges.
   * **Public Zone:** Landing Page, Login (`00a`), Sign Up (`00b`).
   * **Home Dashboard:** Workspace course grid, Global cross-workspace search bar, and *"New workspace"* modal dialog.
   * **Workspace (3-Panel Live Surface):**
     * **Left (`Sources Panel`):** Drag-and-drop exam upload zone (`PDF/JPG/PNG/HEIC`), batch upload summary, year-grouped file list, inline low-confidence tag confirmation (`Confirm tags` / `Edit tag`), and `Exam context` form.
     * **Center (`Workshop Panel`):** Interactive `Topic map` heatmap (filterable by exam type & lecturer), `Lecturer dossier` card, `Exam prediction` ranked list with countdown banner, and `Practice set` accordion with hidden model answer (`Show answer`) + 1-tap self-report (`Understood` / `Unsure` / `Not Yet`).
     * **Right (`Studio Panel`):** On-demand generator triggers, dismissible `Exam Context` prompt card, and Practice Set generator controls.
   * **Settings:** Profile & Data/Privacy (Workspace ZIP export & account deletion).
3. **Interactive Prototype State:** Back the UI with a clean `/api/v1` client interface + rich interactive mock state so every click, filter, upload simulation, tag review, and practice rating works live on the deployed Vercel URL.

### Phase 2 — Right After Prototype / Lecturer Confirmation
Ask the lecturer **one question** in class: *"Pak/Bu, untuk deployment ke Vercel kami menggunakan Next.js di frontend. Apakah untuk backend/API wajib tetap menggunakan ASP.NET Core C#, atau boleh menggunakan Next.js API / Python FastAPI?"*
* **If `.NET` is required:** We use **Option C** (`Next.js` + `ASP.NET Core Web API`).
* **If backend is flexible & we want the strongest AI/OCR pipeline:** We use **Option D** (`Next.js` + `Python FastAPI`).
* **If we want the fastest single-repo shipping path:** We use **Option B** (`Full-Stack Next.js` + `Supabase`).

---

## 6. Git Branching, Staging (`dev`), & Monorepo Rules

> [!CAUTION]
> **DIRECT PUSHES TO `main` (`git push origin main`) ARE BLOCKED.**  
> All daily development work (Frontend and Backend) **must be centralized in the `dev` branch** or via feature branches (`feat/*`) merged into `dev`.

### 6.1 Branching & Milestone Rules
```mermaid
flowchart LR
    F["feat/* or fix/*\n(Daily work by Deva & Altaf)"] -->|"Push / PR + CI Pass"| DEV["dev (Staging)\nCentral integration branch"]
    DEV -->|"Milestone PR Only\n(Completed & approved by both)"| MAIN["main (Production)\nFinal & Stable"]
```
- **`dev` (Staging / Active Development — Default Branch):** All ongoing commits and integrations happen here. Every push to `dev` automatically runs **GitHub Actions CI** (`lint`, `typecheck`, `build`) and deploys a **Vercel Staging Preview**.
- **`main` (Production / Milestone Releases Only):** Reserved strictly for completed **Milestone releases** that have been verified on `dev`. Updates to `main` are **only allowed via Pull Request (`dev` → `main`)**.
- **How to migrate existing local Next.js work from `main` to `dev`:**
  ```bash
  git stash -u
  git fetch origin
  git checkout -B dev origin/dev
  git stash pop
  git config core.hooksPath .githooks
  git add .
  git commit -m "feat(fe): initial Next.js + Tailwind scaffold"
  git push -u origin dev
  ```

### 6.2 Hybrid Monorepo Structure (Root Next.js + `/backend`)
To keep Deva's root-level Next.js scaffold (`src/`, `public/`, `package.json`) untouched and working seamlessly on Vercel while supporting our backend in the same repository:
- **`/` (Root):** Frontend `Next.js (App Router, TypeScript) + Tailwind CSS`
- **`/backend`:** Isolated Backend Service directory (ready for **FastAPI Python** or **ASP.NET Core C#** once confirmed with the lecturer)
- **`/.github/workflows/ci.yml`:** Automated CI pipeline for both Frontend and Backend

---

## 7. Team Review & Decision Log (Deva & Claude Code Sign-Off)

> **Instructions for Deva / Deva's Claude Code Agent:**  
> Run `/review-rfc` in Claude Code (or edit this section directly) to check your selections below, add your comments + Claude Code's architectural notes, and push back to **`origin/dev`** (NOT `main`).

### 7.1 Frontend Lock-In for Next Week's Prototype
- [x] **Altaf:** Agree — Lock `Next.js (App Router, TypeScript) + Tailwind CSS` deployed on **Vercel** for Phase 1 Prototype.
- [x] **Deva:** Agree — Lock `Next.js (App Router, TypeScript) + Tailwind CSS` on **Vercel** *(already scaffolding in root)*.

### 7.2 Preferred Backend Architecture Vote (Phase 2)
*Check one or rank your top choices:*
- [ ] **Option B:** Full-Stack `Next.js` on Vercel + `Supabase` *(1 Repo, Fastest Delivery)*
- [ ] **Option C:** Hybrid `Next.js` (Vercel) + `ASP.NET Core Web API` (Render/Azure) *(If `.NET` is required by lecturer)*
- [ ] **Option D:** AI Best-Practice `Next.js` (Vercel) + `FastAPI (Python)` (Render/Railway) *(Best for PDF/HEIC OCR & Pydantic LLM)*
- [ ] **Option A:** Full Microsoft `Blazor` + `ASP.NET Core Web API`

> **Backend vote deferred:** Deva will confirm the backend option later, after getting more information from the lecturer (is `.NET` required?). The prototype runs on mock data behind `src/lib/api.ts`, so the vote does not block Phase 1.

### 7.3 Deva's Comments & Task Split Notes
- **Status:** Frontend lock-in signed off; backend vote pending lecturer confirmation.
- **Deva's Notes:** Wants more information from the lecturer before choosing a backend option.
- **Preferred Slicing / Task Division:** Deva does **all of the Frontend** (Figma slicing in the root Next.js app). Altaf does the **Backend** (`/backend`, stack to be chosen after the backend vote).

### 7.4 Claude Code Agent's Architectural Assessment (From Deva's Session)
- **Agent Review:** Agree with locking Next.js + Tailwind on Vercel. Option A is the weakest fit (slowest Figma slicing, cannot run on Vercel). Option C is the safe choice if the lecturer requires `.NET`; Option D is the best technical fit for PDF/HEIC/OCR and validated LLM JSON; Option B is the simplest but limited by Vercel function timeouts for OCR/LLM jobs.
- **Mitigation already in place:** The frontend only talks to `src/lib/api.ts` (mock data today), so whichever backend is chosen later requires no component changes.
- **Suggested contract:** Since Deva owns the frontend and Altaf the backend, agree early on the `/api/v1` response shapes (start from `src/lib/types.ts`) so both sides can work in parallel.
- **Status of the frontend:** Initial scaffold pushed to `dev` (`feat(fe): initial Next.js + Tailwind scaffold`) with the Workspace screen sliced (Sources, Topic map, Studio).
