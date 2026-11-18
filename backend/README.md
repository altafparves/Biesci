# Backend Service Directory (`backend/`)

Directory ini disiapkan untuk **Backend Service Biesci** pada skema **Root-Frontend + `/backend` Subfolder Monorepo**:

- **Frontend (`/` Root Directory):** `Next.js (App Router, TypeScript) + Tailwind CSS` — sesuai dengan struktur yang sudah di-scaffold Deva di root repo (`src/`, `public/`, `package.json`, `next.config.ts`). Otomatis ter-deploy ke **Vercel** tanpa konfigurasi tambahan.
- **Backend (`/backend` Directory):** Terisolasi penuh di dalam folder `backend/` sehingga tidak mencampur `node_modules` / `package.json` frontend. Siap diisi salah satu dari:
  1. **Option D (FastAPI Python):** `backend/app/main.py`, `backend/requirements.txt`, `backend/Dockerfile` (Deploy ke Render / Railway / Vercel Python Runtime).
  2. **Option C (ASP.NET Core C#):** `backend/Biesci.Api/`, `backend/Biesci.Worker/` (Deploy ke Render / Azure).
  3. *(Jika **Option B Full-Stack Next.js** yang dipilih, API cukup menggunakan `src/app/api/v1/*` di Next.js dan folder `backend/` ini bisa dihapus).*

> **CI/CD Ready:** `.github/workflows/ci.yml` sudah dikonfigurasi untuk otomatis mendeteksi dan mengetes `backend/` begitu file `requirements.txt` (FastAPI) atau `.csproj` (.NET) ditambahkan.

