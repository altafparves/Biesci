export type FileStatus = "done" | "needs_review" | "failed";

export interface ExamFile {
  id: string;
  name: string;
  year: number;
  meta: string; // e.g. "Final · Dr. Lecturer A"
  status: FileStatus;
}

export interface ExamContext {
  examType: string;
  lecturer: string;
  date: string; // ISO
  daysLeft: number;
}

export interface TopicRow {
  topic: string;
  appearsEveryYear: boolean;
  counts: Record<number, number>; // year -> question count
}

export interface Workspace {
  id: string;
  name: string;
  fileCount: number;
  ready: number;
  needsReview: number;
  failed: number;
  context: ExamContext;
  files: ExamFile[];
  years: number[];
  topicMap: TopicRow[];
}
