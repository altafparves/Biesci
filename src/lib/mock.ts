import type { Workspace } from "./types";

export const mockWorkspaces: Workspace[] = [
  {
    id: "algo",
    name: "Algorithms and Data Structure",
    fileCount: 12,
    ready: 10,
    needsReview: 1,
    failed: 1,
    context: {
      examType: "Final",
      lecturer: "Dr. Lecturer A",
      date: "2026-11-19",
      daysLeft: 21,
    },
    years: [2021, 2022, 2023, 2024, 2025],
    files: [
      { id: "f1", name: "Final_2025.pdf", year: 2025, meta: "Final · Dr. Lecturer A", status: "done" },
      { id: "f2", name: "Midterm_2025.pdf", year: 2025, meta: "Midterm · Dr. Lecturer A", status: "done" },
      { id: "f3", name: "Final_2024.pdf", year: 2024, meta: "Final · Dr. Lecturer A", status: "needs_review" },
      { id: "f4", name: "Midterm_2024.pdf", year: 2024, meta: "Midterm · Dr. Lecturer B", status: "done" },
      { id: "f5", name: "Final_2023.jpg", year: 2023, meta: "Final · Dr. Lecturer A", status: "failed" },
      { id: "f6", name: "Midterm_2023.pdf", year: 2023, meta: "Midterm · Dr. Lecturer B", status: "done" },
    ],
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
  },
];
