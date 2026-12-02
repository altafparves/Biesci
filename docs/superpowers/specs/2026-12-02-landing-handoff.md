# Landing Page — Handoff to Deva (Figma → Next.js)

Date: 2026-12-02 · Design by Altaf · Spec: `2026-12-02-landing-page-design.md` · Plans: `2026-12-02-subscription-plans-design.md`

Figma file: https://www.figma.com/design/hoBu8lkLZ7kClG1wrDoeFZ/Biesci-altop (page **Prototype**, section **Landing**, node `251:971`).
Open a node by appending `?node-id=<id with : replaced by ->`, e.g. `251:972` → `node-id=251-972`.

## Frames and sections

| Section | Desktop 1440 (`251:972`) | Mobile 390 (`251:973`) |
|---|---|---|
| Navbar | `252:978` | `252:991` |
| Hero | `253:1041` | `253:1081` |
| Pixel band | `254:1007` (art `254:1012`) | `254:1897` (art `254:1902`) |
| Features (4 rows) | rows `255:1011`, `255:1072`, `255:1104`, `255:1135` | rows `255:1156`, `255:1217`, `255:1249`, `255:1280` |
| Dark layers section | `256:1007` (illustration `256:1036`) | `256:1070` (illustration `256:1099`) |
| Why different | `257:1009` | `257:1161` |
| Pricing | `257:1031` | `257:1183` |
| Final CTA | `257:1152` | `257:1304` |
| Footer | `257:1313` | `257:1350` |
| Components (Button/Primary, Button/Dark, Button/Outline, Card/Paper) | `252:971` | — |

Section order (both sizes): Navbar, Hero, Pixel band, Features, Layers (the only dark section), Why different, Pricing, Final CTA, Footer.

## Route and behaviour
- Landing lives at `/` **for logged-out visitors only**; logged-in users still get Home (workspace grid) at `/`. Decide by auth state in `src/app/page.tsx`.
- CTAs "Start free" / "Choose Cram" / "Choose Ace" → `/signup`; "Sign in" → `/login`.
- Nav links and "See demo" are in-page anchors: Product → features, How it works / See demo → layers section, Pricing → pricing. No demo asset in v1.
- Pricing is static copy for now, matching the table in the plans spec exactly (Free / Cram Rp29k / Ace Rp59k, Cram = "Most popular"). Swap to the backend `PLANS` config when it is exposed; do not invent other limits.
- Mobile: pricing order is Cram, Free, Ace. Hero shows 2 cards. Layers section stacks text above the illustration.

## Tokens and type
- All colours in the Figma file are bound to the **Color** variables of the Design System Library page. Use the same names/values in code. Note `globals.css` currently has `--bg: #e8f6fb`; the landing uses `bg/page` = white, with `surface/subtle` (`#E8F6FB`) for panels. Don't reuse `--bg` for the page background.
- Palette: brand `#019ACD`, accent `#FFCD2A`, ink `#082634` (`surface/ink`, the dark section), text on plain brand blue is ink, white text only on `brand-deep`.
- Fonts: Instrument Serif (display/headings) and Instrument Sans (body/labels), already in `layout.tsx`. **New:** the hero headline's word "matters" uses **DM Mono** (add via `next/font/google`, `DM_Mono`, weight 400). Text styles used: Display/XL 64/64, Display/L 44/48, Heading/H1 32/36, Heading/H2 24/30, Body/L 18/26, Body/M 14/20, Label/L 16/20, Label/M 14/16, Label/S 11/14.
- Radii/spacing come from the Layout variables (radius sm 8 / md 12 / lg 22 / full; spacing 4,8,16,24,32,48,64).

## Animated SVG: Layers illustration (Deva's Claude builds this)
Source: node `256:1036` (720×760 desktop). Export each named layer group as SVG (Figma → right-click → Copy/Paste as → Copy as SVG) or redraw from the geometry below. **Layer names are the contract:** `Layer/1-Raw files`, `Layer/2-OCR`, `Layer/3-Topics`, `Layer/4-Predictions`, `Layer/Spine (lit)`, `Layer/Spine (dim)`, `Layer/Glow-node` (groups `halo 2`, `halo 1`, `core`), `Guide/left`, `Guide/right`.

Geometry (viewBox `0 0 720 760`):
- Each layer: rhombus 440×220 centred at x=360, y = 150 / 300 / 450 / 600 for layers 1–4. Inner notch rhombus 140×70, same centre. Corner nodes: 14px dots at each side vertex.
- Spine: vertical line at x=360 from y=40 to y=710. Guides: dotted lines (dash 2 5) at x=140 and x=580 from y=150 to y=600.
- Colours: planes fill `brand` `#019ACD`, strokes white; glow node `accent` `#FFCD2A`.
- Static state (what Figma shows, and the reduced-motion state): layer 3 active.

| Part | Idle opacity | Active opacity |
|---|---|---|
| Plane fill (layers 1–4) | .05 / .09 / .12 / .12 | .30 |
| Plane stroke | .95 / .65 / .40 / .40 (layers 1,2,3,4) | .85–1 |
| Notch stroke | same as its plane stroke | 1 |
| Corner nodes | .5 | 1 |
| Spine lit (accent, 1.5px) | .95 | — |
| Spine dim (white, 1px) | .25 | — |
| Glow halos | halo 2 = .10, halo 1 = .22, core = 1 | — |

Animation (loop, 8s total, `prefers-reduced-motion: reduce` → no animation, static state above):
1. The glow node starts above layer 1 (y=40), travels down the spine to the centre of layer 4 (y=600), `ease-in-out`, 6s; then holds 1s; then fades out and restarts (1s).
2. The lit spine segment always runs from y=40 to the node's current y; the dim segment covers the rest.
3. As the node reaches each layer's centre (y=150, 300, 450, 600), that layer becomes active (fill → .30, stroke → .85, corner nodes → 1) over 300ms and returns to idle after the node leaves (400ms ease-out).
4. The matching step in the left list (01 Raw files, 02 OCR, 03 Topics, 04 Predictions) switches to its active style: number in accent, title opacity 1, body .8; inactive steps use .5 / .55 / .5 (number / title / body).
5. Hover on a layer: translateY(-8px), 200ms ease-out; hovering a layer also activates its step.
6. Mobile (illustration scaled 0.45): same motion, labels hidden.

Implementation notes: inline the SVG in a client component; animate with CSS keyframes or `motion` (opacity and transform only; no layout animation). Pause when off-screen (IntersectionObserver).

## Pixel band
Art frame `254:1012` (84×26 cells of 16px = 1344×416 desktop; 38×30 cells of 9px mobile). Cells are rectangles grouped by colour: `Pixels/white`, `Pixels/blue500`, `Pixels/blue200`, `Pixels/blue300`, `Pixels/yellow`. Left third = the scattered paper, middle = dissolving particles, right = ordered question-bank bars. Generate it in code from a seeded grid (same zones) as a `<canvas>` or CSS grid rather than shipping 875 DOM nodes. Optional motion: on first view, particles fade in left→right with a 20ms stagger and the bars slide in from the left; respect reduced motion.

## Hero
Cards are instances of component `Card/Paper` (`253:1035`), rotated −6° / 5° / 4° / −4°, with floating chips ("92%", "Needs review", "Exam in 6 days"). Card content is sample data (generic course/lecturer names). On mobile show only two cards. Optional: a slow 6s float (±6px) per card, reduced-motion safe.

## Out of scope
Real demo video, real plan limits fetched from the backend, auth redirect logic details (Deva decides), dark mode.
