Read `README.md` and `CLAUDE.md` carefully.

You are helping **Deva** review the Biesci Tech Stack & Architecture RFC drafted by Altaf. Follow these steps:

1. **Summarize & Critique:**
   - Briefly present the key proposal in `README.md`: locking **`Next.js (TypeScript) + Tailwind CSS` on Vercel** for next week's Figma prototype, and choosing between **Option A (Blazor + .NET)**, **Option B (Full-Stack Next.js)**, **Option C (Next.js + ASP.NET Core API)**, and **Option D (Next.js + Python FastAPI)**.
   - Share your own concise, objective engineering opinion on the tradeoffs in `README.md` (specifically regarding the 1-week Vercel prototype deadline and Biesci's PDF/HEIC OCR + LLM tagging requirements).

2. **Ask Deva for His Input:**
   Ask Deva clearly:
   - **Q1 (Frontend):** Do you agree with locking **Next.js + Tailwind CSS (deployed on Vercel)** for next week's prototype?
   - **Q2 (Backend Direction):** Between **Options A, B, C, and D**, which backend architecture do you prefer (and should we confirm the `.NET` requirement with the lecturer first)?
   - **Q3 (Task Split & Notes):** Any additional comments or preferred task split for Figma slicing (e.g., Public/Home/Settings vs. 3-Panel Workspace)?

3. **Update `README.md` & Push to `dev` (NEVER `main`):**
   After Deva replies, update **`## 7. Team Review & Decision Log (Deva & Claude Code Sign-Off)`** in `README.md` with:
   - Deva's selected checkboxes (`[x]`)
   - Deva's comments/notes
   - Claude Code's brief architectural review note
   Then stage `README.md`, commit with `docs: add Deva's RFC review and sign-off`, and push to **`origin dev`** (NEVER push directly to `main`).
