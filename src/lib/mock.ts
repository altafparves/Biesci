import type { ExamFile, ExtractedQuestion, QuestionTag, TopicRow, Workspace } from "./types";

const tag = (label: string, value: string, confidence: number, lowConfidence = false): QuestionTag => ({
  label,
  value,
  confidence,
  ...(lowConfidence ? { lowConfidence } : {}),
});

// The low-confidence question of Final_2024.png (F4): the topic tag is only 62% sure.
const dijkstraQuestion: ExtractedQuestion = {
  id: "q-final-2024-4",
  numberLabel: "Question 4",
  text: "Explain how Dijkstra's algorithm finds the shortest path in a weighted graph.",
  tags: {
    course: tag("Course", "Algorithms", 99),
    topic: tag("Topic", "Graph Traversal", 62, true),
    year: tag("Year", "2024", 98),
    lecturer: tag("Lecturer", "Dr. Lecturer B", 91),
    type: tag("Type", "Essay", 95),
  },
  confirmed: false,
};

// Files of the Algorithms workspace. Every year in `years` has at least one file.
const algoFiles: ExamFile[] = [
  { id: "f1", name: "Final_2025.pdf", year: 2025, meta: "Final · Dr. Lecturer A", status: "done" },
  { id: "f2", name: "Midterm_2025.pdf", year: 2025, meta: "Midterm · Dr. Lecturer A", status: "done" },
  {
    id: "f3",
    name: "Final_2024.png",
    year: 2024,
    meta: "Final · Dr. Lecturer B",
    status: "needs_review",
    reviewQuestions: [dijkstraQuestion],
  },
  { id: "f4", name: "Midterm_2024.pdf", year: 2024, meta: "Midterm · Dr. Lecturer B", status: "done" },
  {
    id: "f5",
    name: "Quiz_2023.heic",
    year: 2023,
    meta: "Quiz · Dr. Lecturer A",
    status: "failed",
    errorReason: "Image too blurry",
  },
  { id: "f6", name: "Midterm_2023.pdf", year: 2023, meta: "Midterm · Dr. Lecturer B", status: "done" },
  { id: "f7", name: "Final_2022.pdf", year: 2022, meta: "Final · Dr. Lecturer A", status: "done" },
  { id: "f8", name: "Midterm_2022.pdf", year: 2022, meta: "Midterm · Dr. Lecturer A", status: "done" },
  { id: "f9", name: "Quiz_2022.pdf", year: 2022, meta: "Quiz · Dr. Lecturer B", status: "done" },
  { id: "f10", name: "Final_2021.pdf", year: 2021, meta: "Final · Dr. Lecturer A", status: "done" },
  { id: "f11", name: "Midterm_2021.pdf", year: 2021, meta: "Midterm · Dr. Lecturer A", status: "done" },
  { id: "f12", name: "Quiz_2021.pdf", year: 2021, meta: "Quiz · Dr. Lecturer B", status: "done" },
];

const countStatus = (files: ExamFile[], status: ExamFile["status"]) =>
  files.filter((f) => f.status === status).length;

const SLICE_EXAM_TYPES = ["Final", "Midterm"] as const;
const SLICE_LECTURERS = ["Dr. Lecturer A", "Dr. Lecturer B"];

// Splits each topic's counts over exam type x lecturer so the TopicMap filters have data to work with.
// The split is deterministic and always adds up to the original count.
function withSlices(rows: TopicRow[]): TopicRow[] {
  const combos = SLICE_EXAM_TYPES.flatMap((examType) => SLICE_LECTURERS.map((lecturer) => ({ examType, lecturer })));
  return rows.map((row, rowIndex) => ({
    ...row,
    slices: combos.map(({ examType, lecturer }, k) => ({
      examType,
      lecturer,
      counts: Object.fromEntries(
        Object.entries(row.counts).map(([year, n]) => {
          const extra = (k + rowIndex + Number(year)) % combos.length < n % combos.length ? 1 : 0;
          return [year, Math.floor(n / combos.length) + extra];
        }),
      ),
    })),
  }));
}

