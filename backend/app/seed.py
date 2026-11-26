from app.schemas import (
    ExamContext,
    ExamFile,
    ExtractedQuestion,
    LecturerDossier,
    PracticeChoice,
    PracticeQuestion,
    PracticeTable,
    PredictedQuestion,
    QuestionTag,
    QuestionTags,
    QuestionTypeSplit,
    TopicRow,
    TopicSlice,
    Workspace,
)

SLICE_EXAM_TYPES = ("Final", "Midterm")
SLICE_LECTURERS = ("Dr. Lecturer A", "Dr. Lecturer B")


def _with_slices(rows: list[TopicRow]) -> list[TopicRow]:
    combos = [(et, lec) for et in SLICE_EXAM_TYPES for lec in SLICE_LECTURERS]
    enriched: list[TopicRow] = []
    for row_idx, row in enumerate(rows):
        slices: list[TopicSlice] = []
        for k, (exam_type, lecturer) in enumerate(combos):
            counts: dict[int, int] = {}
            for year, n in row.counts.items():
                extra = 1 if (k + row_idx + int(year)) % len(combos) < (n % len(combos)) else 0
                counts[int(year)] = (n // len(combos)) + extra
            slices.append(TopicSlice(exam_type=exam_type, lecturer=lecturer, counts=counts))
        enriched.append(
            TopicRow(
                topic=row.topic,
                appears_every_year=row.appears_every_year,
                counts=row.counts,
                slices=slices,
            )
        )
    return enriched


def _build_workspace(
    *,
    ws_id: str,
    name: str,
    question_count: int,
    last_activity: str,
    context: ExamContext,
    years: list[int],
    files: list[ExamFile],
    topic_map: list[TopicRow],
    dossiers: list[LecturerDossier],
    predictions: list[PredictedQuestion],
    practice_set: list[PracticeQuestion],
    prediction_total: int | None = None,
) -> Workspace:
    return Workspace(
        id=ws_id,
        name=name,
        question_count=question_count,
        last_activity=last_activity,
        file_count=len(files),
        ready=sum(1 for f in files if f.status == "done"),
        needs_review=sum(1 for f in files if f.status == "needs_review"),
        failed=sum(1 for f in files if f.status == "failed"),
        context=context,
        files=files,
        years=years,
        topic_map=_with_slices(topic_map),
        dossiers=dossiers,
        predictions=predictions,
        prediction_total=prediction_total,
        practice_set=practice_set,
    )


def _simple_workspace(
    *,
    ws_id: str,
    name: str,
    question_count: int,
    last_activity: str,
    lecturer: str,
    exam_type: str,
    date: str,
    days_left: int,
    years: list[int],
    topic_map: list[TopicRow],
) -> Workspace:
    files = [
        ExamFile(
            id=f"{ws_id}-{year}",
            name=f"{exam_type}_{year}.pdf",
            year=year,
            meta=f"{exam_type} · {lecturer}",
            status="done",
        )
        for year in years
    ]
    return _build_workspace(
        ws_id=ws_id,
        name=name,
        question_count=question_count,
        last_activity=last_activity,
        context=ExamContext(exam_type=exam_type, lecturer=lecturer, date=date, days_left=days_left),
        years=years,
        files=files,
        topic_map=topic_map,
        dossiers=[],
        predictions=[],
        practice_set=[],
    )


def build_seed_workspaces() -> list[Workspace]:
    """Returns the 5 initial Biesci course workspaces matching src/lib/mock.ts."""
    dijkstra_question = ExtractedQuestion(
        id="q-final-2024-4",
        number_label="Question 4",
        text="Explain how Dijkstra's algorithm finds the shortest path in a weighted graph.",
        tags=QuestionTags(
            course=QuestionTag(label="Course", value="Algorithms", confidence=99),
            topic=QuestionTag(label="Topic", value="Graph Traversal", confidence=62, low_confidence=True),
            year=QuestionTag(label="Year", value="2024", confidence=98),
            lecturer=QuestionTag(label="Lecturer", value="Dr. Lecturer B", confidence=91),
            type=QuestionTag(label="Type", value="Essay", confidence=95),
        ),
        confirmed=False,
    )

    algo_files = [
        ExamFile(id="f1", name="Final_2025.pdf", year=2025, meta="Final · Dr. Lecturer A", status="done"),
        ExamFile(id="f2", name="Midterm_2025.pdf", year=2025, meta="Midterm · Dr. Lecturer A", status="done"),
        ExamFile(
            id="f3",
            name="Final_2024.png",
            year=2024,
            meta="Final · Dr. Lecturer B",
            status="needs_review",
            review_questions=[dijkstra_question],
        ),
        ExamFile(id="f4", name="Midterm_2024.pdf", year=2024, meta="Midterm · Dr. Lecturer B", status="done"),
        ExamFile(
            id="f5",
            name="Quiz_2023.heic",
            year=2023,
            meta="Quiz · Dr. Lecturer A",
            status="failed",
            error_reason="Image too blurry",
        ),
        ExamFile(id="f6", name="Midterm_2023.pdf", year=2023, meta="Midterm · Dr. Lecturer B", status="done"),
        ExamFile(id="f7", name="Final_2022.pdf", year=2022, meta="Final · Dr. Lecturer A", status="done"),
        ExamFile(id="f8", name="Midterm_2022.pdf", year=2022, meta="Midterm · Dr. Lecturer A", status="done"),
        ExamFile(id="f9", name="Quiz_2022.pdf", year=2022, meta="Quiz · Dr. Lecturer B", status="done"),
        ExamFile(id="f10", name="Final_2021.pdf", year=2021, meta="Final · Dr. Lecturer A", status="done"),
        ExamFile(id="f11", name="Midterm_2021.pdf", year=2021, meta="Midterm · Dr. Lecturer A", status="done"),
        ExamFile(id="f12", name="Quiz_2021.pdf", year=2021, meta="Quiz · Dr. Lecturer B", status="done"),
    ]

    algo = _build_workspace(
        ws_id="algo",
        name="Algorithms and Data Structure",
        question_count=84,
        last_activity="2 hours ago",
        context=ExamContext(
            exam_type="Final",
            lecturer="Dr. Lecturer A",
            date="2026-11-19",
            days_left=21,
            syllabus="Sorting, graph traversal, dynamic programming, greedy, complexity",
        ),
        years=[2021, 2022, 2023, 2024, 2025],
        files=algo_files,
        topic_map=[
            TopicRow(topic="Sorting", appears_every_year=True, counts={2021: 3, 2022: 2, 2023: 4, 2024: 3, 2025: 3}),
            TopicRow(topic="Graph Traversal", appears_every_year=True, counts={2021: 2, 2022: 3, 2023: 2, 2024: 4, 2025: 3}),
            TopicRow(topic="Dynamic Programming", appears_every_year=True, counts={2021: 1, 2022: 2, 2023: 3, 2024: 2, 2025: 4}),
            TopicRow(topic="Complexity Analysis", appears_every_year=True, counts={2021: 2, 2022: 2, 2023: 1, 2024: 2, 2025: 2}),
            TopicRow(topic="Greedy", appears_every_year=False, counts={2021: 0, 2022: 1, 2023: 2, 2024: 1, 2025: 2}),
            TopicRow(topic="Trees", appears_every_year=False, counts={2021: 2, 2022: 1, 2023: 2, 2024: 0, 2025: 1}),
            TopicRow(topic="Hashing", appears_every_year=False, counts={2021: 0, 2022: 1, 2023: 0, 2024: 1, 2025: 1}),
            TopicRow(topic="Network Flow", appears_every_year=False, counts={2021: 0, 2022: 0, 2023: 0, 2024: 0, 2025: 0}),
        ],
        dossiers=[
            LecturerDossier(
                lecturer="Dr. Lecturer A",
                years_detected_label="5 years detected (2021 to 2025)",
                avg_word_count=38,
                question_types=[
                    QuestionTypeSplit(type="Essay", percentage=45),
                    QuestionTypeSplit(type="Calculation", percentage=35),
                    QuestionTypeSplit(type="Multiple choice", percentage=20),
                ],
                top_topics=["Sorting", "Graph Traversal", "Dynamic Programming"],
                signature_topics=["Sorting", "Graph Traversal", "Dynamic Programming", "Complexity Analysis"],
            ),
            LecturerDossier(
                lecturer="Dr. Lecturer B",
                years_detected_label="3 years detected (2022 to 2024)",
                avg_word_count=52,
                question_types=[
                    QuestionTypeSplit(type="Essay", percentage=60),
                    QuestionTypeSplit(type="Calculation", percentage=25),
                    QuestionTypeSplit(type="Multiple choice", percentage=15),
                ],
                top_topics=["Graph Traversal", "Trees", "Greedy"],
                signature_topics=["Graph Traversal", "Trees", "Greedy"],
            ),
        ],
        prediction_total=12,
        predictions=[
            PredictedQuestion(
                rank=1,
                question="Compare the time complexity of merge sort, quick sort and heap sort.",
                topic="Sorting",
                frequency_label="Appeared in 5 of the last 5 years",
            ),
            PredictedQuestion(
                rank=2,
                question="Explain how Dijkstra's algorithm finds the shortest path in a weighted graph.",
                topic="Graph Traversal",
                frequency_label="Appeared in 4 of the last 5 years",
            ),
            PredictedQuestion(
                rank=3,
                question="Solve the 0/1 knapsack problem with dynamic programming and give its recurrence.",
                topic="Dynamic Programming",
                frequency_label="Appeared in 4 of the last 5 years",
            ),
            PredictedQuestion(
                rank=4,
                question="Prove the asymptotic bound of a given recurrence using the master theorem.",
                topic="Complexity Analysis",
                frequency_label="Appeared in 3 of the last 5 years",
            ),
        ],
        practice_set=[
            PracticeQuestion(
                id="p1",
                number_label="Q1",
                prompt="Which sorting algorithm has the best worst-case time complexity among those below?",
                topic="Sorting",
                choices=[
                    PracticeChoice(id="a", text="Quick sort"),
                    PracticeChoice(id="b", text="Merge sort", is_correct=True),
                    PracticeChoice(id="c", text="Insertion sort"),
                    PracticeChoice(id="d", text="Bubble sort"),
                ],
                model_answer="Merge sort: it is O(n log n) in every case, while quick sort degrades to O(n²).",
                rating="unrated",
            ),
            PracticeQuestion(
                id="p2",
                number_label="Q2",
                prompt="Complete the table with the best and worst case running time of each algorithm.",
                topic="Sorting",
                table=PracticeTable(
                    headers=["Algorithm", "Best case", "Worst case"],
                    rows=[
                        ["Merge sort", "O(n log n)", "O(n log n)"],
                        ["Quick sort", "O(n log n)", "O(n²)"],
                        ["Insertion sort", "O(n)", "O(n²)"],
                    ],
                ),
                model_answer="Merge sort is O(n log n) in both cases, quick sort is O(n log n) best and O(n²) worst, insertion sort is O(n) best and O(n²) worst.",
                rating="understood",
            ),
            PracticeQuestion(
                id="p3",
                number_label="Q3",
                prompt="Explain why BFS finds the shortest path in an unweighted graph.",
                topic="Graph Traversal",
                model_answer="BFS visits vertices in order of their distance from the source, so the first time it reaches a vertex is along a path with the fewest edges.",
                rating="unsure",
            ),
            PracticeQuestion(
                id="p4",
                number_label="Q4",
                prompt="Which statement about the 0/1 knapsack problem is true?",
                topic="Dynamic Programming",
                figure_label="Question figure",
                choices=[
                    PracticeChoice(id="a", text="A greedy choice by value density is always optimal"),
                    PracticeChoice(id="b", text="It can be solved in O(nW) time with dynamic programming", is_correct=True),
                    PracticeChoice(id="c", text="It has no overlapping subproblems"),
                    PracticeChoice(id="d", text="It is solvable in O(n) time"),
                ],
                model_answer="Dynamic programming over items and capacity solves it in O(nW) time, where W is the capacity.",
                rating="not_yet",
            ),
            PracticeQuestion(
                id="p5",
                number_label="Q5",
                prompt="Describe two ways a hash table can resolve collisions and compare them.",
                topic="Hashing",
                model_answer="Chaining stores colliding keys in a list per bucket; open addressing probes for another free slot. Chaining degrades gracefully at high load, open addressing is more cache friendly but needs a lower load factor.",
                rating="unrated",
            ),
            PracticeQuestion(
                id="p6",
                number_label="Q6",
                prompt="Give an example where the greedy choice fails to find the optimal solution.",
                topic="Greedy",
                model_answer="Coin change with coins {1, 3, 4} and target 6: greedy picks 4+1+1 (three coins) while 3+3 (two coins) is optimal.",
                rating="unrated",
            ),
            PracticeQuestion(
                id="p7",
                number_label="Q7",
                prompt="What is the height of a balanced binary search tree with n nodes?",
                topic="Trees",
                choices=[
                    PracticeChoice(id="a", text="O(n)"),
                    PracticeChoice(id="b", text="O(log n)", is_correct=True),
                    PracticeChoice(id="c", text="O(n log n)"),
                    PracticeChoice(id="d", text="O(1)"),
                ],
                model_answer="A balanced tree keeps its height at O(log n), which bounds search, insert and delete.",
                rating="unrated",
            ),
            PracticeQuestion(
                id="p8",
                number_label="Q8",
                prompt="Show that 3n² + 5n is O(n²).",
                topic="Complexity Analysis",
                model_answer="For n ≥ 1, 5n ≤ 5n², so 3n² + 5n ≤ 8n². Choosing c = 8 and n₀ = 1 satisfies the definition of O(n²).",
                rating="unrated",
            ),
        ],
    )

    db_ws = _simple_workspace(
        ws_id="db",
        name="Database Systems",
        question_count=62,
        last_activity="Yesterday",
        lecturer="Dr. Lecturer C",
        exam_type="Final",
        date="2026-12-03",
        days_left=35,
        years=[2022, 2023, 2024, 2025],
        topic_map=[
            TopicRow(topic="Normalization", appears_every_year=True, counts={2022: 3, 2023: 2, 2024: 3, 2025: 2}),
            TopicRow(topic="SQL Joins", appears_every_year=True, counts={2022: 2, 2023: 4, 2024: 3, 2025: 4}),
            TopicRow(topic="Transactions", appears_every_year=False, counts={2022: 1, 2023: 0, 2024: 2, 2025: 2}),
        ],
    )

    net_ws = _simple_workspace(
        ws_id="net",
        name="Computer Networks",
        question_count=47,
        last_activity="3 days ago",
        lecturer="Dr. Lecturer D",
        exam_type="Midterm",
        date="2026-12-10",
        days_left=42,
        years=[2023, 2024, 2025],
        topic_map=[
            TopicRow(topic="TCP Congestion Control", appears_every_year=True, counts={2023: 2, 2024: 3, 2025: 3}),
            TopicRow(topic="Routing", appears_every_year=True, counts={2023: 3, 2024: 2, 2025: 2}),
            TopicRow(topic="Subnetting", appears_every_year=False, counts={2023: 0, 2024: 2, 2025: 1}),
        ],
    )

    linalg_ws = _simple_workspace(
        ws_id="linalg",
        name="Linear Algebra",
        question_count=31,
        last_activity="1 week ago",
        lecturer="Dr. Lecturer E",
        exam_type="Final",
        date="2026-12-17",
        days_left=49,
        years=[2024, 2025],
        topic_map=[
            TopicRow(topic="Eigenvalues", appears_every_year=True, counts={2024: 3, 2025: 4}),
            TopicRow(topic="Matrix Decomposition", appears_every_year=False, counts={2024: 2, 2025: 0}),
        ],
    )

    untitled_ws = _build_workspace(
        ws_id="untitled",
        name="Untitled",
        question_count=0,
        last_activity="Just now",
        context=ExamContext(exam_type="Final", lecturer="", date="", days_left=0),
        years=[],
        files=[],
        topic_map=[],
        dossiers=[],
        predictions=[],
        practice_set=[],
    )

    return [algo, db_ws, net_ws, linalg_ws, untitled_ws]
