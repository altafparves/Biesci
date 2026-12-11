# Submission Pages (About, Manual, Showcase) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship public `/about`, `/manual`, `/showcase` pages, a rewritten README, an ERD, and a manual PDF for the course submission.

**Architecture:** Three static server-rendered Next.js App Router pages sharing one `InfoPage` shell (header + footer) and one content module (`src/content/site.ts`). The manual page is the single source of the manual; the submission PDF is produced by printing `/manual` headless (print stylesheet), so no second copy of the text exists. The ERD is a Mermaid source file rendered once to a committed SVG in `public/`.

**Tech Stack:** Next.js 16 (App Router), React 19, Tailwind 4 tokens already in `globals.css`, Instrument Serif/Sans. No new runtime dependencies. Dev-time only: `npx @mermaid-js/mermaid-cli`, Playwright MCP / headless Chrome for screenshots and PDF.

**Spec:** `docs/superpowers/specs/2026-12-11-submission-pages-design.md`

## Global Constraints

- Branch `feat/submission-pages` off `dev`; PR into `dev`. Never push `main`. No `Co-Authored-By` / AI attribution in commits or PR.
- Before each commit: `npm run lint && npx tsc --noEmit && npm run build` (there is no frontend test runner; do not add one).
- Roles: Deva Zukananda = Frontend; Altaf Parves Shua Ilham = Backend + AI/OCR pipeline. Course: Web Application Development, DTETI UGM, Group Hallow.
- URLs: frontend `https://biesci.vercel.app`; backend `https://biesci-be.duckdns.org` (API docs at `/docs`); repo `https://github.com/altafparves/Biesci`; Figma file key `hoBu8lkLZ7kClG1wrDoeFZ` (link `https://www.figma.com/design/hoBu8lkLZ7kClG1wrDoeFZ`).
- Do not hardcode plan limits; link to `/pricing` instead.
- Demo account does not exist yet: the "Try the demo" box and the video slot render nothing until their content constants are non-empty.
- Reuse existing visual language: tokens in `src/app/globals.css` (`bg-page`, `bg-subtle`, `text-ink`, `text-muted`, `border-line`, `text-brand-deep`, `bg-night`), `Logo`, `LandingLogo`, `font-serif` headings.
- Be honest in feature status: only mark a feature "Done" if a backend test or a working UI path exists for it; list unfinished items as "In progress"/"Planned".

## Review Focus

- Mobile (390px) layout of the ERD: it must scroll/zoom horizontally, not shrink to illegible.
- Printing `/manual` must hide header/footer/nav and avoid splitting a step across pages.
- Footer entries with no page stay plain text (existing convention); the new About/Manual/Showcase entries must be real links, no dead `#` anchors.
- Pages work signed-out and signed-in (no auth redirect; `AccountMenu` must not break for guests).
- Image `alt` text and link names are meaningful (ERD, Figma, screenshots).

---

### Task 1: Branch, shared shell and content module

**Files:**
- Create: `src/components/site/InfoPage.tsx`, `src/content/site.ts`
- Modify: `src/components/landing/Footer.tsx`, `src/components/landing/Navbar.tsx`

**Interfaces:**
- Produces: `InfoPage({ title: string; intro?: string; children: React.ReactNode }): JSX.Element` (server component; header with `Logo` link to `/`, nav links About / Manual / Showcase / Pricing, `AccountMenu`, footer with the same links; header, nav and footer carry class `print:hidden`).
- Produces in `src/content/site.ts`: `TEAM: { name: string; role: string; focus: string[] }[]`, `STACK: { layer: string; tech: string }[]`, `LINKS: { frontend: string; backend: string; apiDocs: string; repo: string; figma: string }`, `DEMO: { email: string; password: string } | null` (`null` for now), `VIDEO_URL: string` (`""` for now), `FEATURES: { id: string; name: string; status: "done" | "in-progress" | "planned"; note?: string }[]`.

