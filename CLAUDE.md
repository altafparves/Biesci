# CLAUDE.md — Biesci Project & Agent Instructions

Welcome, Claude Code (and any AI coding agent)! You are working on **Biesci** (Web Application Development — DTETI UGM, **Group Hallow**: **Deva Zukananda** & **Altaf Parves Shua Ilham**).

---

## 🛑 HARD RULE #1: GIT BRANCHING & STAGING WORKFLOW (NEVER PUSH TO `main`)

> [!CAUTION]
> **DILARANG KERAS (`STRICTLY FORBIDDEN`) melakukan `git push origin main` secara langsung!**
> Branch `main` dikunci oleh GitHub Branch Protection & `.githooks/pre-push`.

### Aturan Branching Wajib:
1. **`dev` (Default Integration / Staging Branch):**
   - **Semua kerjaan harian (Frontend Next.js maupun Backend) WAJIB dipusatkan ke branch `dev`** (atau melalui branch fitur `feat/<nama-fitur>` lalu merge/PR ke `dev`).
   - Setiap push ke `dev` akan otomatis menjalankan **GitHub Actions CI** (`lint`, `typecheck`, `build`) dan ter-deploy ke **Vercel Staging/Preview URL**.
2. **`main` (Production / Milestone Release Only):**
   - Branch `main` **HANYA** boleh di-update lewat **Pull Request dari `dev` → `main`** ketika **1 Milestone sudah 100% selesai, stabil, lulus CI, dan disetujui bersama (Deva & Altaf)**.
   - Jangan pernah bekerja langsung di `main` atau melakukan direct push ke `main`.
3. **Setup Git Hook Lokal (Wajib dijalankan sekali):**
   ```bash
   git config core.hooksPath .githooks
   ```

### 🛠️ Jika Deva Sudah Terlanjur Membuat File Next.js di Lokal pada Branch `main`:
Jangan hapus kerjaanmu! Jalankan perintah ini untuk memindahkan seluruh kerjaan Next.js (`src/`, `public/`, `package.json`, dll.) ke branch `dev` dengan aman tanpa konflik:
```bash
# 1. Simpan sementara file kerjaan lokal (termasuk untracked files)
git stash -u

# 2. Tarik update terbaru dan pindah ke branch dev
git fetch origin
git checkout -B dev origin/dev

# 3. Kembalikan semua file kerjaan Next.js ke atas branch dev
git stash pop

# 4. Aktifkan git hook pelindung main
git config core.hooksPath .githooks

# 5. Stage, commit, dan push ke origin/dev (JANGAN push .env.local!)
git add .
git commit -m "feat(fe): initial Next.js + Tailwind scaffold and components"
git push -u origin dev
```

---

## 🏗️ MONOREPO DIRECTORY ARCHITECTURE (Root Frontend + `/backend`)

Karena Deva sudah men-scaffold **Next.js + Tailwind CSS langsung di Root Directory (`/`)**, kita menggunakan struktur **Zero-Friction Hybrid Monorepo** agar kerjaan Deva tidak perlu dipindah-pindah dan **Vercel langsung jalan out-of-the-box**:

```text
Biesci/
├── src/                  # [FRONTEND] Next.js App Router (Deva & Altaf)
├── public/               # [FRONTEND] Static assets
├── package.json          # [FRONTEND] Next.js + Tailwind dependencies (Vercel auto-detects root)
├── next.config.ts        # [FRONTEND] Next.js config
├── backend/              # [BACKEND] Isolated Backend Service (FastAPI Python atau ASP.NET Core)
│   └── README.md         # Tempat Altaf menaruh FastAPI (app/, requirements.txt) atau .NET API
├── .github/workflows/
│   └── ci.yml            # [CI/CD] Auto-check Frontend (Next.js) & Backend (FastAPI / .NET)
└── .githooks/
    └── pre-push          # [GUARDRAIL] Memblokir git push langsung ke main
```

---

## 📋 ACTIVE RFC REVIEW (IF NOT YET SIGNED OFF)

1. Read `README.md` Section 6 (`## 6. Team Review & Decision Log`).
2. If Deva's sign-off is still blank, summarize the architecture options (`Option B: Full-Stack Next.js`, `Option C: Next.js + ASP.NET Core`, `Option D: Next.js + FastAPI`), fill in Deva's choices in `README.md`, and push to **`origin dev`** (NOT `main`!).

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
