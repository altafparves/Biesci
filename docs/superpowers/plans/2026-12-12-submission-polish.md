# Biesci Final Submission Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (user selected Native execution) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sync Biesci's live production deployment, wire the YouTube demo video and 3 production demo accounts (Ace, Cram, Free) with a 1-click sample exam ZIP, upgrade `README.md`, and regenerate a crisp 3-page `docs/Biesci-Manual.pdf` styled after the user's reference report.

**Architecture:** `src/content/site.ts` acts as the single source of truth for live links, the YouTube demo URL, the 3 demo accounts, and the static sample exam ZIP (`public/biesci-demo-papers.zip`). Production demo accounts are provisioned directly via the live FastAPI REST API (`https://biesci-be.duckdns.org/api/v1`), and `docs/Biesci-Manual.pdf` is rendered via headless Google Chrome from a dedicated print HTML template styled to match `536741_AltafParvesShuaIlham_CC.pdf`.

**Tech Stack:** Next.js (App Router), TypeScript, Tailwind CSS, FastAPI REST API, Headless Google Chrome (`--print-to-pdf`), GitHub CLI (`gh`).

**Spec:** `docs/superpowers/specs/2026-12-12-submission-polish-design.md`

## Global Constraints

- Zero AI slop wording and zero em-dashes (`—`) in `README.md`, `docs/Biesci-Manual.pdf`, and all edited web copy.
- `docs/Biesci-Manual.pdf` must be strictly 3 pages (no overflow to page 4), using classic serif body (~10.5-11pt), centered title/subtitle/team block, `#e8eef5` table headers with `#cbd5e1` borders, numbered sections, italic figure captions, and bottom-right page numbers.
- Git workflow: PR into `dev` first, verify CI, then PR `dev` into `main` (never push directly to `main`).
- Do not include `answer_keys.md` inside `public/biesci-demo-papers.zip` (only the 4 exam PDFs).
- `demo.ace@biesci.app` must have 0 workspaces; `demo.cram@biesci.app` must have 1 complete pre-populated workspace using the 4 Data Engineering PDFs; `demo.free@biesci.app` must be on `free` with 0 workspaces.

## Review Focus

- `public/biesci-demo-papers.zip` accidentally containing macOS `__MACOSX` or `.DS_Store` metadata or `answer_keys.md`: verify with `unzip -l` that only the 4 PDFs exist.
- `docs/Biesci-Manual.pdf` spilling 2-3 lines onto page 4: verify page count and visual layout by reading the rendered PDF with `read_file`.
- Broken relative image/doc links in `README.md` or stale TypeScript references after replacing `DEMO` with `DEMO_ACCOUNTS`: verify with `npx tsc --noEmit`, `npm run lint`, and `npm run build`.
- Cram demo account OCR/insights background jobs not finished before verification: poll job status until `completed` and verify Topic Map, Lecturer Dossier, Predictions, and Practice Set are populated.
- Production `https://biesci.vercel.app` still serving old `main` commit: verify HTTP 200 and updated content on `/about`, `/manual`, `/showcase`, and `/biesci-demo-papers.zip` after merging `dev` -> `main`.

---

### Task 1: Package Static Sample Exam Papers ZIP

**Files:**
- Create: `public/biesci-demo-papers.zip`
- Source: `backend/Demo-pdf/UAS_Data_Engineering_2022.pdf`, `2023.pdf`, `2024.pdf`, `2025.pdf`

**Interfaces:**
- Produces: static file `public/biesci-demo-papers.zip` served by Next.js/Vercel at `https://biesci.vercel.app/biesci-demo-papers.zip`.

- [ ] **Step 1: Create the clean ZIP archive without macOS junk files**

Run:
```bash
rm -f public/biesci-demo-papers.zip && (cd backend/Demo-pdf && zip -X ../../public/biesci-demo-papers.zip UAS_Data_Engineering_2022.pdf UAS_Data_Engineering_2023.pdf UAS_Data_Engineering_2024.pdf UAS_Data_Engineering_2025.pdf)
```

- [ ] **Step 2: Verify archive contents**

Run: `unzip -l public/biesci-demo-papers.zip`
Expected: Exactly 4 files (`UAS_Data_Engineering_2022.pdf` through `2025.pdf`), zero `answer_keys.md`, zero `__MACOSX` or `.DS_Store`.

---

### Task 2: Wire Video URL, 3 Demo Accounts, and Sample ZIP in Web App

**Files:**
- Modify: `src/content/site.ts:1-66`
- Modify: `src/app/manual/page.tsx:1-55`
- Modify: `src/app/showcase/page.tsx:1-85`
- Modify: `src/app/about/page.tsx:1-20`

