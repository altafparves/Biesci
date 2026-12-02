# Biesci Landing Page (Figma) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Biesci landing page (desktop 1440 + mobile 390) in the Figma file, plus a handoff doc so Deva's Claude can build the page and the animated SVG.

**Architecture:** One new section "Landing" on the `Prototype` page (176:4) of file `hoBu8lkLZ7kClG1wrDoeFZ`. Each page section is its own named frame built with auto-layout and bound to the existing Design System Library variables and text styles (no new tokens). Sections are built one at a time and verified by screenshot.

**Tech Stack:** Figma MCP (`create_session`, `use_figma`, `get_screenshot`, `get_metadata`, `search_design_system`); skills `figma-use` (load before every `use_figma`) and `figma-generate-design`. Existing app fonts: Instrument Serif (display) + Instrument Sans (body).

**Spec:** `docs/superpowers/specs/2026-12-02-landing-page-design.md` (plans/prices: `docs/superpowers/specs/2026-12-02-subscription-plans-design.md`)

## Global Constraints

- Reuse variables/text styles from page `Design System Library` (141:5), Foundations frames 149:2 (Colors), 149:376 (Typography), 149:449 (Layout). No hardcoded hex; no new tokens.
- Palette 60/30/10: white/pale-blue surfaces, brand blue `#019ACD`, yellow `#FFCD2A`, ink `blue/950 #082634`.
- Light page background (`bg/page`) everywhere except exactly one dark section (`surface/ink`, blue/950).
- Never name or compare against competitors anywhere in copy or layer names.
- Frames: desktop 1440 wide, mobile 390 wide. English copy.
- Plans: Free, Cram (Rp29k/mo, "Most popular"), Ace (Rp59k/mo); limits exactly as in the plans spec table.
- Hero cards use generic sample content (e.g. "Signals & Systems"); no real lecturer or person names.
- CTAs point to `/signup` and `/login`; nav links and "See demo" are in-page anchors.
- Every frame has a semantic name (`Landing/Hero`, not `Frame 123`).

## Review Focus

- Long course/lecturer names or translated copy overflowing cards (cards must wrap/clip, not break layout).
- Text contrast on the dark layers section and on `surface/brand` areas (white text only on `brand-deep`; ink text on plain brand blue).
- Mobile: hero cards, dark isometric stack and pixel band must not cause horizontal overflow at 390.
- Hardcoded colors sneaking in instead of variable bindings.
- "Vs"/competitor wording appearing in the "Why different" copy.

---

### Task 1: Session, tokens audit, page skeleton

**Files:** Figma page `Prototype` (176:4) only.

**Interfaces:**
- Produces: `sessionId`; a section `Landing` containing empty frames `Landing/Desktop` (1440) and `Landing/Mobile` (390), vertical auto-layout; a note of variable and text-style names to reuse.

- [ ] **Step 1:** Load skills `figma-use` and `figma-generate-design`; call `create_session` (fileKey `hoBu8lkLZ7kClG1wrDoeFZ`).
- [ ] **Step 2:** Read variables and text styles via `get_variable_defs` and `search_design_system`; list serif display, sans body, mono (if any) style names and the semantic colors needed.
- [ ] **Step 3:** With `use_figma`, create section `Landing` on 176:4 holding frames `Landing/Desktop` and `Landing/Mobile`, placed clear of existing nodes.
- [ ] **Step 4:** Verify: `get_metadata` shows both frames with widths 1440 and 390, and `get_screenshot` shows no overlap with existing content.

### Task 2: Navbar and footer

**Files:** `Landing/Desktop` → `Landing/Navbar`, `Landing/Footer`; same on mobile.

**Interfaces:** Consumes Task 1 frames and style names. Produces components `Nav/Desktop`, `Nav/Mobile`, `Footer/Desktop`, `Footer/Mobile`.

- [ ] **Step 1:** Build navbar: logo, links Product / How it works / Pricing, "Sign in" (text), "Start free" (pill, `surface/accent`); hairline bottom border `border/default`.
- [ ] **Step 2:** Build footer: logo + tagline, columns Product, Resources, Company, Legal; bottom row with copyright. Hairlines and generous spacing.
- [ ] **Step 3:** Mobile variants: navbar collapses to logo + menu icon + "Start free"; footer columns stack 2×2.
- [ ] **Step 4:** Verify: screenshots of both at 1440 and 390; every fill/stroke is variable-bound.

### Task 3: Hero with floating paper cards

**Files:** `Landing/Hero` on both frames.

**Interfaces:** Produces component `Card/Paper` (props: rotation, title, content slot) reused by Task 5.