- [ ] **Step 1:** `git checkout -b feat/submission-pages dev`; commit the two docs (spec + this plan) first: `docs: add submission pages design and plan`.
- [ ] **Step 2:** Create `src/content/site.ts` with the exports above. `TEAM` has the two members and roles from Global Constraints (focus bullets: Deva = Figma-to-code, workspace UI, landing; Altaf = FastAPI, OCR/AI pipeline, data model, plans, CI/CD, VPS hosting). `STACK` from the repo (Next.js/Tailwind on Vercel; FastAPI + SQLModel; OpenRouter LLM; GitHub Actions; Docker/VPS). Build `FEATURES` by reading `CLAUDE.md` "Project Context Summary" and `backend/tests/test_be0*.py` names; mark status per the honesty constraint.
- [ ] **Step 3:** Create `InfoPage.tsx` using the header markup pattern from `src/app/pricing/page.tsx`; max width `max-w-[960px]`, page title in `font-serif`.
- [ ] **Step 4:** In `Footer.tsx` Company column, change `About` to `{ label: "About", href: "/about" }` and add `Manual` (`/manual`) and `Showcase` (`/showcase`); in `Navbar.tsx` add an `About` link next to the existing ones (use `Link` for routes, keep `<a>` for `#` anchors).
- [ ] **Step 5:** Verify: `npm run lint && npx tsc --noEmit && npm run build` all pass. Commit `feat(fe): add shared info page shell and site content`.

### Task 2: About page

**Files:** Create `src/app/about/page.tsx`

**Interfaces:** Consumes `InfoPage`, `TEAM`, `STACK`, `LINKS`.

- [ ] **Step 1:** `export const metadata = { title: "About | Biesci" }`. Sections: what Biesci is and the problem (one paragraph from `CLAUDE.md` "Core Problem", in plain words), "Who built it" (one card per `TEAM` entry: name, role, focus list; Group Hallow, DTETI UGM, Web Application Development), "How it is built" (`STACK` table), "Links" (live site, API docs, repo, Figma).
- [ ] **Step 2:** Verify: run `npm run dev`, open `http://localhost:3000/about` at 1440px and 390px with Playwright MCP; both team members and roles visible, no horizontal overflow. Run lint/tsc/build. Commit `feat(fe): add About page`.

### Task 3: Manual page and PDF

**Files:** Create `src/content/manual.ts`, `src/app/manual/page.tsx`, `docs/Biesci-Manual.pdf` (generated); Modify `src/app/globals.css` (print rules).

**Interfaces:** Produces `MANUAL: { id: string; title: string; body: string[]; tip?: string }[]` (ordered steps; `id` is the anchor).

- [ ] **Step 1:** Write `MANUAL` (about 9 steps) after reading `src/components/workspace/WorkspaceView.tsx`, `src/app/signup/page.tsx`, `src/components/home/*`, `src/components/settings/*` so the wording matches real labels/buttons: 1 Sign up / log in; 2 Create a workspace (one per course); 3 Upload past exams (PDF/JPG/PNG/HEIC, drag and drop); 4 Review low-confidence topic tags; 5 Add Exam Context (lecturer, exam date); 6 Read Topic Map, Lecturer Dossier, Exam Prediction; 7 Generate and answer Practice Sets (Understood / Unsure / Not Yet); 8 Global search; 9 Settings: export workspace ZIP, delete account, plans (link to `/pricing`, no limits quoted).
- [ ] **Step 2:** `manual/page.tsx`: `InfoPage` with a sticky in-page table of contents (anchors from `id`) hidden on print, numbered steps, a "Quick start in 60 seconds" box on top. Include the DEMO box only when `DEMO !== null`.
- [ ] **Step 3:** In `globals.css` add `@media print` rules: hide `.print\:hidden` elements is already covered by Tailwind `print:` variants; add `break-inside: avoid` for step blocks via a `data-manual-step` attribute selector, white background.
- [ ] **Step 4:** Verify in browser at 1440 and 390; click each TOC anchor. Commit `feat(fe): add Manual page`.
- [ ] **Step 5:** After Task 6 deploys (or against local `npm run start`), generate the PDF headless: Playwright `page.pdf({ path: "docs/Biesci-Manual.pdf", format: "A4", printBackground: true })` on `/manual`; open the PDF and confirm no header/footer and steps not split. Commit `docs: add manual PDF`.

### Task 4: ERD

**Files:** Create `docs/erd.mmd`, `public/erd.svg`