**Interfaces:**
- Produces in `src/content/site.ts`:
  - `LINKS.demoZip: "https://biesci.vercel.app/biesci-demo-papers.zip"`
  - `VIDEO_URL: "https://youtu.be/ef7gvOsCss0"`
  - `DEMO_ACCOUNTS: { plan: "Ace" | "Cram" | "Free"; email: string; password: string; state: string }[]`
- Consumes: `public/biesci-demo-papers.zip` from Task 1.

- [ ] **Step 1: Update `src/content/site.ts`**

Add `demoZip` to `LINKS`, set `VIDEO_URL = "https://youtu.be/ef7gvOsCss0"`, and replace `DEMO` with `DEMO_ACCOUNTS` containing:
- `Ace`: `demo.ace@biesci.app` / `BiesciDemo2026!` / `"Empty workspace. Best for testing the full upload-to-practice flow with no plan limits."`
- `Cram`: `demo.cram@biesci.app` / `BiesciDemo2026!` / `"Pre-loaded with 4 Data Engineering exams (2022-2025), Topic Map, Dossier, Predictions, and Practice Set."`
- `Free`: `demo.free@biesci.app` / `BiesciDemo2026!` / `"Empty workspace. Best for verifying free-tier limits and upgrade prompts."`

- [ ] **Step 2: Update `src/app/manual/page.tsx`, `src/app/showcase/page.tsx`, and `src/app/about/page.tsx`**

- In `src/app/manual/page.tsx`: replace the single `DEMO` block with a compact "Quick try (demo accounts & sample files)" block showing the 3 accounts in a clean table plus a 1-click download link for `biesci-demo-papers.zip` and a link to the YouTube walkthrough video.
- In `src/app/showcase/page.tsx`: update the `Try the demo` section to render `DEMO_ACCOUNTS` and the `biesci-demo-papers.zip` download link (the `VIDEO_URL` section activates automatically).
- In `src/app/about/page.tsx`: add `Demo video (YouTube)` and `Sample exam papers (ZIP)` to `LINK_ROWS`.

- [ ] **Step 3: Verify TypeScript, lint, build, and zero em-dashes**

Run: `npx tsc --noEmit && npm run lint && npm run build`
Expected: All 3 commands exit 0 with zero errors.
Run: `grep -n '—' src/content/site.ts src/app/manual/page.tsx src/app/showcase/page.tsx src/app/about/page.tsx || echo "CLEAN"`
Expected: `CLEAN`.

---

### Task 3: Provision and Verify the 3 Production Demo Accounts

**Files:**
- Runtime state on `https://biesci-be.duckdns.org/api/v1` (no repo files modified).

**Interfaces:**
- Consumes: `backend/Demo-pdf/UAS_Data_Engineering_2022.pdf` through `2025.pdf` and live REST API at `https://biesci-be.duckdns.org/api/v1`.
- Produces: Live verified accounts matching `DEMO_ACCOUNTS` in `src/content/site.ts`.

- [ ] **Step 1: Provision `demo.ace@biesci.app` (Ace, 0 workspaces)**

Register (or log in if already present), set plan to `ace` via `PATCH /api/v1/users/me`, list workspaces via `GET /api/v1/workspaces`, and delete any existing workspaces so count is `0`.

- [ ] **Step 2: Provision `demo.free@biesci.app` (Free, 0 workspaces)**

Register (or log in), ensure plan is `free` and workspace count is `0`.

- [ ] **Step 3: Provision `demo.cram@biesci.app` (Cram, 1 full pre-loaded workspace)**

Register (or log in), set plan to `cram`, clear any old workspaces, create workspace `"Data Engineering"`, upload all 4 PDFs from `backend/Demo-pdf/` (`2022` to `2025`), wait for extraction/tagging jobs to finish, set Exam Context (course/lecturer/date), trigger insights generation (Topic Map, Lecturer Dossier, Exam Predictions) and generate 1 Practice Set.

- [ ] **Step 4: Verify all 3 accounts via API**

Confirm:
- `demo.ace@biesci.app`: `plan == "ace"`, `len(workspaces) == 0`.
- `demo.cram@biesci.app`: `plan == "cram"`, `len(workspaces) == 1`, questions > 0, topic map & predictions & practice set present.
- `demo.free@biesci.app`: `plan == "free"`, `len(workspaces) == 0`.

---

### Task 4: Upgrade `README.md`

**Files:**
- Modify: `README.md`

**Interfaces:**
- Consumes: `LINKS`, `TEAM`, `STACK`, `DEMO_ACCOUNTS`, `VIDEO_URL` from Task 2, and `public/screens/{landing,home,workspace}.png` + `public/biesci-demo-papers.zip`.

