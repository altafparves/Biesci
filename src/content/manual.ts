// The manual. Rendered by /manual; the submission PDF is made by printing that page.

export type SpotlightKey = "upload" | "review" | "context" | "insights" | "practice";

export interface ManualSpotlightData {
  key: SpotlightKey;
  /** Optional path under /public once a cropped screenshot is ready. */
  src?: string;
  alt: string;
  caption: string;
  badge: string;
  annotations: string[];
}

export interface ManualStep {
  id: string;
  title: string;
  body: string[];
  tip?: string;
  tipLabel?: string;
  spotlight?: ManualSpotlightData;
}

export const QUICK_START_PHASES: { phase: string; title: string; description: string }[] = [
  {
    phase: "Phase 1",
    title: "Setup",
    description: "Create a course workspace & upload past exam PDFs or images.",
  },
  {
    phase: "Phase 2",
    title: "Calibrate",
    description: "Confirm low-confidence topic tags & set the lecturer and exam date.",
  },
  {
    phase: "Phase 3",
    title: "Practice",
    description: "Review the Topic Map & generate targeted practice sets.",
  },
];

export const WORKSPACE_PANELS: { side: string; name: string; summary: string; tint: string }[] = [
  {
    side: "Left",
    name: "Sources panel",
    summary: "Upload past papers, review low-confidence tags, and fill in your exam context.",
    tint: "bg-bg text-brand-deep",
  },
  {
    side: "Center",
    name: "Insights panel",
    summary: "Explore the Topic Map, Lecturer Dossier, Exam Prediction, and Practice Sets.",
    tint: "bg-warn-bg text-[#8a6d00]",
  },
  {
    side: "Right",
    name: "Studio panel",
    summary: "Generate or refresh insights on demand and configure custom practice sets.",
    tint: "bg-success-bg text-[#1f7a46]",
  },
];

