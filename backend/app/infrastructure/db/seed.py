from datetime import datetime, timedelta, timezone
from sqlmodel import Session, select
from app.config import get_settings
from app.services.plans import normalize_plan
from app.infrastructure.db.models import (
    ExamContextModel,
    LecturerDossierModel,
    PracticeItemModel,
    PracticeSetModel,
    PredictedQuestionModel,
    QuestionModel,
    QuestionTagModel,
    SourceFileModel,
    TopicStatModel,
    UserModel,
    WorkspaceModel,
)

SLICE_EXAM_TYPES = ("Final", "Midterm")
SLICE_LECTURERS = ("Dr. Lecturer A", "Dr. Lecturer B")


def compute_deterministic_slices(topic_rows: list[dict]) -> list[dict]:
    """Deterministically splits each topic's counts across examType x lecturer (matching src/lib/mock.ts)."""
    combos = [
        {"examType": et, "lecturer": lec}
        for et in SLICE_EXAM_TYPES
        for lec in SLICE_LECTURERS
    ]
    result = []
    for row_index, row in enumerate(topic_rows):
        slices = []
        for k, combo in enumerate(combos):
            slice_counts: dict[str, int] = {}
            for year_str, n in row["counts"].items():
                year_num = int(year_str)
                extra = (
                    1
                    if (k + row_index + year_num) % len(combos) < (n % len(combos))
                    else 0
                )
                slice_counts[str(year_num)] = (n // len(combos)) + extra
            slices.append(
                {
                    "examType": combo["examType"],
                    "lecturer": combo["lecturer"],
                    "counts": slice_counts,
                }
            )
        result.append({**row, "slices": slices})
    return result


def _seed_question_with_tags(
    session: Session,
    *,
    q_id: str,
    workspace_id: str,
    source_file_id: str,
    question_number: int,
    number_label: str,
    text: str,
    confirmed: bool,
    tags: dict[str, tuple[str, str, int, bool]],
    embedding: list[float] | None = None,
) -> None:
    session.add(
        QuestionModel(
            id=q_id,
            workspace_id=workspace_id,
            source_file_id=source_file_id,
            question_number=question_number,
            number_label=number_label,
            text=text,
            confirmed=confirmed,
            embedding=embedding,
        )
    )
    session.flush()
    for tag_key, (label, val, conf, low_conf) in tags.items():
        session.add(
            QuestionTagModel(
                question_id=q_id,
                tag_key=tag_key,
                label=label,
                value=val,
                confidence=conf,
                low_confidence=low_conf,
                confirmed=not low_conf and confirmed,
            )
        )


def seed_initial_data(session: Session) -> None:
    """Idempotently seeds the demo user and the 5 Figma courses into the 11 relational tables."""
    existing = session.exec(select(WorkspaceModel)).first()
    if existing is not None:
        return

    now = datetime.now(timezone.utc)

    from app.services.auth_service import hash_password

    demo_user = UserModel(
        id="user-deva-demo",
        email="altaface@mail.com",
        password_hash=hash_password("biesci123"),
        full_name="Altaf Ace",
        institution="DTETI UGM",
        plan="ace",
    )
    session.add(demo_user)
    session.flush()

    # 1. ALGORITHMS AND DATA STRUCTURE ("algo")
    session.add(
        WorkspaceModel(
            id="algo",
            user_id=demo_user.id,
            name="Algorithms and Data Structure",
            question_count_override=84,
            prediction_total=12,
            last_activity_at=now - timedelta(hours=2),
            last_activity_label="2 hours ago",
        )
    )
    session.flush()
    session.add(
        ExamContextModel(
            workspace_id="algo",
            exam_type="Final",
            lecturer="Dr. Lecturer A",
            exam_date="2026-11-19",
            days_left=21,
            syllabus="Sorting, graph traversal, dynamic programming, greedy, complexity",
        )
    )

    algo_files = [
        ("f1", "Final_2025.pdf", 2025, "Final", "Dr. Lecturer A", "Final · Dr. Lecturer A", "done", None),
        ("f2", "Midterm_2025.pdf", 2025, "Midterm", "Dr. Lecturer A", "Midterm · Dr. Lecturer A", "done", None),
        ("f3", "Final_2024.png", 2024, "Final", "Dr. Lecturer B", "Final · Dr. Lecturer B", "needs_review", None),
        ("f4", "Midterm_2024.pdf", 2024, "Midterm", "Dr. Lecturer B", "Midterm · Dr. Lecturer B", "done", None),
        ("f5", "Quiz_2023.heic", 2023, "Quiz", "Dr. Lecturer A", "Quiz · Dr. Lecturer A", "failed", "Image too blurry"),
        ("f6", "Midterm_2023.pdf", 2023, "Midterm", "Dr. Lecturer B", "Midterm · Dr. Lecturer B", "done", None),
        ("f7", "Final_2022.pdf", 2022, "Final", "Dr. Lecturer A", "Final · Dr. Lecturer A", "done", None),
        ("f8", "Midterm_2022.pdf", 2022, "Midterm", "Dr. Lecturer A", "Midterm · Dr. Lecturer A", "done", None),
        ("f9", "Quiz_2022.pdf", 2022, "Quiz", "Dr. Lecturer B", "Quiz · Dr. Lecturer B", "done", None),
        ("f10", "Final_2021.pdf", 2021, "Final", "Dr. Lecturer A", "Final · Dr. Lecturer A", "done", None),
        ("f11", "Midterm_2021.pdf", 2021, "Midterm", "Dr. Lecturer A", "Midterm · Dr. Lecturer A", "done", None),
        ("f12", "Quiz_2021.pdf", 2021, "Quiz", "Dr. Lecturer B", "Quiz · Dr. Lecturer B", "done", None),
    ]
    for fid, fname, yr, etype, lec, meta, st, err in algo_files:
        session.add(
            SourceFileModel(
                id=fid,
                workspace_id="algo",
                name=fname,
                mime_type="image/png" if fname.endswith(".png") else ("image/heic" if fname.endswith(".heic") else "application/pdf"),
                year=yr,
                exam_type=etype,
                lecturer=lec,
                meta=meta,
                status=st,
                error_reason=err,
            )
        )
    session.flush()

    # Low-confidence Question 4 on Final_2024.png (f3)
    _seed_question_with_tags(
        session,
        q_id="q-final-2024-4",
        workspace_id="algo",
        source_file_id="f3",
        question_number=4,
        number_label="Question 4",
        text="Explain how Dijkstra's algorithm finds the shortest path in a weighted graph.",
        confirmed=False,
        tags={
            "course": ("Course", "Algorithms", 99, False),
            "topic": ("Topic", "Graph Traversal", 62, True),
            "year": ("Year", "2024", 98, False),
            "lecturer": ("Lecturer", "Dr. Lecturer B", 91, False),
            "type": ("Type", "Essay", 95, False),
        },
    )

    # Confirmed historical questions for search & corpus queries
    _seed_question_with_tags(
        session,
        q_id="q-final-2025-1",
        workspace_id="algo",
        source_file_id="f1",
        question_number=1,
        number_label="Question 1",
        text="Compare the time complexity and space overhead of Merge Sort, Quick Sort, and Heap Sort.",
        confirmed=True,
        tags={
            "course": ("Course", "Algorithms", 99, False),
            "topic": ("Topic", "Sorting", 96, False),
            "year": ("Year", "2025", 99, False),
            "lecturer": ("Lecturer", "Dr. Lecturer A", 94, False),
            "type": ("Type", "Essay", 93, False),
        },
    )
    _seed_question_with_tags(
        session,
        q_id="q-midterm-2025-2",
        workspace_id="algo",
        source_file_id="f2",
        question_number=2,
        number_label="Question 2",
        text="Derive the dynamic programming recurrence for the 0/1 Knapsack problem and analyze its pseudo-polynomial complexity.",
        confirmed=True,
        tags={
            "course": ("Course", "Algorithms", 99, False),
            "topic": ("Topic", "Dynamic Programming", 95, False),
            "year": ("Year", "2025", 99, False),
            "lecturer": ("Lecturer", "Dr. Lecturer A", 92, False),
            "type": ("Type", "Calculation", 90, False),
        },
    )

    algo_topics = compute_deterministic_slices(
        [
            {"topic": "Sorting", "appearsEveryYear": True, "counts": {"2021": 3, "2022": 2, "2023": 4, "2024": 3, "2025": 3}},
            {"topic": "Graph Traversal", "appearsEveryYear": True, "counts": {"2021": 2, "2022": 3, "2023": 2, "2024": 4, "2025": 3}},
            {"topic": "Dynamic Programming", "appearsEveryYear": True, "counts": {"2021": 1, "2022": 2, "2023": 3, "2024": 2, "2025": 4}},
            {"topic": "Complexity Analysis", "appearsEveryYear": True, "counts": {"2021": 2, "2022": 2, "2023": 1, "2024": 2, "2025": 2}},
            {"topic": "Greedy", "appearsEveryYear": False, "counts": {"2021": 0, "2022": 1, "2023": 2, "2024": 1, "2025": 2}},
            {"topic": "Trees", "appearsEveryYear": False, "counts": {"2021": 2, "2022": 1, "2023": 2, "2024": 0, "2025": 1}},
            {"topic": "Hashing", "appearsEveryYear": False, "counts": {"2021": 0, "2022": 1, "2023": 0, "2024": 1, "2025": 1}},
            {"topic": "Network Flow", "appearsEveryYear": False, "counts": {"2021": 0, "2022": 0, "2023": 0, "2024": 0, "2025": 0}},
        ]
    )
    for idx, row in enumerate(algo_topics):
        session.add(
            TopicStatModel(
                workspace_id="algo",
                sort_order=idx,
                topic=row["topic"],
                appears_every_year=row["appearsEveryYear"],
                counts_by_year=row["counts"],
                slices_data=row["slices"],
            )
        )

    session.add(
        LecturerDossierModel(
            workspace_id="algo",
            sort_order=0,
            lecturer="Dr. Lecturer A",
            years_detected_label="5 years detected (2021 to 2025)",
            avg_word_count=38,
            question_types=[
                {"type": "Essay", "percentage": 45},
                {"type": "Calculation", "percentage": 35},
                {"type": "Multiple choice", "percentage": 20},
            ],
            top_topics=["Sorting", "Graph Traversal", "Dynamic Programming"],
            signature_topics=["Sorting", "Graph Traversal", "Dynamic Programming", "Complexity Analysis"],
        )
    )
    session.add(
        LecturerDossierModel(
            workspace_id="algo",
            sort_order=1,
            lecturer="Dr. Lecturer B",
            years_detected_label="3 years detected (2022 to 2024)",
            avg_word_count=52,
            question_types=[
                {"type": "Essay", "percentage": 60},
                {"type": "Calculation", "percentage": 25},
                {"type": "Multiple choice", "percentage": 15},
            ],
            top_topics=["Graph Traversal", "Trees", "Greedy"],
            signature_topics=["Graph Traversal", "Trees", "Greedy"],
        )
    )

    algo_predictions = [
        (1, "Compare the time complexity of merge sort, quick sort and heap sort.", "Sorting", "Appeared in 5 of the last 5 years", 0.96),
        (2, "Explain how Dijkstra's algorithm finds the shortest path in a weighted graph.", "Graph Traversal", "Appeared in 4 of the last 5 years", 0.89),
        (3, "Solve the 0/1 knapsack problem with dynamic programming and give its recurrence.", "Dynamic Programming", "Appeared in 4 of the last 5 years", 0.86),
        (4, "Prove the asymptotic bound of a given recurrence using the master theorem.", "Complexity Analysis", "Appeared in 3 of the last 5 years", 0.78),
    ]
    for rank, q_text, topic, freq_label, score in algo_predictions:
        session.add(
            PredictedQuestionModel(
                workspace_id="algo",
                rank=rank,
                question=q_text,
                topic=topic,
                frequency_label=freq_label,
                pattern_score=score,
            )
        )

    ps_algo = PracticeSetModel(
        id="ps-algo-default",
        workspace_id="algo",
        title="Default Algorithms Practice Set",
        target_topics=["Sorting", "Graph Traversal", "Dynamic Programming", "Hashing", "Greedy", "Trees", "Complexity Analysis"],
    )
    session.add(ps_algo)
    session.flush()

    algo_practice_items = [
        {
            "id": "p1",
            "number_label": "Q1",
            "prompt": "Which sorting algorithm has the best worst-case time complexity among those below?",
            "topic": "Sorting",
            "choices_data": [
                {"id": "a", "text": "Quick sort"},
                {"id": "b", "text": "Merge sort", "isCorrect": True},
                {"id": "c", "text": "Insertion sort"},
                {"id": "d", "text": "Bubble sort"},
            ],
            "model_answer": "Merge sort: it is O(n log n) in every case, while quick sort degrades to O(n²).",
            "rating": "unrated",
        },
        {
            "id": "p2",
            "number_label": "Q2",
            "prompt": "Complete the table with the best and worst case running time of each algorithm.",
            "topic": "Sorting",
            "table_data": {
                "headers": ["Algorithm", "Best case", "Worst case"],
                "rows": [
                    ["Merge sort", "O(n log n)", "O(n log n)"],
                    ["Quick sort", "O(n log n)", "O(n²)"],
                    ["Insertion sort", "O(n)", "O(n²)"],
                ],
            },
            "model_answer": "Merge sort is O(n log n) in both cases, quick sort is O(n log n) best and O(n²) worst, insertion sort is O(n) best and O(n²) worst.",
            "rating": "understood",
        },
        {
            "id": "p3",
            "number_label": "Q3",
            "prompt": "Explain why BFS finds the shortest path in an unweighted graph.",
            "topic": "Graph Traversal",
            "model_answer": "BFS visits vertices in order of their distance from the source, so the first time it reaches a vertex is along a path with the fewest edges.",
            "rating": "unsure",
        },
        {
            "id": "p4",
            "number_label": "Q4",
            "prompt": "Which statement about the 0/1 knapsack problem is true?",
            "topic": "Dynamic Programming",
            "figure_label": "Question figure",
            "choices_data": [
                {"id": "a", "text": "A greedy choice by value density is always optimal"},
                {"id": "b", "text": "It can be solved in O(nW) time with dynamic programming", "isCorrect": True},
                {"id": "c", "text": "It has no overlapping subproblems"},
                {"id": "d", "text": "It is solvable in O(n) time"},
            ],
            "model_answer": "Dynamic programming over items and capacity solves it in O(nW) time, where W is the capacity.",
            "rating": "not_yet",
        },
        {
            "id": "p5",
            "number_label": "Q5",
            "prompt": "Describe two ways a hash table can resolve collisions and compare them.",
            "topic": "Hashing",
            "model_answer": "Chaining stores colliding keys in a list per bucket; open addressing probes for another free slot. Chaining degrades gracefully at high load, open addressing is more cache friendly but needs a lower load factor.",
            "rating": "unrated",
        },
        {
            "id": "p6",
            "number_label": "Q6",
            "prompt": "Give an example where the greedy choice fails to find the optimal solution.",
            "topic": "Greedy",
            "model_answer": "Coin change with coins {1, 3, 4} and target 6: greedy picks 4+1+1 (three coins) while 3+3 (two coins) is optimal.",
            "rating": "unrated",
        },
        {
            "id": "p7",
            "number_label": "Q7",
            "prompt": "What is the height of a balanced binary search tree with n nodes?",
            "topic": "Trees",
            "choices_data": [
                {"id": "a", "text": "O(n)"},
                {"id": "b", "text": "O(log n)", "isCorrect": True},
                {"id": "c", "text": "O(n log n)"},
                {"id": "d", "text": "O(1)"},
            ],
            "model_answer": "A balanced tree keeps its height at O(log n), which bounds search, insert and delete.",
            "rating": "unrated",
        },
        {
            "id": "p8",
            "number_label": "Q8",
            "prompt": "Show that 3n² + 5n is O(n²).",
            "topic": "Complexity Analysis",
            "model_answer": "For n ≥ 1, 5n ≤ 5n², so 3n² + 5n ≤ 8n². Choosing c = 8 and n₀ = 1 satisfies the definition of O(n²).",
            "rating": "unrated",
        },
    ]
    for idx, item in enumerate(algo_practice_items):
        session.add(
            PracticeItemModel(
                id=item["id"],
                practice_set_id=ps_algo.id,
                workspace_id="algo",
                sort_order=idx,
                number_label=item["number_label"],
                prompt=item["prompt"],
                topic=item["topic"],
                figure_label=item.get("figure_label"),
                table_data=item.get("table_data"),
                choices_data=item.get("choices_data"),
                model_answer=item["model_answer"],
                rating=item["rating"],
            )
        )

    # 2–4. SMALLER COURSES ("db", "net", "linalg")
    simple_courses = [
        {
            "id": "db",
            "name": "Database Systems",
            "question_count": 62,
            "last_activity_at": now - timedelta(days=1),
            "last_activity_label": "Yesterday",
            "lecturer": "Dr. Lecturer C",
            "exam_type": "Final",
            "date": "2026-12-03",
            "days_left": 35,
            "years": [2022, 2023, 2024, 2025],
            "topics": [
                {"topic": "Normalization", "appearsEveryYear": True, "counts": {"2022": 3, "2023": 2, "2024": 3, "2025": 2}},
                {"topic": "SQL Joins", "appearsEveryYear": True, "counts": {"2022": 2, "2023": 4, "2024": 3, "2025": 4}},
                {"topic": "Transactions", "appearsEveryYear": False, "counts": {"2022": 1, "2023": 0, "2024": 2, "2025": 2}},
            ],
        },
        {
            "id": "net",
            "name": "Computer Networks",
            "question_count": 47,
            "last_activity_at": now - timedelta(days=3),
            "last_activity_label": "3 days ago",
            "lecturer": "Dr. Lecturer D",
            "exam_type": "Midterm",
            "date": "2026-12-10",
            "days_left": 42,
            "years": [2023, 2024, 2025],
            "topics": [
                {"topic": "TCP Congestion Control", "appearsEveryYear": True, "counts": {"2023": 2, "2024": 3, "2025": 3}},
                {"topic": "Routing", "appearsEveryYear": True, "counts": {"2023": 3, "2024": 2, "2025": 2}},
                {"topic": "Subnetting", "appearsEveryYear": False, "counts": {"2023": 0, "2024": 2, "2025": 1}},
            ],
        },
        {
            "id": "linalg",
            "name": "Linear Algebra",
            "question_count": 31,
            "last_activity_at": now - timedelta(days=7),
            "last_activity_label": "1 week ago",
            "lecturer": "Dr. Lecturer E",
            "exam_type": "Final",
            "date": "2026-12-17",
            "days_left": 49,
            "years": [2024, 2025],
            "topics": [
                {"topic": "Eigenvalues", "appearsEveryYear": True, "counts": {"2024": 3, "2025": 4}},
                {"topic": "Matrix Decomposition", "appearsEveryYear": False, "counts": {"2024": 2, "2025": 0}},
            ],
        },
    ]

    for course in simple_courses:
        cid = course["id"]
        session.add(
            WorkspaceModel(
                id=cid,
                user_id=demo_user.id,
                name=course["name"],
                question_count_override=course["question_count"],
                last_activity_at=course["last_activity_at"],
                last_activity_label=course["last_activity_label"],
            )
        )
        session.flush()
        session.add(
            ExamContextModel(
                workspace_id=cid,
                exam_type=course["exam_type"],
                lecturer=course["lecturer"],
                exam_date=course["date"],
                days_left=course["days_left"],
            )
        )
        for yr in course["years"]:
            session.add(
                SourceFileModel(
                    id=f"{cid}-{yr}",
                    workspace_id=cid,
                    name=f"{course['exam_type']}_{yr}.pdf",
                    mime_type="application/pdf",
                    year=yr,
                    exam_type=course["exam_type"],
                    lecturer=course["lecturer"],
                    meta=f"{course['exam_type']} · {course['lecturer']}",
                    status="done",
                )
            )
        sliced = compute_deterministic_slices(course["topics"])
        for idx, row in enumerate(sliced):
            session.add(
                TopicStatModel(
                    workspace_id=cid,
                    sort_order=idx,
                    topic=row["topic"],
                    appears_every_year=row["appearsEveryYear"],
                    counts_by_year=row["counts"],
                    slices_data=row["slices"],
                )
            )

    # 5. UNTITLED WORKSPACE ("untitled")
    session.add(
        WorkspaceModel(
            id="untitled",
            user_id=demo_user.id,
            name="Untitled",
            question_count_override=0,
            last_activity_at=now - timedelta(days=14),
            last_activity_label="Just now",
        )
    )
    session.flush()
    session.add(
        ExamContextModel(
            workspace_id="untitled",
            exam_type="Final",
            lecturer="",
            exam_date="",
            days_left=0,
        )
    )

    session.commit()



def seed_demo_tier_accounts(session: Session) -> None:
    """Idempotently ensures the 3 tier demo accounts exist with password auth and expected plans."""
    from app.services.auth_service import hash_password

    demo_pw = hash_password("biesci123")
    changed = False

    deva = session.get(UserModel, "user-deva-demo")
    if deva is not None:
        if deva.email == "deva@example.com":
            deva.email = "altaface@mail.com"
            changed = True
        if not deva.password_hash:
            deva.password_hash = demo_pw
            changed = True
        if deva.plan != "ace":
            deva.plan = "ace"
            changed = True
        if changed:
            session.add(deva)

    tier_accounts = [
        ("user-deva-demo", "altaface@mail.com", "Altaf Ace", "ace"),
        ("user-deva-cram", "devacram@mail.com", "Deva Cram", "cram"),
        ("user-free-demo", "freeaccount@mail.com", "Free Account", "free"),
    ]
    for uid, email, full_name, plan in tier_accounts:
        existing = session.exec(select(UserModel).where(UserModel.email == email)).first()
        if existing is None:
            session.add(
                UserModel(
                    id=uid,
                    email=email,
                    password_hash=demo_pw,
                    full_name=full_name,
                    institution="DTETI UGM",
                    plan=plan,
                )
            )
            changed = True
        else:
            if not existing.password_hash:
                existing.password_hash = demo_pw
                changed = True
            if existing.plan != plan:
                existing.plan = plan
                changed = True
            session.add(existing)

    if changed:
        session.commit()


def apply_demo_plans(session: Session) -> None:
    """Ensures the 3 demo tier accounts exist and applies DEMO_PLAN_EMAILS if configured."""
    seed_demo_tier_accounts(session)
    settings = get_settings()
    plan = normalize_plan(settings.demo_plan)
    emails = {e.strip().lower() for e in settings.demo_plan_emails.split(",") if e.strip()}
    if not emails:
        return
    users = session.exec(select(UserModel)).all()
    changed = False
    for user in users:
        if user.email.lower() in emails and user.plan != plan:
            user.plan = plan
            session.add(user)
            changed = True
    if changed:
        session.commit()