- [ ] **Step 1: Rewrite `README.md` with approved structure**

Include:
1. Title, crisp 2-sentence overview, Group Hallow / DTETI UGM attribution.
2. Deliverables & Links table (Live Website, About, Web Manual, Manual PDF, Demo Video, Sample Exam ZIP, Project Showcase, OpenAPI Docs, Figma).
3. Demo Video block (clickable link to `https://youtu.be/ef7gvOsCss0`).
4. Quick Try section: 3-account table (`Ace`, `Cram`, `Free`) + 3-step upload test guide pointing to `https://biesci.vercel.app/biesci-demo-papers.zip`.
5. Product Screenshots (`public/screens/workspace.png`, `landing.png`, `home.png`).
6. Team & Roles table synced with `src/content/site.ts`.
7. Core Features (concise, scannable).
8. System Architecture (Mermaid flowchart mentioning Vercel, FastAPI on Tencent Lighthouse VPS, Supabase PostgreSQL + Storage, OpenRouter LLMs) and Data Model / ERD (12 tables Mermaid diagram).
9. Tech Stack table synced with `src/content/site.ts`.
10. Run Locally & Git Workflow.

- [ ] **Step 2: Verify zero em-dashes and valid local paths**

Run: `grep -n '—' README.md || echo "CLEAN"`
Expected: `CLEAN`.
Verify all referenced local files (`public/screens/landing.png`, `public/screens/home.png`, `public/screens/workspace.png`, `docs/Biesci-Manual.pdf`, `docs/erd.mmd`, `public/erd.svg`, `public/biesci-demo-papers.zip`) exist on disk.

---

### Task 5: Regenerate and Visually Verify `docs/Biesci-Manual.pdf` (3 Pages)

**Files:**
- Temporary print HTML: `/Users/altafparvesh/.gemini/antigravity/brain/efd4be40-afe9-4095-82e9-91bc86f91e37/scratch/manual-print.html`
- Modify: `docs/Biesci-Manual.pdf`

**Interfaces:**
- Consumes: screenshots in `public/screens/`, deliverables/accounts from Task 2 & Task 3.
- Produces: `docs/Biesci-Manual.pdf` (strictly 3 pages, zero em-dashes).

- [ ] **Step 1: Write the compact print HTML matching `536741_AltafParvesShuaIlham_CC.pdf`**

Use classic serif typography (`"Times New Roman", Times, Georgia, serif`), 10.5pt body, 1.38 line height, centered bold title + italic subtitle + Group Hallow / DTETI UGM line, `#e8eef5` table headers with `#cbd5e1` 1px borders, numbered sections (`1.` to `4.`), embedded `workspace.png` with italic caption (`Figure 1. ...`), and CSS `@page` bottom-right page numbering (`1`, `2`, `3`).

- [ ] **Step 2: Render PDF via Headless Google Chrome**

Run:
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless=new --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="/Users/altafparvesh/WEB-project/Biesci/docs/Biesci-Manual.pdf" \
  "file:///Users/altafparvesh/.gemini/antigravity/brain/efd4be40-afe9-4095-82e9-91bc86f91e37/scratch/manual-print.html"
```

- [ ] **Step 3: Visually inspect every rendered page**

Read `docs/Biesci-Manual.pdf` with `read_file`. Verify:
- Exactly 3 pages (no 4th orphan page).
- Clean margins, no clipped tables, crisp serif typography, bottom-right page numbers, zero em-dashes.

---

### Task 6: Merge to `dev` and Release to Production (`main`)

**Files:**
- Git branches: `fix/landing-footer`, `feat/submission-polish`, `dev`, `main`.

- [ ] **Step 1: Commit submission polish on a feature branch and merge `fix/landing-footer` + submission polish into `dev`**

Use `gh pr create` and `gh pr merge` (after CI passes) to merge into `dev` cleanly without pushing directly to `main`. Ensure untracked local scratch folders (`.playwright-mcp/`, `video/`, `backend/Demo-pdf/`, `cicd-vercel-pipeline.md`) are NOT accidentally committed.

- [ ] **Step 2: Open and merge milestone PR `dev` -> `main`**

Run `gh pr create --base main --head dev ...`, wait for GitHub Actions CI + Vercel check to pass, and merge to `main`.

- [ ] **Step 3: Verify live production endpoints**

Check HTTP 200 on:
- `https://biesci.vercel.app`
- `https://biesci.vercel.app/about`
- `https://biesci.vercel.app/manual`
- `https://biesci.vercel.app/showcase`
- `https://biesci.vercel.app/biesci-demo-papers.zip`