export const MANUAL: ManualStep[] = [
  {
    id: "account",
    title: "Create an account and log in",
    body: [
      "Open the website and choose Start free (or Sign up). Enter your details and submit the form.",
      "Next time, choose Sign in (the form is titled Login). After logging in you land on your Home page with all your workspaces.",
    ],
  },
  {
    id: "workspace",
    title: "Create a workspace for one course",
    body: [
      "On Home, choose New workspace, type the course name (for example Data Engineering) and choose Create workspace.",
      "A workspace keeps the papers, questions and insights of a single course, separate from your other courses.",
    ],
    tip: "The Free plan limits how many workspaces you can create. See Pricing for the current limits.",
  },
  {
    id: "upload",
    title: "Upload past exam papers",
    body: [
      "Open the workspace. In the Sources panel on the left, drag and drop your files onto the dropzone, or choose Browse files. PDF, JPG, PNG and HEIC are supported, and you can add several files at once.",
      "Biesci reads each file (OCR) and extracts the questions. Files are grouped by year. Wait until the upload shows as complete.",
    ],
    tipLabel: "Pro tip",
    tip: "Upload at least 2–3 years of past papers from the same lecturer to get sharper Topic Maps and Exam Predictions.",
    spotlight: {
      key: "upload",
      src: "/manual/step-3-upload.png",
      alt: "Sources panel dropzone showing supported file badges PDF, JPG, PNG, and HEIC with uploaded papers grouped by year",
      caption: "Sources panel dropzone supporting PDF, JPG, PNG, and HEIC files.",
      badge: "Step 3 · Upload",
      annotations: ["Supported: PDF, JPG, PNG, HEIC", "Auto-grouped by year"],
    },
  },
  {
    id: "review",
    title: "Review low-confidence topic tags",
    body: [
      "Every question gets an AI topic tag with a confidence score. When the confidence is low, the question shows a notice: Low confidence tag. Confirm before saving.",
      "Pick the right topic, then choose Save tag or Confirm tags. Only you decide the final tag.",
    ],
    spotlight: {
      key: "review",
      alt: "Low-confidence tag review card showing the warning badge Low confidence tag. Confirm before saving. and the Confirm tags button",
      caption: "Confirm or edit any topic flagged with low AI confidence before it shapes your insights.",
      badge: "Step 4 · Tag review",
      annotations: ["Low-confidence warning badge", "Confirm tags action"],
    },
  },
  {
    id: "context",
    title: "Add the exam context",
    body: [
      "In the Sources panel, fill in the Exam context form: the lecturer and the exam date, then choose Save context. The Studio panel also offers a shortcut after your first upload.",
      "The lecturer sets whose style the predictions and practice questions follow. The exam date drives the countdown.",
    ],
    tipLabel: "Pro tip",
    tip: "After saving your context, the Save button disables itself automatically until you make another edit—no duplicate requests.",
    spotlight: {
      key: "context",
      src: "/manual/step-5-context.png",
      alt: "Exam context form with Exam type, Lecturer, Exam date, and Syllabus fields and a Saved button",
      caption: "Set your exam type, lecturer, exam date, and syllabus in the Sources panel.",
      badge: "Step 5 · Exam context",
      annotations: ["Lecturer & exam date", "Auto-disables when saved"],
    },
  },
  {
    id: "insights",
    title: "Read the insights",
    body: [
      "The centre panel shows the insight cards: Topic map (questions per topic, by year), Lecturer dossier (testing style and signature topics) and Exam prediction (ranked likely topics).",
      "In the Studio panel on the right, use the Generate buttons to refresh any insight after you add more papers. Each card also has a Hide / Show button so you can focus on one section at a time.",
    ],
    spotlight: {
      key: "insights",
      alt: "Center insights panel showcasing Topic map, Lecturer dossier, and Exam prediction cards",
      caption: "All three insight cards live in the center panel and can be collapsed individually.",
      badge: "Step 6 · Insights",
      annotations: ["Topic map", "Lecturer dossier", "Exam prediction"],
    },
  },
  {
    id: "practice",
    title: "Generate and answer a practice set",
    body: [
      "In Studio, choose the number of questions and optionally select topics, then choose the Generate button (it reads, for example, Generate 5 questions).",
      "Open the practice set in the centre panel. Write your answer first, then choose Show answer to see the model answer. Rate yourself as Understood, Unsure or Not Yet so you can track what to revisit.",
    ],
    tip: "The model answer stays hidden until you reveal it.",
    spotlight: {
      key: "practice",
      src: "/manual/step-7-practice.png",
      alt: "Studio Practice set generator card with number of questions control, topic chips, and Generate 10 questions button",
      caption: "Configure question count and topics in Studio, then click Generate to build your practice set.",
      badge: "Step 7 · Practice set",
      annotations: ["Generate X questions", "Topic filters"],
    },
  },
  {
    id: "search",
    title: "Search across all courses",
    body: [
      "On Home, use the search bar to search questions and insights in all your workspaces. Use the filters to narrow the results.",
    ],
  },
  {
    id: "settings",
    title: "Settings, export and plans",
    body: [
      "Open Settings from your avatar menu to edit your profile, export a workspace as a ZIP (your questions plus the original files), or delete your account and data.",
      "The Pricing page lists the Free, Cram and Ace plans and what each one includes.",
    ],
  },
];

export interface ManualFaqItem {
  id: string;
  question: string;
  answer: string;
  link?: { href: string; label: string };
}

export const MANUAL_FAQS: ManualFaqItem[] = [
  {
    id: "ocr-messy",
    question: "Why are some OCR-extracted questions messy or split?",
    answer:
      "Skewed photos, shadows, low resolution, or multi-column exam layouts can cause OCR to merge or split lines. Use clear, well-lit scans or native PDFs whenever possible, and check any flagged questions in Step 4 (Review low-confidence topic tags) to fix or confirm their topic before generating insights.",
  },
  {
    id: "file-formats",
    question: "What file formats work best?",
    answer:
      "Native text-based PDFs give the cleanest and fastest question extraction. High-contrast scans and flat phone photos in JPG, PNG, or HEIC also work well—avoid tilted angles, dark corners, or cropped margins so question numbers and math notation stay legible.",
  },
  {
    id: "free-limits",
    question: "How many workspaces and papers can I upload on the Free plan?",
    answer:
      "Plan limits are managed centrally and can change over time. Check the Pricing page for the latest workspace, upload, and practice set allowances across Free, Cram, and Ace plans.",
    link: { href: "/pricing", label: "View plans on Pricing" },
  },
];
