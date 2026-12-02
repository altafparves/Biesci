# Subscription Plans & Business Model — Design

Date: 2026-12-02 · Status: Approved (Altaf)

## Intent
Lecturer feedback: (1) differentiate Biesci from Google NotebookLM, (2) provide a business model and subscription plans. Plans must be real in the product, not only decoration on the landing page.

## Goals
- Define 3 plans with plan-based entitlements (limits/feature gates), enforced server-side.
- Dummy payment gateway: checkout flips the user's plan, no real money.
- Pricing section on the landing page + `/pricing` page, both reading from one shared plan config.
- Differentiation: gate the exam-specific outputs NotebookLM lacks (Exam Prediction, Lecturer Dossier, cross-year Topic Map) as paid hooks.

## Non-goals
- Real payment processing, invoices, renewals, proration.
- RBAC. Roles (admin/member) are a different concern; this is plan entitlements.

## Approaches considered
1. **Landing-only pricing** — cheapest, but reads as decoration; does not satisfy "buat model bisnis".
2. **Plan entitlements + dummy checkout (chosen)** — `plan` on user, one `PLANS` config, limit checks on upload/workspace/generators, upgrade prompts.
3. **Full billing (real gateway, webhooks)** — out of scope for course project.

## Plans (placeholder numbers, tunable)

| | **Free** | **Cram** (Rp29k/mo) | **Ace** (Rp59k/mo) |
|---|---|---|---|
| Workspaces | 2 | 6 | Unlimited |
| Files per workspace | 5 | 30 | Unlimited |
| OCR + AI tagging | Yes | Yes | Yes |
| Topic Map | 1 year | Cross-year | Cross-year |
| Lecturer Dossier | Locked | Yes | Yes |
| Exam Prediction | Locked | 1 per workspace | Unlimited |
| Practice Sets | 3/mo | 30/mo | Unlimited |
| ZIP export | No | Yes | Yes |
| Priority processing | No | No | Yes |

Cram is highlighted as "Most popular" on the pricing page.

## Build outline
1. Backend: `plan` field on user; `PLANS` config (limits); entitlement checks on upload, workspace create, and generators; blocked actions return an upgrade-required error.
2. Dummy checkout endpoint that sets the user's plan.
3. Frontend: `/pricing`, landing pricing section, upgrade prompts on locked features.

## Left to the builder
Exact error shape for upgrade-required, monthly usage counter storage/reset, and whether the plan config is shared via API or duplicated in the frontend.