- [ ] **Step 1:** Write `docs/erd.mmd` as a Mermaid `erDiagram` from `backend/app/infrastructure/db/models.py`: all 12 tables (users, workspaces, exam_contexts, source_files, questions, question_tags, topic_stats, lecturer_dossiers, predicted_questions, practice_sets, practice_items, processing_jobs) with their real columns (name + type, PK/FK marked) and relations from the `foreign_key=` fields (users 1—N workspaces; workspaces 1—1 exam_contexts; workspaces 1—N for every other workspace_id table; source_files 1—N questions; questions 1—N question_tags; practice_sets 1—N practice_items).
- [ ] **Step 2:** Render: `npx -y @mermaid-js/mermaid-cli -i docs/erd.mmd -o public/erd.svg -b transparent`. Verify: open the SVG; 12 entities, every FK from the model file present as a line (cross-check with `grep foreign_key models.py`).
- [ ] **Step 3:** Commit `docs: add ERD source and rendered SVG`.

### Task 5: Showcase page

**Files:** Create `src/app/showcase/page.tsx`; screenshots in `public/screens/`

**Interfaces:** Consumes `InfoPage`, `LINKS`, `STACK`, `FEATURES`, `DEMO`, `VIDEO_URL`.

- [ ] **Step 1:** Capture 4 screenshots of the live app via Playwright MCP into `public/screens/` (`landing.png`, `workspace.png`, `topic-map.png`, `practice.png`), using the biesci.vercel.app site; no personal data visible.
- [ ] **Step 2:** `showcase/page.tsx` sections in order: screenshots gallery (`next/image`, meaningful `alt`); Architecture (inline SVG or simple styled boxes: Browser → Vercel Next.js → FastAPI on VPS `biesci-be.duckdns.org` → database + OCR + LLM, with the async processing worker); ERD (`<img src="/erd.svg">` inside an `overflow-x-auto` container with a "Open full size" link); Design (Figma link); Engineering evidence (GitHub Actions CI/CD with preview + production deploys, protected `main`, backend pytest suite BE-01…BE-08 + plans tests, `/docs` OpenAPI link); Feature status table from `FEATURES`; Demo video section rendered only when `VIDEO_URL` is non-empty; demo credentials box only when `DEMO` is non-null.
- [ ] **Step 3:** Verify at 1440 and 390 (ERD scrolls horizontally, no page-level overflow). Lint/tsc/build. Commit `feat(fe): add Showcase page`.

### Task 6: README rewrite

**Files:** Create `docs/rfc-stack-decision.md` (via `git mv README.md`); Create new `README.md`

- [ ] **Step 1:** `git mv README.md docs/rfc-stack-decision.md`; fix its title line to mention it is the archived RFC. Check `CLAUDE.md` and `AGENTS.md` for references to "README.md Section 7" and update them to the new path.
- [ ] **Step 2:** New `README.md`: tagline + problem; live links table (site, About, Manual, Showcase, API docs, Figma); screenshot (`public/screens/workspace.png`); feature list; architecture and ERD (embed `docs/erd.mmd` as a Mermaid code block, GitHub renders it); tech stack; run locally (frontend `npm ci && npm run dev`, backend `cd backend && pip install -r requirements.txt && uvicorn app.main:app`, `NEXT_PUBLIC_API_URL`, `DEMO_PLAN`); git workflow summary; team and roles; course info.
- [ ] **Step 3:** Verify: every relative link in the README resolves (`grep -o '](\([^)]*\)' README.md` and check files exist). Commit `docs: rewrite README and archive stack RFC`.

### Task 7: Final verification and PR

- [ ] **Step 1:** `npm run lint && npx tsc --noEmit && npm run build` clean. Click through footer links on `/`, `/about`, `/manual`, `/showcase`, `/pricing` while signed out and signed in; no 404, no console errors (Playwright console messages).
- [ ] **Step 2:** `git push -u origin feat/submission-pages`; `gh pr create --base dev` with a body listing the pages, "Closes #N" only if an issue exists. Confirm GitHub Actions CI is green and the preview URL serves the three pages.
- [ ] **Step 3:** After merge to `dev`, remind Altaf that production (`biesci.vercel.app`) only updates via the milestone PR `dev` → `main`, which the submission needs before the deadline.
