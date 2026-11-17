# CLAUDE.md — Biesci Project & Agent Instructions

Welcome, Claude Code! You are working on **Biesci** (Web Application Development — DTETI UGM, **Group Hallow**: **Deva Zukananda** & **Altaf Parves Shua Ilham**).

---

## 🚨 MANDATORY FIRST ACTION (ACTIVE RFC REVIEW)

We are currently in the **Architecture & Tech Stack Decision Phase** before scaffolding the codebase and slicing the Figma prototype for next week's deployment on **Vercel**.

Whenever a session starts (especially if the user is **Deva** pulling the repo for the first time):

1. **Read `README.md` in full** before doing anything else.
2. **Give an Objective Architectural Review:**
   - Briefly summarize the core proposal in `README.md` (locking **Next.js + Tailwind CSS on Vercel** for the frontend so we can slice the Figma prototype by next week, while choosing between **Option A, B, C, or D** for the backend).
   - Provide your own honest, technical critique as Claude on the 4 options (`Option A: Full Microsoft Blazor+.NET`, `Option B: Full-Stack Next.js`, `Option C: Hybrid Next.js + ASP.NET Core API`, `Option D: Next.js + Python FastAPI`) given Biesci's workload (PDF/JPG/PNG/HEIC exam upload, OCR layout extraction, LLM confidence tagging, 3-panel Workspace UI, and 1-week prototype deadline).
3. **Interview Deva for His Decision & Comments:**
   Ask Deva:
   - Does he agree with locking **Next.js (App Router, TypeScript) + Tailwind CSS on Vercel** for next week's UI prototype?
   - Which backend option (`B`, `C`, `D`, or `A`) does he prefer (both for the prototype and final build)?
   - How would he like to split the Figma slicing / setup tasks between Deva & Altaf?
   - Any additional concerns, ideas, or changes to the RFC?
4. **Record & Push the Decision:**
   - Once Deva answers, **edit Section 6 (`## 6. Team Review & Decision Log`) in `README.md`** to fill in Deva's checkboxes, comments, and your (Claude Code's) technical notes.
   - Commit the updated `README.md` (e.g., `docs: add Deva's architecture review and sign-off`) and run `git push origin main` so Altaf can see the result immediately.

*(Tip: The user can also trigger this workflow anytime by typing `/review-rfc` in Claude Code.)*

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

