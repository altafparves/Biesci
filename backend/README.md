# Backend Service Directory (`backend/`)

This directory is dedicated to the **Biesci Backend Service** under our **Root-Frontend + `/backend` Subfolder Monorepo** architecture:

- **Frontend (`/` Root Directory):** `Next.js (App Router, TypeScript) + Tailwind CSS` — matching the structure scaffolded at the repository root (`src/`, `public/`, `package.json`, `next.config.ts`). Deploys natively to **Vercel** without changing the Root Directory setting.
- **Backend (`/backend` Directory):** Fully isolated inside `backend/` so backend dependencies never conflict with root `node_modules` or `package.json`. Ready to host whichever backend option is finalized:
  1. **Option D (FastAPI Python):** `backend/app/main.py`, `backend/requirements.txt`, `backend/Dockerfile` (Deployed to Render / Railway / Vercel Python Runtime).
  2. **Option C (ASP.NET Core C#):** `backend/Biesci.Api/`, `backend/Biesci.Worker/` (Deployed to Render / Azure).
  3. *(If **Option B Full-Stack Next.js** is chosen, routes live under `src/app/api/v1/*` and this `backend/` folder can be removed).*

> **CI/CD Ready:** `.github/workflows/ci.yml` automatically detects and validates `backend/` as soon as `requirements.txt` (FastAPI) or `.csproj` (.NET) is added.


## Subscription plans & the demo account

Plans (`free`, `cram`, `ace`) live in one config, `app/services/plans.py`, and are served publicly at `GET /api/v1/plans`. Limits are enforced server-side; a blocked action returns HTTP 402 with
`{"detail": {"code": "upgrade_required", "feature": "...", "requiredPlan": "cram", "message": "..."}}`. There is no checkout: new signups are `free`, and `plan` is exposed on `/users/me`.

To run the demo as **Ace**:

- The built-in demo user (`user-deva-demo`, used when no token is sent) is put on `DEMO_PLAN` (default `ace`) on every startup. Set `DEMO_PLAN=free|cram|ace` to change it.
- To also promote registered accounts for a demo, set `DEMO_PLAN_EMAILS=alice@example.com,bob@example.com` (applied on startup).
- To start **every new account** on a plan (for example so a lecturer trying the app gets everything open), set `DEFAULT_SIGNUP_PLAN=ace` and restart. The default is `free`; an unknown value falls back to `free`. It only affects accounts created afterwards, existing users keep their plan.
- Or set one user directly: `UPDATE users SET plan = 'ace' WHERE email = 'you@example.com';`

Existing databases are migrated automatically on startup (the new `users.plan`, `users.practice_month`, `users.practice_used` and `workspaces.prediction_runs` columns are added if missing).
