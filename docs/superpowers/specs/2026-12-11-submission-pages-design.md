# Submission Pages (About, Manual, Showcase) — Design

## Intent
Course submission needs: deployed site, About page (team + roles), a short usage manual, and the site URL. Goal is a top score, so we also showcase the engineering depth (ERD, Figma, architecture, CI/CD, tests) to show serious effort.

## Goals
- `/about`, `/manual`, `/showcase` as separate public routes on the existing Next.js app (https://biesci.vercel.app), each linkable on its own in the submission form.
- Shared nav/footer links between the three, plus links from the landing page footer/navbar.
- Rewrite `README.md` into a real project README (live URL, backend URL, screenshots, stack, run instructions, links to the three pages). Keep the old RFC in `docs/`.
- A "Try the demo" box with a seeded demo login (credentials to be provided by Altaf; no secrets committed beyond a throwaway demo account).

## Non-goals
- Demo video: recorded later (after bug/test cleanup) with Hyperframes (`/brag`). Showcase page gets a hidden/"coming soon" video slot.
- No docs framework, no CMS, no new deploy.
- No backend changes.

## Anti-goals
- Pages that look bolted-on: they must reuse the landing's visual language (Instrument Serif/Sans, blue + yellow tokens, Logo, Reveal).
- Hardcoding plan limits (CLAUDE.md rule): showcase/manual read plans from the API if they mention limits.

## Content
- **/about**: what Biesci is and the problem; team Hallow (Deva Zukananda — Frontend; Altaf Parves Shua Ilham — Backend; roles worded per Altaf's confirmation); course context (Web Application Development, DTETI UGM); tech stack.
- **/manual**: numbered steps with anchors — sign up/log in → create workspace → upload past exams → review low-confidence tags → add Exam Context → read Topic Map / Lecturer Dossier / Predictions → generate Practice Sets and self-report → global search → export ZIP / plans / settings. Also exported as `docs/MANUAL.md` (and PDF if the form wants a file).
- **/showcase**: ERD (Mermaid generated from the 12 SQLModel tables, rendered as static SVG/image so it needs no client lib), Figma link (file `hoBu8lkLZ7kClG1wrDoeFZ`), architecture diagram (Vercel → FastAPI on VPS `biesci-be.duckdns.org` → DB/OCR/LLM), links to API docs (`/docs`), GitHub repo, CI/CD pipeline, backend test suite summary, feature checklist F1–F9, video slot.

## Constraints
- 3-tier git flow: `feat/submission-pages` off `dev`, PR into `dev`; `main` only via milestone PR. No AI attribution in commits.
- Run `npm run lint && npx tsc --noEmit && npm run build` before commit.

## Approaches considered
- **A. Separate pages (chosen)**: one URL per deliverable; best for the form and for graders.
- B. One long About page: fastest, buries the manual.
- C. Docs site (Docusaurus): polished but extra deploy, overkill.

## Left to the builder
Exact layout/copy, ERD rendering method, screenshot capture for README/manual, nav placement.

## Decisions (Altaf, 2026-12-11)
- Roles: Deva = Frontend; Altaf = Backend + AI/OCR pipeline.
- Demo account: not yet. "Try the demo" box ships hidden/placeholder until an account exists.
- Submission: manual is submitted as a PDF (generate from `docs/MANUAL.md`), plus site URL.
- README is one repo file (rewritten), not site pages.
- Order: build these pages first; bug/test sweep and the Hyperframes video come after.
