# Biesci Final Submission Polish Design

Date: 2026-12-12
Status: Draft (awaiting approval)

## Intent and Why

Prepare Biesci for final Web Application Development course submission so that lecturers and graders can immediately verify every deliverable (live deployed app, About page with team and roles, short user manual PDF, demo video, and GitHub repository) with minimal friction, while also presenting the project cleanly as a portfolio piece.

## Goals

- Sync production (`main`) with all latest fixes from `dev` and `fix/landing-footer`.
- Wire the YouTube demo video (`https://youtu.be/ef7gvOsCss0`) into the web app (`/showcase`, `/about`, `/manual`) and `README.md`.
- Prepare 3 ready-to-use demo accounts (`Ace`, `Cram`, `Free`) on production:
  - `Ace`: clean account with zero workspaces for full end-to-end testing without plan limits.
  - `Cram`: pre-populated with 1 complete course workspace built from the 4 sample exam PDFs (2022 to 2025) so graders can inspect Topic Map, Lecturer Dossier, Exam Predictions, and Practice Sets immediately.
  - `Free`: clean account for testing server-enforced free-tier limits.
- Package the 4 sample exam PDFs from `backend/Demo-pdf/` into a single 1-click downloadable ZIP (`public/biesci-demo-papers.zip`, served at `https://biesci.vercel.app/biesci-demo-papers.zip`).
- Upgrade `README.md` so team roles, tech stack (including Supabase and Tencent Lighthouse VPS), screenshots, demo accounts, sample ZIP link, and video demo are accurate and complete.
- Regenerate `docs/Biesci-Manual.pdf` as a short, clean 3-page manual modeled after the typography and table layout of `536741_AltafParvesShuaIlham_CC.pdf`.

## Non-Goals and Anti-Goals

- No new backend features or schema changes.
- No AI slop wording, filler hype, or em-dashes (`—`) anywhere in `README.md`, `docs/Biesci-Manual.pdf`, or updated site copy.
- No bloated 6-10 page raw browser print of `/manual` and no orphan trailing lines on a final page.

## Constraints

- Follow repository Git workflow: feature branch -> PR into `dev` -> PR into `main` (direct pushes to `main` are blocked).
- Static files in `public/` are served directly by Next.js/Vercel without creating a new UI page route.
- Demo accounts must use the existing production API (`https://biesci-be.duckdns.org/api/v1`) without exposing real personal credentials.

## Approaches Considered

### Option A (Selected): Dedicated Compact Print PDF + Synced Web and README
- Maintain `src/content/site.ts` as the single source of truth for `VIDEO_URL`, `DEMO_ACCOUNTS` (Free, Cram, Ace), and `DEMO_PAPERS_ZIP`.
- Build a dedicated HTML/CSS print template styled after `536741_AltafParvesShuaIlham_CC.pdf` (classic serif body ~10.5-11pt, centered title block, light blue-gray `#e8eef5` table headers with `#cbd5e1` borders, numbered sections, italic figure captions, bottom-right page numbers) and render `docs/Biesci-Manual.pdf` via headless Chromium to a tight 3-page PDF.
- Upgrade `README.md` with synced team/stack, YouTube link, 3 screenshots (`landing`, `home`, `workspace`), Quick Try table (3 accounts + 1-click ZIP), architecture, and ERD.
- Trade-off: adds one small print-HTML generator script, in exchange for a crisp, short, academic-grade manual PDF.

### Option B (Rejected): Direct Print-to-PDF from `/manual`
- Print the existing `/manual` page directly to PDF after adding the demo account box.
- Trade-off: faster, but produces a 6-8 page document due to spotlight cards and FAQs, conflicting with the requirement for a short, clean manual.

## Decided Design Details

1. **Static Demo ZIP (`public/biesci-demo-papers.zip`)**
   - Contains `UAS_Data_Engineering_2022.pdf`, `UAS_Data_Engineering_2023.pdf`, `UAS_Data_Engineering_2024.pdf`, and `UAS_Data_Engineering_2025.pdf` from `backend/Demo-pdf/`.
   - Accessed directly at `https://biesci.vercel.app/biesci-demo-papers.zip` (static file download, not a `/demo` web route).

2. **Demo Accounts on Production (My Proposal, Confirmable)**
   - `demo.ace@biesci.app` / `BiesciDemo2026!` (Plan: `ace`, 0 workspaces, cleaned).
   - `demo.cram@biesci.app` / `BiesciDemo2026!` (Plan: `cram`, 1 pre-loaded workspace with the 4 Data Engineering PDFs, Exam Context, Topic Map, Lecturer Dossier, Exam Predictions, and Practice Set).
   - `demo.free@biesci.app` / `BiesciDemo2026!` (Plan: `free`, 0 workspaces, for limit testing).
   - If an existing Ace account should be cleaned and reused instead, swap its credentials in `src/content/site.ts`, `README.md`, and the PDF template.

3. **Web App Sync (`src/content/site.ts`, `/manual`, `/showcase`, `/about`)**
   - Set `VIDEO_URL = "https://youtu.be/ef7gvOsCss0"`.
   - Replace single `DEMO` with `DEMO_ACCOUNTS` list (Plan, Email, Password, State/Purpose) and `DEMO_PAPERS_ZIP`.
   - Render the 3-account Quick Try table and 1-click ZIP download button in `/manual` and `/showcase`, and include the Demo Video link on `/about`.

4. **`README.md` Structure**
   - Title, concise 2-sentence summary, Group Hallow / DTETI UGM attribution.
   - Deliverables & Links table (Live Website, About, Web Manual, Manual PDF, Demo Video, Sample Exam ZIP, Showcase, OpenAPI Docs, Figma).
   - Quick Try section (3 demo accounts table + 3-step instructions using `biesci-demo-papers.zip`).
   - Product Preview (Landing, Home, Workspace screenshots).
   - Team & Roles (synced with `src/content/site.ts`).
   - Core Features, Architecture (Mermaid), Data Model / ERD (Mermaid), Tech Stack (synced with Supabase & Tencent Lighthouse VPS), Run Locally, Git Workflow.

5. **`docs/Biesci-Manual.pdf` Layout (3 Pages, Style Matched to Reference Report)**
   - Page 1: Centered title ("Biesci User Manual"), italic subtitle, team line (Group Hallow, DTETI UGM), Deliverables & Links table, Section 1 (Overview & Quick Try with 3 Demo Accounts table + 1-click Sample Exam ZIP instructions).
   - Page 2: Section 2 (Step-by-Step Guide: 1. Sign In or Sign Up, 2. Create a Course Workspace, 3. Upload Past Exam Papers, 4. Review Low-Confidence Tags, 5. Set Exam Context & Generate Insights, 6. Practice Sets, Search & Export) with Figure 1 (Workspace screenshot).
   - Page 3: Section 3 (Subscription Plans comparison table: Free vs Cram vs Ace), Section 4 (Team & Roles table), and short Troubleshooting/Tips bullets. Tightly fitted to end cleanly on page 3.

6. **Production Release**
   - Merge `fix/landing-footer` and submission polish PR into `dev`, verify CI passes, then merge `dev` -> `main` and verify live URLs on `https://biesci.vercel.app`.

## Left to the Builder

- Exact HTML/CSS print margins and spacing tweaks to guarantee a clean 3-page PDF with zero overflow onto page 4.
- Exact Playwright/Chromium command to render the PDF and visually verify all 3 pages.