// Builds a workspace whose file and status counts always match its file list.
function withFileStats(
  base: Omit<Workspace, "fileCount" | "ready" | "needsReview" | "failed">,
): Workspace {
  return {
    ...base,
    topicMap: withSlices(base.topicMap),
    fileCount: base.files.length,
    ready: countStatus(base.files, "done"),
    needsReview: countStatus(base.files, "needs_review"),
    failed: countStatus(base.files, "failed"),
  };
}

// Smaller workspaces: one finished paper per year, a short topic map, and no generated insights yet.
function simpleWorkspace(opts: {
  id: string;
  name: string;
  questionCount: number;
  lastActivity: string;
  lecturer: string;
  examType: string;
  date: string;
  daysLeft: number;
  years: number[];
  topicMap: TopicRow[];
}): Workspace {
  return withFileStats({
    id: opts.id,
    name: opts.name,
    questionCount: opts.questionCount,
    lastActivity: opts.lastActivity,
    context: {
      examType: opts.examType,
      lecturer: opts.lecturer,
      date: opts.date,
      daysLeft: opts.daysLeft,
    },
    years: opts.years,
    files: opts.years.map((year) => ({
      id: `${opts.id}-${year}`,
      name: `${opts.examType}_${year}.pdf`,
      year,
      meta: `${opts.examType} · ${opts.lecturer}`,
      status: "done" as const,
    })),
    topicMap: opts.topicMap,
    dossiers: [],
    predictions: [],
    practiceSet: [],
  });
}

