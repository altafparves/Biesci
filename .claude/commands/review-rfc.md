Read `README.md` and `CLAUDE.md` carefully.

You are helping **Deva** review the Biesci Tech Stack & Architecture RFC drafted by Altaf. Follow these steps:

1. **Summarize & Critique:**
   - Briefly present the key proposal in `README.md`: locking **`Next.js (TypeScript) + Tailwind CSS` on Vercel** for next week's Figma prototype, and choosing between **Option A (Blazor + .NET)**, **Option B (Full-Stack Next.js)**, **Option C (Next.js + ASP.NET Core API)**, and **Option D (Next.js + Python FastAPI)**.
   - Share your own concise, objective engineering opinion on the tradeoffs in `README.md` (specifically regarding the 1-week Vercel prototype deadline and Biesci's PDF/HEIC OCR + LLM tagging requirements).

2. **Ask Deva for His Input:**
   Ask Deva clearly:
   - **Q1 (Frontend):** Setuju pakai **Next.js + Tailwind CSS (deploy di Vercel)** untuk kejar prototype minggu depan?
   - **Q2 (Backend Direction):** Dari **Opsi A, B, C, atau D**, mana yang paling cocok menurutmu (dan apakah perlu konfirmasi ke dosen soal kewajiban `.NET`)?
   - **Q3 (Task Split & Notes):** Ada komentar tambahan atau pembagian tugas slicing halaman Figma (misal: Public/Home/Settings vs 3-Panel Workspace) yang diinginkan?

3. **Update `README.md` & Push to `dev` (NEVER `main`):**
   After Deva replies, update **`## 6. Team Review & Decision Log (Deva & Claude Code Sign-Off)`** in `README.md` with:
   - Deva's selected checkboxes (`[x]`)
   - Deva's comments/notes
   - Claude Code's brief architectural review note
   Then stage `README.md`, commit with `docs: add Deva's RFC review and sign-off`, and push to **`origin dev`** (NEVER push directly to `main`).
