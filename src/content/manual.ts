// The manual. Rendered by /manual; the submission PDF is made by printing that page.

export const MANUAL: { id: string; title: string; body: string[]; tip?: string }[] = [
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
  },
  {
    id: "review",
    title: "Review low-confidence topic tags",
    body: [
      "Every question gets an AI topic tag with a confidence score. When the confidence is low, the question shows a notice: Low confidence tag. Confirm before saving.",
      "Pick the right topic, then choose Save tag or Confirm tags. Only you decide the final tag.",
    ],
  },
  {
    id: "context",
    title: "Add the exam context",
    body: [
      "In the Sources panel, fill in the Exam context form: the lecturer and the exam date, then choose Save context. The Studio panel also offers a shortcut after your first upload.",
      "The lecturer sets whose style the predictions and practice questions follow. The exam date drives the countdown.",
    ],
  },
  {
    id: "insights",
    title: "Read the insights",
    body: [
      "The centre panel shows the insight cards: Topic map (questions per topic, by year), Lecturer dossier (testing style and signature topics) and Exam prediction (ranked likely topics).",
      "In the Studio panel on the right, use the Generate buttons to refresh any insight after you add more papers.",
    ],
  },
  {
    id: "practice",
    title: "Generate and answer a practice set",
    body: [
      "In Studio, choose the number of questions and optionally select topics, then choose the Generate button (it reads, for example, Generate 5 questions).",
      "Open the practice set in the centre panel. Write your answer first, then choose Show answer to see the model answer. Rate yourself as Understood, Unsure or Not Yet so you can track what to revisit.",
    ],
    tip: "The model answer stays hidden until you reveal it.",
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
