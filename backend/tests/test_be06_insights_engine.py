"""Tests for BE-06: Exam Context Engine (F5) & Analytics/Insights Service (F6-F8)."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be06.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app
    from app.worker.hub import processing_hub

    processing_hub.clear_history()
    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def _seed_custom_workspace(session: Session, ws_id: str = "ws-custom", syllabus: str = "Sorting, Graph Traversal, Network Flow") -> None:
    from app.infrastructure.db.models import (
        ExamContextModel,
        QuestionModel,
        QuestionTagModel,
        SourceFileModel,
        WorkspaceModel,
    )

    session.add(WorkspaceModel(id=ws_id, name="Custom Algorithms"))
    session.add(
        ExamContextModel(
            workspace_id=ws_id,
            exam_type="Final",
            lecturer="Dr. Lecturer A",
            exam_date="2026-11-19",
            days_left=21,
            syllabus=syllabus,
        )
    )
    files = [
        ("cf1", "Final_2023.pdf", 2023, "Final", "Dr. Lecturer A"),
        ("cf2", "Midterm_2024.pdf", 2024, "Midterm", "Dr. Lecturer B"),
        ("cf3", "Final_2025.pdf", 2025, "Final", "Dr. Lecturer A"),
    ]
    for fid, fname, yr, etype, lec in files:
        session.add(
            SourceFileModel(
                id=fid,
                workspace_id=ws_id,
                name=fname,
                year=yr,
                exam_type=etype,
                lecturer=lec,
                meta=f"{etype} · {lec}",
                status="done",
            )
        )

    questions = [
        ("cq1", "cf1", 1, "Explain merge sort divide and conquer recurrence.", "Sorting", "2023", "Dr. Lecturer A", "Essay"),
        ("cq2", "cf2", 1, "Calculate shortest path distances using Dijkstra on the given weighted graph.", "Graph Traversal", "2024", "Dr. Lecturer B", "Calculation"),
        ("cq3", "cf3", 1, "Which sorting algorithm has worst case O(n log n) time complexity?", "Sorting", "2025", "Dr. Lecturer A", "Multiple choice"),
    ]
    for qid, fid, num, text, topic, yr, lec, qtype in questions:
        session.add(
            QuestionModel(
                id=qid,
                workspace_id=ws_id,
                source_file_id=fid,
                question_number=num,
                number_label=f"Question {num}",
                text=text,
                confirmed=True,
            )
        )
        for key, label, val in (
            ("course", "Course", "Algorithms"),
            ("topic", "Topic", topic),
            ("year", "Year", yr),
            ("lecturer", "Lecturer", lec),
            ("type", "Type", qtype),
        ):
            session.add(
                QuestionTagModel(
                    question_id=qid,
                    tag_key=key,
                    label=label,
                    value=val,
                    confidence=95,
                    low_confidence=False,
                    confirmed=True,
                )
            )
    session.commit()


def test_insight_service_computes_topic_map_with_syllabus_zero_row_and_slices(client):
    from app.infrastructure.db.session import get_engine
    from app.services.insight_service import InsightService

    with Session(get_engine()) as session:
        _seed_custom_workspace(session, ws_id="ws-topic")
        svc = InsightService(session)
        rows = svc.recompute_topic_map("ws-topic")

        by_topic = {r.topic: r for r in rows}
        assert "Sorting" in by_topic
        assert "Graph Traversal" in by_topic
        assert "Network Flow" in by_topic

        nf = by_topic["Network Flow"]
        assert nf.appears_every_year is False
        assert all(v == 0 for v in nf.counts.values())

        sorting = by_topic["Sorting"]
        assert sorting.counts[2023] == 1
        assert sorting.counts[2024] == 0
        assert sorting.counts[2025] == 1
        assert sorting.slices is not None
        assert len(sorting.slices) >= 2

        filtered = svc.get_topic_map("ws-topic", exam_type="Final", lecturer="Dr. Lecturer A")
        f_by_topic = {r.topic: r for r in filtered}
        assert f_by_topic["Sorting"].counts[2023] == 1
        assert f_by_topic["Sorting"].counts[2025] == 1
        assert f_by_topic["Graph Traversal"].counts[2024] == 0


def test_insight_service_computes_lecturer_dossier_with_100_percent_types(client):
    from app.infrastructure.db.models import (
        QuestionModel,
        QuestionTagModel,
        SourceFileModel,
        WorkspaceModel,
    )
    from app.infrastructure.db.session import get_engine
    from app.services.insight_service import InsightService

    with Session(get_engine()) as session:
        session.add(WorkspaceModel(id="ws-lec", name="Lecturer Test"))
        for idx, (yr, qtype, topic) in enumerate(
            [
                (2023, "Essay", "Sorting"),
                (2024, "Calculation", "Graphs"),
                (2025, "Multiple choice", "DP"),
            ],
            start=1,
        ):
            fid = f"lf{idx}"
            qid = f"lq{idx}"
            session.add(
                SourceFileModel(
                    id=fid,
                    workspace_id="ws-lec",
                    name=f"Final_{yr}.pdf",
                    year=yr,
                    exam_type="Final",
                    lecturer="Dr. Solo",
                    meta="Final · Dr. Solo",
                    status="done",
                )
            )
            session.add(
                QuestionModel(
                    id=qid,
                    workspace_id="ws-lec",
                    source_file_id=fid,
                    question_number=1,
                    number_label="Question 1",
                    text="Sample exam question text with several words for average word count.",
                    confirmed=True,
                )
            )
            for key, label, val in (
                ("course", "Course", "CS"),
                ("topic", "Topic", topic),
                ("year", "Year", str(yr)),
                ("lecturer", "Lecturer", "Dr. Solo"),
                ("type", "Type", qtype),
            ):
                session.add(
                    QuestionTagModel(
                        question_id=qid,
                        tag_key=key,
                        label=label,
                        value=val,
                        confidence=95,
                        low_confidence=False,
                        confirmed=True,
                    )
                )
        session.commit()

        dossiers = InsightService(session).recompute_lecturer_dossiers("ws-lec")
        assert len(dossiers) == 1
        d = dossiers[0]
        assert d.lecturer == "Dr. Solo"
        assert sum(qt.percentage for qt in d.question_types) == 100
        assert d.avg_word_count > 0
        assert "2023" in d.years_detected_label
        assert "2025" in d.years_detected_label
        assert len(d.top_topics) >= 1


def test_insight_service_prediction_formula_reorders_on_lecturer_and_syllabus(client):
    from app.infrastructure.db.models import ExamContextModel, PredictedQuestionModel
    from app.infrastructure.db.session import get_engine
    from app.services.insight_service import InsightService

    with Session(get_engine()) as session:
        _seed_custom_workspace(session, ws_id="ws-pred", syllabus="Sorting")
        svc = InsightService(session)
        svc.recompute_all("ws-pred")

        preds_a = session.exec(
            select(PredictedQuestionModel)
            .where(PredictedQuestionModel.workspace_id == "ws-pred")
            .order_by(PredictedQuestionModel.rank.asc())
        ).all()
        assert preds_a[0].topic == "Sorting"
        score_graph_a = next(p.pattern_score for p in preds_a if p.topic == "Graph Traversal")

        # Switch context to Dr. Lecturer B and add Graph Traversal to syllabus
        ctx = session.exec(
            select(ExamContextModel).where(ExamContextModel.workspace_id == "ws-pred")
        ).first()
        assert ctx is not None
        ctx.lecturer = "Dr. Lecturer B"
        ctx.syllabus = "Graph Traversal"
        session.add(ctx)
        session.commit()

        svc.recompute_predictions("ws-pred")
        preds_b = session.exec(
            select(PredictedQuestionModel)
            .where(PredictedQuestionModel.workspace_id == "ws-pred")
            .order_by(PredictedQuestionModel.rank.asc())
        ).all()
        score_graph_b = next(p.pattern_score for p in preds_b if p.topic == "Graph Traversal")
        assert score_graph_b > score_graph_a
        assert preds_b[0].topic == "Graph Traversal"


def test_insight_service_handles_empty_workspace_without_division_by_zero(client):
    from app.infrastructure.db.session import get_engine
    from app.services.insight_service import InsightService

    with Session(get_engine()) as session:
        svc = InsightService(session)
        counts = svc.recompute_all("untitled")
        assert counts["topics"] == 0
        assert counts["lecturers"] == 0
        assert counts["predictions"] == 0
        assert svc.get_topic_map("untitled") == []
        assert svc.list_lecturers("untitled") == []
        preds, total = svc.get_predictions("untitled")
        assert preds == []
        assert total == 0


def test_exam_context_get_put_delete_and_auto_prediction_refresh(client):
    from app.worker.hub import processing_hub

    res = client.get("/api/v1/workspaces/algo/exam-context")
    assert res.status_code == 200
    ctx = res.json()
    assert ctx["examType"] == "Final"
    assert ctx["lecturer"] == "Dr. Lecturer A"
    assert ctx["date"] == "2026-11-19"
    assert ctx["daysLeft"] == 21

    # Invalid date -> 422
    bad_res = client.put(
        "/api/v1/workspaces/algo/exam-context",
        json={"examType": "Final", "lecturer": "Dr. Lecturer B", "date": "not-a-date"},
    )
    assert bad_res.status_code == 422

    # Valid PUT -> updates context, adds zero-count syllabus topic, recomputes predictions, emits InsightsUpdated
    put_res = client.put(
        "/api/v1/workspaces/algo/exam-context",
        json={
            "examType": "Final",
            "lecturer": "Dr. Lecturer B",
            "date": "2026-11-19",
            "syllabus": "Trees, Greedy, Quantum Computing",
        },
    )
    assert put_res.status_code == 200
    updated = put_res.json()
    assert updated["lecturer"] == "Dr. Lecturer B"
    assert updated["daysLeft"] == 21
    assert "Quantum Computing" in (updated["syllabus"] or "")

    events = processing_hub.get_recent_events("algo")
    assert any(e["event"] == "InsightsUpdated" for e in events)

    # Verify workspace topicMap includes Quantum Computing zero-count row
    ws_res = client.get("/api/v1/workspaces/algo")
    assert ws_res.status_code == 200
    topics = {row["topic"]: row for row in ws_res.json()["topicMap"]}
    assert "Quantum Computing" in topics
    assert topics["Quantum Computing"]["appearsEveryYear"] is False
    assert all(v == 0 for v in topics["Quantum Computing"]["counts"].values())

    # DELETE clears targeting and recomputes generic predictions
    del_res = client.delete("/api/v1/workspaces/algo/exam-context")
    assert del_res.status_code == 200
    cleared = del_res.json()
    assert cleared["lecturer"] == ""
    assert cleared["date"] == ""
    assert cleared["daysLeft"] == 0
    assert cleared["syllabus"] is None

    # Missing workspace -> 404
    assert client.get("/api/v1/workspaces/nonexistent/exam-context").status_code == 404
    assert (
        client.put(
            "/api/v1/workspaces/nonexistent/exam-context",
            json={"examType": "Final", "lecturer": "", "date": ""},
        ).status_code
        == 404
    )
    assert client.delete("/api/v1/workspaces/nonexistent/exam-context").status_code == 404


def test_insights_topic_map_lecturers_dossier_predictions_and_regenerate(client):
    from app.worker.hub import processing_hub

    # Topic Map
    tm_res = client.get("/api/v1/workspaces/algo/insights/topic-map")
    assert tm_res.status_code == 200
    tm = tm_res.json()
    assert len(tm["years"]) == 5
    assert len(tm["rows"]) == 8
    by_topic = {r["topic"]: r for r in tm["rows"]}
    assert "Network Flow" in by_topic
    assert by_topic["Network Flow"]["appearsEveryYear"] is False

    # Slice-filtered Topic Map
    filt_res = client.get(
        "/api/v1/workspaces/algo/insights/topic-map?examType=Final&lecturer=Dr.%20Lecturer%20A"
    )
    assert filt_res.status_code == 200
    filt_rows = filt_res.json()["rows"]
    assert len(filt_rows) == 8
    assert all(len(r["slices"]) == 1 for r in filt_rows)

    # Lecturers list
    lec_res = client.get("/api/v1/workspaces/algo/insights/lecturers")
    assert lec_res.status_code == 200
    lecturers = lec_res.json()
    assert len(lecturers) == 2

    # Case-insensitive dossier lookup & 404 on unknown
    dos_res = client.get("/api/v1/workspaces/algo/insights/lecturers/dr.%20lecturer%20a/dossier")
    assert dos_res.status_code == 200
    assert dos_res.json()["lecturer"] == "Dr. Lecturer A"
    assert client.get("/api/v1/workspaces/algo/insights/lecturers/unknown/dossier").status_code == 404

    # Predictions
    pred_res = client.get("/api/v1/workspaces/algo/insights/predictions")
    assert pred_res.status_code == 200
    pred_body = pred_res.json()
    assert pred_body["predictionTotal"] == 12
    assert pred_body["context"]["lecturer"] == "Dr. Lecturer A"
    assert len(pred_body["predictions"]) >= 4

    # Regenerate endpoints & ProcessingHub events
    processing_hub.clear_history()
    for itype in ("topic-map", "lecturer-dossier", "exam-prediction"):
        reg_res = client.post(f"/api/v1/workspaces/algo/insights/{itype}/regenerate")
        assert reg_res.status_code == 200
        body = reg_res.json()
        assert body["type"] == itype
        assert body["workspaceId"] == "algo"
        assert body["updatedCount"] >= 1

    events = [e for e in processing_hub.get_recent_events("algo") if e["event"] == "InsightsUpdated"]
    assert len(events) == 3

    # Unknown insight type -> 400
    bad_reg = client.post("/api/v1/workspaces/algo/insights/invalid-widget/regenerate")
    assert bad_reg.status_code == 400
