// Plan data for the landing page only, copied from
// docs/superpowers/specs/2026-12-02-subscription-plans-design.md.
// The backend owns the real PLANS config; replace this with that source once it is exposed.

// true = included, null = locked, text = the limit.
export type PlanValue = string | true | null;

export interface Plan {
  id: "free" | "cram" | "ace";
  name: string;
  price: string;
  period?: string;
  tagline: string;
  cta: string;
  popular?: boolean;
  limits: Record<PlanFeature, PlanValue>;
}

export const PLAN_FEATURES = [
  "Workspaces",
  "Files per workspace",
  "OCR + AI tagging",
  "Topic Map",
  "Lecturer Dossier",
  "Exam Prediction",
  "Practice Sets",
  "ZIP export",
  "Priority processing",
] as const;

export type PlanFeature = (typeof PLAN_FEATURES)[number];

export const PLANS: readonly Plan[] = [
  {
    id: "free",
    name: "Free",
    price: "Rp0",
    tagline: "Try it on one course.",
    cta: "Start free",
    limits: {
      Workspaces: "2",
      "Files per workspace": "5",
      "OCR + AI tagging": true,
      "Topic Map": "1 year",
      "Lecturer Dossier": null,
      "Exam Prediction": null,
      "Practice Sets": "3 / month",
      "ZIP export": null,
      "Priority processing": null,
    },
  },
  {
    id: "cram",
    name: "Cram",
    price: "Rp29k",
    period: "/ month",
    tagline: "For the weeks before exams.",
    cta: "Choose Cram",
    popular: true,
    limits: {
      Workspaces: "6",
      "Files per workspace": "30",
      "OCR + AI tagging": true,
      "Topic Map": "Cross-year",
      "Lecturer Dossier": true,
      "Exam Prediction": "1 per workspace",
      "Practice Sets": "30 / month",
      "ZIP export": true,
      "Priority processing": null,
    },
  },
  {
    id: "ace",
    name: "Ace",
    price: "Rp59k",
    period: "/ month",
    tagline: "For every course, all semester.",
    cta: "Choose Ace",
    limits: {
      Workspaces: "Unlimited",
      "Files per workspace": "Unlimited",
      "OCR + AI tagging": true,
      "Topic Map": "Cross-year",
      "Lecturer Dossier": true,
      "Exam Prediction": "Unlimited",
      "Practice Sets": "Unlimited",
      "ZIP export": true,
      "Priority processing": true,
    },
  },
];
