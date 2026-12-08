export type FileStatus = "processing" | "done" | "needs_review" | "failed";

// F4: one metadata tag on an extracted question, with the model's confidence (0-100).
export interface QuestionTag {
  label: string; // e.g. "Topic"
  value: string; // e.g. "Graph Traversal"
  confidence: number;
  lowConfidence?: boolean; // shown with a warning badge until the user confirms it
}

export interface ExtractedQuestion {
  id: string;
  numberLabel: string; // e.g. "Question 4"
  text: string;
  tags: {
    course: QuestionTag;
    topic: QuestionTag;
    year: QuestionTag;
    lecturer: QuestionTag;
    type: QuestionTag;
  };
  confirmed: boolean;
}

export interface ExamFile {
  id: string;
  name: string;
  year: number;
  meta: string; // e.g. "Final · Dr. Lecturer A"
  status: FileStatus;
  errorReason?: string; // set when status is "failed", e.g. "Image too blurry"
  reviewQuestions?: ExtractedQuestion[]; // set when status is "needs_review"
}

export interface ExamContext {
  examType: string;
  lecturer: string;
  date: string; // ISO
  daysLeft: number;
  syllabus?: string;
}

// The questions of one topic that came from one exam type and one lecturer (used by the F6 filters).
export interface TopicSlice {
  examType: "Final" | "Midterm" | "Quiz";
  lecturer: string;
  counts: Record<number, number>;
}

export interface TopicRow {
  topic: string;
  appearsEveryYear: boolean;
  counts: Record<number, number>; // year -> question count, all exam types and lecturers
  slices?: TopicSlice[]; // the same counts split by exam type and lecturer; they add up to `counts`
}

// F7: testing-style profile of one lecturer.
export interface LecturerDossier {
  lecturer: string;
  yearsDetectedLabel: string; // e.g. "5 years detected (2021 to 2025)"
  avgWordCount: number;
  questionTypes: { type: "Essay" | "Calculation" | "Multiple choice"; percentage: number }[];
  topTopics: string[];
  signatureTopics: string[];
}

// F8: one ranked predicted exam question.
export interface PredictedQuestion {
  rank: number;
  question: string;
  topic: string;
  frequencyLabel: string; // e.g. "Appeared in 4 of the last 5 years"
}

// F10: how well the student says they know a practice question.
export type SelfReportRating = "understood" | "unsure" | "not_yet" | "unrated";

export interface PracticeQuestion {
  id: string;
  numberLabel: string; // e.g. "Q1"
  prompt: string;
  topic: string;
  figureLabel?: string;
  table?: { headers: string[]; rows: string[][] };
  choices?: { id: string; text: string; isCorrect?: boolean }[];
  modelAnswer: string;
  rating: SelfReportRating;
}

export interface Workspace {
  id: string;
  name: string;
  questionCount: number;
  lastActivity: string; // e.g. "2 hours ago"
  fileCount: number;
  ready: number;
  needsReview: number;
  failed: number;
  context: ExamContext;
  files: ExamFile[];
  years: number[];
  topicMap: TopicRow[];
  dossiers: LecturerDossier[];
  predictions: PredictedQuestion[];
  predictionTotal?: number; // how many predictions exist in total; `predictions` holds only the top ones
  practiceSet: PracticeQuestion[];
}

// F11: one hit of the global search across all workspaces.
export interface SearchResult {
  workspaceId: string;
  workspaceName: string;
  kind: "question" | "insight";
  text: string;
  topic?: string;
  year?: number;
  lecturer?: string;
}

export interface UserProfile {
  name: string;
  email: string;
  program: string;
  plan: string;
}
