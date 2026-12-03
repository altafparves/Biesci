// Plan data. The backend owns the real PLANS config and serves it at GET /plans.
// FALLBACK_PLANS has the same shape and is used only when the backend cannot be reached.

// true = included, null = locked, text = the limit.
export type PlanValue = string | true | null;
export type PlanId = "free" | "cram" | "ace";

export interface Plan {
  id: PlanId;
  name: string;
  price: string;
  period?: string | null;
  tagline: string;
  popular?: boolean;
  // Display rows for the pricing table, in order.
  features: Record<string, PlanValue>;
  // Machine-readable limits (null = unlimited).
  limits?: Record<string, number | boolean | null>;
}

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1").replace(/\/+$/, "");

export const FALLBACK_PLANS: readonly Plan[] = [
  {
    id: "free",
    name: "Free",
    price: "Rp0",
    tagline: "Try it on one course.",
    features: {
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
    popular: true,
    features: {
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
    features: {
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

// Never throws. The server pages cache it through getPlans() in plansServer.ts.
export async function fetchPlans(): Promise<readonly Plan[]> {
  try {
    const res = await fetch(`${API_BASE}/plans`, { signal: AbortSignal.timeout(4000) });
    if (!res.ok) return FALLBACK_PLANS;
    const plans: Plan[] = await res.json();
    return Array.isArray(plans) && plans.length > 0 ? plans : FALLBACK_PLANS;
  } catch {
    return FALLBACK_PLANS;
  }
}
