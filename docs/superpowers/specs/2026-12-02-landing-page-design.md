# Biesci Landing Page — Design

Date: 2026-12-02 · Status: Draft, awaiting Altaf's approval

## Intent
Public landing page for Biesci (turns scattered past exams into a searchable question bank, topic map, lecturer dossier, exam predictions, practice sets). Built first in Figma, then sliced to Next.js. Style reference: **fireworks.ai** (editorial, mostly light, one dark feature section) re-coloured with Biesci's palette. Lecturer feedback it serves: (1) Biesci must read as clearly different from generic "chat over your files" tools; (2) the business model (plans) must be visible.

## Goals
- Light, editorial, premium feel; serif display headings + sans body (existing Biesci type pairing).
- Hero in the style of fanout.sh: centered headline, tilted exam-paper cards floating around it.
- One dark section with an animated isometric "layers" illustration.
- A pixel-dissolve band (exam paper → blocks) as the texture/image moment.
- Show the Free / Cram / Ace plans (see `2026-12-02-subscription-plans-design.md`).
- Explain *why Biesci is different* through its own strengths.

## Non-goals / anti-goals
- **Never name or compare against competitors** (no "Biesci vs X"). Differentiation is told through what Biesci uniquely does.
- Not a dark-themed site; not a copy of Fireworks' colours or fonts.
- No stock photography in v1.
- No real payment/auth flows on this page (CTAs link to `/signup`, `/login`).

## Constraints
- Figma file `hoBu8lkLZ7kClG1wrDoeFZ` (Biesci-altop). It already has a Design System Library page (Hero Variants A/B/C, Foundations: Colors, Typography, Layout, Competitor, Moodboard). **Reuse its variables/tokens and fonts; do not invent new ones.** Target page: `Prototype` (176:4).
- Palette (60/30/10): white/pale-blue surfaces, brand blue `#019ACD`, yellow accent `#FFCD2A`, ink `blue/950 #082634`.
- Frames: desktop 1440, mobile 390.
- Real animation cannot live in Figma; Figma holds static layered vectors, animation is built in code later.
- Skill `taste-skill:design-taste-frontend` was not installed; `frontend-design` used instead.

## Fireworks insights applied
- Page background is warm off-white (`#F9F7F5`) almost throughout; exactly one deep section (`#280016`, ~1200px). Map: warm white → `bg/page`; dark section → `blue/950` with blue glow.
- H1/H2 ≈ 48px serif, weight 400, tracking ≈ -3%, line-height ≈ 1.1; body sans 16–18px.
- Thin hairline dividers, generous whitespace, pill buttons, sparse colour.

## Page structure
1. **Navbar** — Fireworks-style: logo, links (Product, How it works, Pricing), Sign in, "Start free".
2. **Hero** — centered serif headline with one mono-styled word; subcopy; primary CTA + "See demo". 4 tilted paper cards around it, each a real Biesci artifact: scanned exam PDF, `92%` topic chip, Lecturer Dossier snippet, exam countdown.
3. **Pixel band** — messy exam paper dissolving into blocks of `blue/500`, `blue/100`, white and yellow; caption about scattered → organized. (Approach A below.)
4. **Feature rows** — Topic Map, Lecturer Dossier, Exam Prediction, Practice Sets; each with a small illustration.
5. **Dark layers section** — isometric stack of 4 layers: *Raw files → OCR → Topics → Predictions*; glowing node travels down; `blue/950` background.
6. **Why Biesci is different** — 3–4 points, no competitor named: built only for exams; learns from *past years* across a course; knows each lecturer's habits; predictions with a countdown; style-matched practice; humans review low-confidence tags.
7. **Pricing** — Free / Cram (Rp29k, "Most popular") / Ace (Rp59k); numbers from the plans spec.
8. **Final CTA + footer** — Fireworks-style multi-column footer.

## Approaches considered (pixel band)
- **A. Vector pixel art (chosen):** generated blocks in palette colours; crisp, no licensing, animatable in code later.
- B. Real photo + halftone/dither shader: richer but needs a good source image we don't have.
- C. Both: most polished, higher time cost and risk of visual noise.

## Decided by Altaf
Light hero + one dark section; pixel band separate from hero; Option A for the band; no competitor mentions; plan names Free/Cram/Ace.

## My calls (change if wrong)
English copy; reuse existing Figma tokens; mobile frame included; headline wording to be drafted by builder; Cram highlighted as "Most popular".

## Scope and route (decided by Altaf)
- **Scope: Figma only.** Altaf builds the landing page in Figma; the implementation plan covers frames, components, and the handoff to Deva. Deva builds the code.
- **Animated SVG is Deva's job, via his own Claude.** The handoff must include a self-contained animation spec (layer names, order, glow-node path, timing, easing, reduced-motion behaviour, exported static SVG layers) so his Claude can implement it without asking Altaf.
- **Route:** the landing page lives at `/` for logged-out visitors only; logged-in users still see Home at `/`. (No route change; `/` does two jobs, switched by auth state.)

## Answered from the repo
- Routes: CTAs go to `/signup` and `/login` (both exist in `src/app`).
- Fonts already in code: Instrument Serif (display) + Instrument Sans (body) via `next/font`; Figma tokens should match; tokens live in `src/app/globals.css`.
- `/` currently renders the authenticated Home (workspace grid), so the landing page's route needs a decision (see open questions).

## More calls by the builder (change if wrong)
- Pricing: static copy shaped like the backend `PLANS` config for now; swap to the shared source once backend exposes it.
- "See demo" and nav links scroll to in-page anchors; no demo asset in v1.
- Hero cards use illustrative sample content (generic course names like "Signals & Systems", no real lecturers).
- Pixel band is drawn once in Figma; code version is generated independently (CSS grid/canvas).
- Mobile: hero cards reduce to 2, layers section stays dark and stacks, pixel band scales down; respect `prefers-reduced-motion`.

## Left to the builder
Exact copy, illustration details, animation timing/spec for the code phase, and how feature rows are laid out (tabbed vs stacked).