export const mockWorkspaces: Workspace[] = [
  withFileStats({
    id: "algo",
    name: "Algorithms and Data Structure",
    questionCount: 84,
    lastActivity: "2 hours ago",
    context: {
      examType: "Final",
      lecturer: "Dr. Lecturer A",
      date: "2026-11-19",
      daysLeft: 21,
      syllabus: "Sorting, graph traversal, dynamic programming, greedy, complexity",
    },
    years: [2021, 2022, 2023, 2024, 2025],
    files: algoFiles,
    topicMap: [
      { topic: "Sorting", appearsEveryYear: true, counts: { 2021: 3, 2022: 2, 2023: 4, 2024: 3, 2025: 3 } },
      { topic: "Graph Traversal", appearsEveryYear: true, counts: { 2021: 2, 2022: 3, 2023: 2, 2024: 4, 2025: 3 } },
      { topic: "Dynamic Programming", appearsEveryYear: true, counts: { 2021: 1, 2022: 2, 2023: 3, 2024: 2, 2025: 4 } },
      { topic: "Complexity Analysis", appearsEveryYear: true, counts: { 2021: 2, 2022: 2, 2023: 1, 2024: 2, 2025: 2 } },
      { topic: "Greedy", appearsEveryYear: false, counts: { 2021: 0, 2022: 1, 2023: 2, 2024: 1, 2025: 2 } },
      { topic: "Trees", appearsEveryYear: false, counts: { 2021: 2, 2022: 1, 2023: 2, 2024: 0, 2025: 1 } },
      { topic: "Hashing", appearsEveryYear: false, counts: { 2021: 0, 2022: 1, 2023: 0, 2024: 1, 2025: 1 } },
      { topic: "Network Flow", appearsEveryYear: false, counts: { 2021: 0, 2022: 0, 2023: 0, 2024: 0, 2025: 0 } },
    ],
    dossiers: [
      {
        lecturer: "Dr. Lecturer A",
        yearsDetectedLabel: "5 years detected (2021 to 2025)",
        avgWordCount: 38,
        questionTypes: [
          { type: "Essay", percentage: 45 },
          { type: "Calculation", percentage: 35 },
          { type: "Multiple choice", percentage: 20 },
        ],
        topTopics: ["Sorting", "Graph Traversal", "Dynamic Programming"],
        signatureTopics: ["Sorting", "Graph Traversal", "Dynamic Programming", "Complexity Analysis"],
      },
      {
        lecturer: "Dr. Lecturer B",
        yearsDetectedLabel: "3 years detected (2022 to 2024)",
        avgWordCount: 52,
        questionTypes: [
          { type: "Essay", percentage: 60 },
          { type: "Calculation", percentage: 25 },
          { type: "Multiple choice", percentage: 15 },
        ],
        topTopics: ["Graph Traversal", "Trees", "Greedy"],
        signatureTopics: ["Graph Traversal", "Trees", "Greedy"],
      },
    ],
    predictionTotal: 12,
    predictions: [
      {
        rank: 1,
        question: "Compare the time complexity of merge sort, quick sort and heap sort.",
        topic: "Sorting",
        frequencyLabel: "Appeared in 5 of the last 5 years",
      },
      {
        rank: 2,
        question: "Explain how Dijkstra's algorithm finds the shortest path in a weighted graph.",
        topic: "Graph Traversal",
        frequencyLabel: "Appeared in 4 of the last 5 years",
      },
      {
        rank: 3,
        question: "Solve the 0/1 knapsack problem with dynamic programming and give its recurrence.",
        topic: "Dynamic Programming",
        frequencyLabel: "Appeared in 4 of the last 5 years",
      },
      {
        rank: 4,
        question: "Prove the asymptotic bound of a given recurrence using the master theorem.",
        topic: "Complexity Analysis",
        frequencyLabel: "Appeared in 3 of the last 5 years",
      },
    ],
    practiceSet: [
      {
        id: "p1",
        numberLabel: "Q1",
        prompt: "Which sorting algorithm has the best worst-case time complexity among those below?",
        topic: "Sorting",
        choices: [
          { id: "a", text: "Quick sort" },
          { id: "b", text: "Merge sort", isCorrect: true },
          { id: "c", text: "Insertion sort" },
          { id: "d", text: "Bubble sort" },
        ],
        modelAnswer: "Merge sort: it is O(n log n) in every case, while quick sort degrades to O(n²).",
        rating: "unrated",
      },
      {
        id: "p2",
        numberLabel: "Q2",
        prompt: "Complete the table with the best and worst case running time of each algorithm.",
        topic: "Sorting",
        table: {
          headers: ["Algorithm", "Best case", "Worst case"],
          rows: [
            ["Merge sort", "O(n log n)", "O(n log n)"],
            ["Quick sort", "O(n log n)", "O(n²)"],
            ["Insertion sort", "O(n)", "O(n²)"],
          ],
        },
        modelAnswer: "Merge sort is O(n log n) in both cases, quick sort is O(n log n) best and O(n²) worst, insertion sort is O(n) best and O(n²) worst.",
        rating: "understood",
      },
      {
        id: "p3",
        numberLabel: "Q3",
        prompt: "Explain why BFS finds the shortest path in an unweighted graph.",
        topic: "Graph Traversal",
        modelAnswer: "BFS visits vertices in order of their distance from the source, so the first time it reaches a vertex is along a path with the fewest edges.",
        rating: "unsure",
      },
      {
        id: "p4",
        numberLabel: "Q4",
        prompt: "Which statement about the 0/1 knapsack problem is true?",
        topic: "Dynamic Programming",
        figureLabel: "Question figure",
        choices: [
          { id: "a", text: "A greedy choice by value density is always optimal" },
          { id: "b", text: "It can be solved in O(nW) time with dynamic programming", isCorrect: true },
          { id: "c", text: "It has no overlapping subproblems" },
          { id: "d", text: "It is solvable in O(n) time" },
        ],
        modelAnswer: "Dynamic programming over items and capacity solves it in O(nW) time, where W is the capacity.",
        rating: "not_yet",
      },
      {
        id: "p5",
        numberLabel: "Q5",
        prompt: "Describe two ways a hash table can resolve collisions and compare them.",
        topic: "Hashing",
        modelAnswer: "Chaining stores colliding keys in a list per bucket; open addressing probes for another free slot. Chaining degrades gracefully at high load, open addressing is more cache friendly but needs a lower load factor.",
        rating: "unrated",
      },
      {
        id: "p6",
        numberLabel: "Q6",
        prompt: "Give an example where the greedy choice fails to find the optimal solution.",
        topic: "Greedy",
        modelAnswer: "Coin change with coins {1, 3, 4} and target 6: greedy picks 4+1+1 (three coins) while 3+3 (two coins) is optimal.",
        rating: "unrated",
      },
      {
        id: "p7",
        numberLabel: "Q7",
        prompt: "What is the height of a balanced binary search tree with n nodes?",
        topic: "Trees",
        choices: [
          { id: "a", text: "O(n)" },
          { id: "b", text: "O(log n)", isCorrect: true },
          { id: "c", text: "O(n log n)" },
          { id: "d", text: "O(1)" },
        ],
        modelAnswer: "A balanced tree keeps its height at O(log n), which bounds search, insert and delete.",
        rating: "unrated",
      },
      {
        id: "p8",
        numberLabel: "Q8",
        prompt: "Show that 3n² + 5n is O(n²).",
        topic: "Complexity Analysis",
        modelAnswer: "For n ≥ 1, 5n ≤ 5n², so 3n² + 5n ≤ 8n². Choosing c = 8 and n₀ = 1 satisfies the definition of O(n²).",
        rating: "unrated",
      },
    ],
  }),
  simpleWorkspace({
    id: "db",
    name: "Database Systems",
    questionCount: 62,
    lastActivity: "Yesterday",
    lecturer: "Dr. Lecturer C",
    examType: "Final",
    date: "2026-12-03",
    daysLeft: 35,
    years: [2022, 2023, 2024, 2025],
    topicMap: [
      { topic: "Normalization", appearsEveryYear: true, counts: { 2022: 3, 2023: 2, 2024: 3, 2025: 2 } },
      { topic: "SQL Joins", appearsEveryYear: true, counts: { 2022: 2, 2023: 4, 2024: 3, 2025: 4 } },
      { topic: "Transactions", appearsEveryYear: false, counts: { 2022: 1, 2023: 0, 2024: 2, 2025: 2 } },
    ],
  }),
  simpleWorkspace({
    id: "net",
    name: "Computer Networks",
    questionCount: 47,
    lastActivity: "3 days ago",
    lecturer: "Dr. Lecturer D",
    examType: "Midterm",
    date: "2026-12-10",
    daysLeft: 42,
    years: [2023, 2024, 2025],
    topicMap: [
      { topic: "TCP Congestion Control", appearsEveryYear: true, counts: { 2023: 2, 2024: 3, 2025: 3 } },
      { topic: "Routing", appearsEveryYear: true, counts: { 2023: 3, 2024: 2, 2025: 2 } },
      { topic: "Subnetting", appearsEveryYear: false, counts: { 2023: 0, 2024: 2, 2025: 1 } },
    ],
  }),
  simpleWorkspace({
    id: "linalg",
    name: "Linear Algebra",
    questionCount: 31,
    lastActivity: "1 week ago",
    lecturer: "Dr. Lecturer E",
    examType: "Final",
    date: "2026-12-17",
    daysLeft: 49,
    years: [2024, 2025],
    topicMap: [
      { topic: "Eigenvalues", appearsEveryYear: true, counts: { 2024: 3, 2025: 4 } },
      { topic: "Matrix Decomposition", appearsEveryYear: false, counts: { 2024: 2, 2025: 0 } },
    ],
  }),
  withFileStats({
    id: "untitled",
    name: "Untitled",
    questionCount: 0,
    lastActivity: "Just now",
    context: { examType: "Final", lecturer: "", date: "", daysLeft: 0 },
    years: [],
    files: [],
    topicMap: [],
    dossiers: [],
    predictions: [],
    practiceSet: [],
  }),
];
