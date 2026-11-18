# Backend Service Directory (`backend/`)

This directory is dedicated to the **Biesci Backend Service** under our **Root-Frontend + `/backend` Subfolder Monorepo** architecture:

- **Frontend (`/` Root Directory):** `Next.js (App Router, TypeScript) + Tailwind CSS` — matching the structure scaffolded at the repository root (`src/`, `public/`, `package.json`, `next.config.ts`). Deploys natively to **Vercel** without changing the Root Directory setting.
- **Backend (`/backend` Directory):** Fully isolated inside `backend/` so backend dependencies never conflict with root `node_modules` or `package.json`. Ready to host whichever backend option is finalized:
  1. **Option D (FastAPI Python):** `backend/app/main.py`, `backend/requirements.txt`, `backend/Dockerfile` (Deployed to Render / Railway / Vercel Python Runtime).
  2. **Option C (ASP.NET Core C#):** `backend/Biesci.Api/`, `backend/Biesci.Worker/` (Deployed to Render / Azure).
  3. *(If **Option B Full-Stack Next.js** is chosen, routes live under `src/app/api/v1/*` and this `backend/` folder can be removed).*

> **CI/CD Ready:** `.github/workflows/ci.yml` automatically detects and validates `backend/` as soon as `requirements.txt` (FastAPI) or `.csproj` (.NET) is added.
