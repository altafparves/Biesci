# CLAUDE.md — Biesci Project & Agent Instructions

Welcome, Claude Code (and any AI coding agent)! You are working on **Biesci** (Web Application Development — DTETI UGM, **Group Hallow**: **Deva Zukananda** & **Altaf Parves Shua Ilham**).

---

## 🛑 HARD RULE #1: 3-TIER GIT WORKFLOW (`feat/*` → `dev` → `main`) & NO AI ATTRIBUTION

> [!CAUTION]
> 1. **DIRECT PUSHES TO `main` (`git push origin main`) ARE STRICTLY FORBIDDEN!**
> 2. **NEVER ADD `Co-Authored-By: Claude` OR ANY AI ATTRIBUTION TO COMMITS OR PRs!** Do not include `Co-Authored-By: ... <noreply@anthropic.com>` in any commit message.

### Mandatory 3-Tier Branching Rules:
1. **`feat/<ticket-slug>` or `fix/<slug>` (Daily Ticket Work Branch):**
   - Branch off `dev` for every ticket (e.g., `git checkout -b feat/fe-01-types-mock dev`).
   - Run `npm run lint && npx tsc --noEmit && npm run build` before committing.
   - Push `feat/*` to `origin` and open a Pull Request into **`dev`** referencing the issue (`Closes #N`).
2. **`dev` (Staging / Integration Branch):**
   - Receives Pull Requests from `feat/*` and `fix/*` branches.
   - Every push/PR to `dev` automatically triggers **GitHub Actions CI** (`lint`, `typecheck`, `build`) and deploys to the **Vercel Staging/Preview environment**.
3. **`main` (Production / Milestone Releases Only):**
   - The `main` branch may **ONLY** be updated via a **Pull Request from `dev` → `main`** when a complete **Milestone** is 100% finished, tested on `dev`, passing all CI checks, and approved by both Deva and Altaf.
   - Never work directly on `main` and never run `git push origin main`.
4. **Activate Local Git Hooks (Run once per clone):**
   ```bash
   git config core.hooksPath .githooks
   ```

### 🛠️ If Deva Already Created Local Next.js Files While on `main`:
Do not delete any local files! Run these exact commands to safely move all local Next.js work (`src/`, `public/`, `package.json`, etc.) onto `dev` without conflicts:
```bash
# 1. Temporarily stash all local changes (including untracked files)
git stash -u

# 2. Fetch latest remote branches and switch to dev
git fetch origin
git checkout -B dev origin/dev

# 3. Restore all local Next.js files on top of dev
git stash pop

# 4. Activate the pre-push hook that protects main
git config core.hooksPath .githooks

# 5. Stage, commit, and push to origin/dev (NEVER commit .env.local!)
git add .
git commit -m "feat(fe): initial Next.js + Tailwind scaffold and components"
git push -u origin dev
```

---

## 🏗️ MONOREPO DIRECTORY ARCHITECTURE (Root Frontend + `/backend`)

Because Deva has already scaffolded **Next.js + Tailwind CSS directly in the Root Directory (`/`)**, we use a **Zero-Friction Hybrid Monorepo** layout so Deva's frontend files stay where they are and **Vercel works out-of-the-box with zero configuration**:

```text
Biesci/
├── src/                  # [FRONTEND] Next.js App Router (Deva & Altaf)
├── public/               # [FRONTEND] Static assets
├── package.json          # [FRONTEND] Next.js + Tailwind dependencies (Vercel auto-detects root)
├── next.config.ts        # [FRONTEND] Next.js config
├── backend/              # [BACKEND] Isolated Backend Service (FastAPI Python or ASP.NET Core)
│   └── README.md         # Dedicated subfolder for FastAPI (app/, requirements.txt) or .NET API
├── .github/workflows/
│   └── ci.yml            # [CI/CD] Automated CI checks for Frontend (Next.js) & Backend (FastAPI / .NET)
└── .githooks/
    └── pre-push          # [GUARDRAIL] Blocks direct git push to main
```

---

## 📋 ACTIVE RFC REVIEW (IF NOT YET SIGNED OFF)

1. Read `docs/rfc-stack-decision.md` Section 7 (`## 7. Team Review & Decision Log`).
2. If Deva's sign-off is still incomplete, summarize the architecture options (`Option B: Full-Stack Next.js`, `Option C: Next.js + ASP.NET Core`, `Option D: Next.js + FastAPI`), ask Deva for his preferences, update Section 7 in `docs/rfc-stack-decision.md`, and push to **`origin dev`** (NEVER `main`!).

---

## Project Context Summary (From PRD)
- **App Name:** Biesci
- **Core Problem:** Turn scattered past exam files (`PDF`, `JPG`, `PNG`, `HEIC`) into a searchable per-course question bank with OCR question extraction, AI topic tagging (with confidence scores & low-confidence human review), a cross-year **Topic Map** heatmap, **Lecturer Dossier** testing profile, ranked **Exam Predictions** with exam countdown, and style-matched **Practice Sets** with self-report tracking (`Understood` / `Unsure` / `Not Yet`).
- **Key Navigation Zones:**
  1. **Public Zone:** Landing Page, Login (`00a`), Register (`00b`)
  2. **Authenticated Zone:**
     - **Home:** Per-course Workspace grid + `New Workspace` dialog + Global cross-workspace search bar
     - **Workspace (`/w/[workspaceId]`):** Single-page composite workspace with **3 live orthogonal panels**:
       - **Left (`Sources Panel`):** Drag-and-drop multi-format upload, year-grouped file list, inline low-confidence tag review, Exam Context input
       - **Center (`Workshop Panel`):** Live feed of insight cards (`Topic Map`, `Lecturer Dossier`, `Exam Prediction`) + expandable `Practice Set` list
       - **Right (`Studio Panel`):** 4 on-demand generator buttons + dismissible post-upload Exam Context prompt card
     - **Settings (`/settings`):** Profile + Data & Privacy (Workspace ZIP export & account deletion)

---

## 💳 Subscription Plans (Frontend + Backend must follow)

Approved design: `docs/superpowers/specs/2026-12-02-subscription-plans-design.md`

- Plans: **Free**, **Cram** (Rp29k/mo), **Ace** (Rp59k/mo). Plan-based entitlements (not RBAC), enforced server-side; payment gateway is a dummy that just flips `user.plan`.
- Backend owns the single `PLANS` config and limit checks (upload, workspace create, generators); blocked actions return an upgrade-required error.
- Frontend reads plan data for `/pricing`, the landing pricing section, and upgrade prompts. Do not hardcode limits separately.