- [ ] **Step 1:** Headline in serif display style, centered, one word in mono style (e.g. "Study what *matters*." with the mono word); subcopy (sans); CTAs "Start free" (primary) and "See demo" (text + play icon).
- [ ] **Step 2:** Build `Card/Paper`; create 4 instances rotated ±3–8° around the headline: scanned exam PDF, `92%` topic chip (yellow), Lecturer Dossier snippet, exam countdown chip. Soft shadow, hairline border.
- [ ] **Step 3:** Mobile hero: stack headline/CTAs, keep 2 cards, no horizontal overflow.
- [ ] **Step 4:** Verify: screenshot; headline never overlaps cards at 1440 or 390.

### Task 4: Pixel band (Approach A)

**Files:** `Landing/PixelBand` on both frames.

**Interfaces:** Produces a vector group `PixelBand/Art` (named blocks, one layer per color) usable in the code handoff.

- [ ] **Step 1:** Generate a block grid (script in `use_figma`) forming a messy exam page that dissolves into scattered squares at its edge, using only `blue/500`, `blue/100`, white and `yellow/500`; text lines suggest questions.
- [ ] **Step 2:** Add caption in serif ("From scattered to searchable.") and one supporting sentence.
- [ ] **Step 3:** Mobile: scale the grid to 390 wide, same colors.
- [ ] **Step 4:** Verify: screenshot; only palette variables used; no stray 1px seams between blocks.

### Task 5: Feature rows

**Files:** `Landing/Features` on both frames.

**Interfaces:** Consumes `Card/Paper` from Task 3.

- [ ] **Step 1:** Four rows (Topic Map, Lecturer Dossier, Exam Prediction, Practice Sets), alternating text/illustration, each with a heading, 1–2 lines, and a small illustration built from palette colors (e.g. Topic Map as a blue-scale heatmap grid).
- [ ] **Step 2:** Mobile: rows stack with illustration first.
- [ ] **Step 3:** Verify: screenshot; heatmap uses blue ramp + yellow only for the high-yield cell.

### Task 6: Dark layers section

**Files:** `Landing/Layers` on both frames.

**Interfaces:** Produces named vector layers `Layer/1-Raw files`, `Layer/2-OCR`, `Layer/3-Topics`, `Layer/4-Predictions`, plus `Layer/Glow-node` and `Layer/Spine` — names are used by the animation handoff (Task 8).

- [ ] **Step 1:** Frame filled `surface/ink`, ~1200px tall on desktop. Left: a vertical text nav of the four layers and description; right: isometric stack of four rhombus layers, thin white/blue strokes, dotted vertical guides, a yellow-or-blue glowing node on the spine (as in the Fireworks reference, recolored).
- [ ] **Step 2:** Mobile: stack text above the illustration; illustration scales to fit width.
- [ ] **Step 3:** Verify: screenshot; text contrast passes (white on ink); layer names exactly as in Interfaces.

### Task 7: Why different, pricing, final CTA

**Files:** `Landing/Different`, `Landing/Pricing`, `Landing/FinalCTA` on both frames.

- [ ] **Step 1:** "Why Biesci is different": 4 points (built only for exams; learns from past years across a course; knows each lecturer's habits; predictions with a countdown; humans review low-confidence tags — pick the strongest 4). No competitor wording.
- [ ] **Step 2:** Pricing: three cards Free / Cram / Ace with the plan-table rows from the plans spec; Cram outlined in `surface/brand` with a yellow "Most popular" pill.
- [ ] **Step 3:** Final CTA band: serif headline + "Start free" button.
- [ ] **Step 4:** Mobile: pricing cards stack, Cram first.
- [ ] **Step 5:** Verify: screenshot; text search of the frame tree finds none of: competitor product names, "vs", "versus"; limits match the plans spec exactly.

### Task 8: Assemble, QA, and Deva handoff

**Files:** `Landing/Desktop`, `Landing/Mobile`; create `docs/superpowers/specs/2026-12-02-landing-handoff.md`.

**Interfaces:** Consumes all earlier layer and component names.

- [ ] **Step 1:** Order sections in both frames: Navbar, Hero, PixelBand, Features, Layers, Different, Pricing, FinalCTA, Footer; check spacing rhythm and that exactly one section is dark.
- [ ] **Step 2:** Full-page `get_screenshot` of both frames; check Review Focus items (overflow at 390, contrast, hardcoded colors via variable audit).
- [ ] **Step 3:** Write the handoff doc for Deva: Figma node links per section; tokens used; routes (`/` for logged-out only, CTAs to `/signup` `/login`); fonts (Instrument Serif/Sans); and the **animation spec** for the layers section: layer names from Task 6, stack order, glow-node path down the spine (start top, end on `Layer/4-Predictions`), duration 6s loop, easing ease-in-out, layers lift 8px on hover, `prefers-reduced-motion` = static; plus the pixel-band block animation idea (blocks fade in with stagger). State that exported static SVGs are the source.
- [ ] **Step 4:** Commit the handoff doc to `dev` (no AI attribution) and report Figma links to Altaf.
