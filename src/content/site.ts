// Single source of truth for the About / Manual / Showcase pages.

export const LINKS = {
  frontend: "https://biesci.vercel.app",
  backend: "https://biesci-be.duckdns.org",
  apiDocs: "https://biesci-be.duckdns.org/docs",
  repo: "https://github.com/altafparves/Biesci",
  figma: "https://www.figma.com/design/hoBu8lkLZ7kClG1wrDoeFZ",
  demoZip: "https://biesci.vercel.app/biesci-demo-papers.zip",
};

export const TEAM: { name: string; role: string; focus: string[] }[] = [
  {
    name: "Altaf Parves Shua Ilham",
    role: "Backend & System Architect",
    focus: [
      "Product & UI design direction, repository setup, branching workflow, and system architecture",
      "FastAPI backend, relational data model, workspace isolation, and REST/WebSocket APIs",
      "AI/OCR extraction and topic-tagging pipeline with low-confidence review gate",
      "Insights engine, practice generator, hybrid search, ZIP export, and subscription plans",
      "CI/CD pipeline (GitHub Actions) and cloud infrastructure (Vercel, Supabase, Tencent Lighthouse VPS)",
    ],
  },
  {
    name: "Deva Zukananda",
    role: "Frontend Developer",
    focus: [
      "Figma-to-code: landing page, auth screens and design tokens",
      "3-panel workspace UI (Sources, insight feed, Studio)",
      "Topic Map, Lecturer Dossier, Prediction and Practice Set views",
    ],
  },
];

export const STACK: { layer: string; tech: string }[] = [
  { layer: "Frontend", tech: "Next.js (App Router), React, TypeScript, Tailwind CSS" },
  { layer: "Frontend hosting", tech: "Vercel (preview on every PR, production from main)" },
  { layer: "Backend", tech: "FastAPI (Python), SQLModel, Pydantic" },
  { layer: "Database & Storage", tech: "Supabase (PostgreSQL, Auth, Storage bucket exam-papers with local fallback)" },
  { layer: "AI / OCR", tech: "OpenRouter LLMs with failover, embeddings for hybrid search" },
  { layer: "Backend hosting", tech: "Tencent Lighthouse VPS (Docker, Caddy HTTPS)" },
  { layer: "Quality", tech: "GitHub Actions (lint, typecheck, build, pytest), protected main branch" },
  { layer: "Design", tech: "Figma design system, Instrument Serif and Instrument Sans" },
];

export type FeatureStatus = "done" | "in-progress" | "planned";

// "done" = implemented and covered by a backend test suite file (backend/tests/).
export const FEATURES: { id: string; name: string; status: FeatureStatus; note?: string }[] = [
  { id: "F1", name: "Accounts and per-user workspaces", status: "done", note: "JWT auth, workspace isolation" },
  { id: "F2", name: "Multi-format upload (PDF, JPG, PNG, HEIC)", status: "done", note: "Batch, drag and drop" },
  { id: "F3", name: "OCR question extraction", status: "done" },
  { id: "F4", name: "AI topic tagging with confidence and review", status: "done", note: "Below 75% goes to human review" },
  { id: "F5", name: "Exam Context (lecturer, exam date)", status: "done" },
  { id: "F6", name: "Topic Map heatmap across years", status: "done" },
  { id: "F7", name: "Lecturer Dossier", status: "done" },
  { id: "F8", name: "Ranked Exam Predictions", status: "done" },
  { id: "F9", name: "Style-matched Practice Sets", status: "done", note: "Self-report: Understood / Unsure / Not Yet" },
  { id: "F10", name: "Practice self-report tracking", status: "done", note: "Understood / Unsure / Not Yet per question" },
  { id: "F11", name: "Global hybrid search with filters", status: "done" },
  { id: "F12", name: "Workspace ZIP export and account deletion", status: "done" },
  { id: "P", name: "Subscription plans (Free, Cram, Ace)", status: "done", note: "Server-enforced limits, dummy payment" },
];

export interface DemoAccount {
  plan: "Ace" | "Cram" | "Free";
  email: string;
  password: string;
  state: string;
}

export const DEMO_ACCOUNTS: DemoAccount[] = [
  {
    plan: "Ace",
    email: "altaface@mail.com",
    password: "biesci123",
    state: "Empty workspace. Best for testing the full upload-to-practice flow with no plan limits.",
  },
  {
    plan: "Cram",
    email: "devacram@mail.com",
    password: "biesci123",
    state: "Pre-loaded with 4 Data Engineering exams (2022-2025), Topic Map, Dossier, Predictions, and Practice Set.",
  },
  {
    plan: "Free",
    email: "freeaccount@mail.com",
    password: "biesci123",
    state: "Empty workspace. Best for verifying free-tier limits and upgrade prompts.",
  },
];

export const VIDEO_URL = "https://youtu.be/ef7gvOsCss0";
