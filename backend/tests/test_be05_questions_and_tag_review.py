"""Tests for BE-05: Automated 5-Tag Classification, <75% Low-Confidence Review Gate & Question Override API."""

import asyncio
import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session
from app.config import Settings
from app.infrastructure.ai.multi_provider import MultiProviderAiAdapter
from app.infrastructure.db.models import (
    QuestionModel,
    SourceFileModel,
    WorkspaceModel,
)
from app.worker.hub import processing_hub


def _heuristic_adapter() -> MultiProviderAiAdapter:
    return MultiProviderAiAdapter(settings=Settings(llm_provider="heuristic"))


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be05.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    processing_hub.clear_history()
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app

    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_classification_gate_auto_confirms_high_confidence_and_flags_low_confidence(client):
    from app.infrastructure.db.session import get_engine
    from app.services.classification_service import (
        CONFIDENCE_THRESHOLD,
        classify_and_persist_question_tags,
    )

    assert CONFIDENCE_THRESHOLD == 75

    with Session(get_engine()) as session:
        ws = WorkspaceModel(id="ws-classify", name="Algorithms and Data Structure")
        src = SourceFileModel(
            id="src-classify-1",
            workspace_id=ws.id,
            name="Final_2025.pdf",
            year=2025,
            exam_type="Final",
            lecturer="Dr. Lecturer A",
            meta="Final · Dr. Lecturer A",
            status="done",
        )
        q_high = QuestionModel(
            id="q-high-1",
            workspace_id=ws.id,
            source_file_id=src.id,
            question_number=1,
            number_label="Question 1",
            text="Compare Merge Sort and Quick Sort time complexity in worst-case sorting scenarios.",
            confirmed=False,
        )
        q_low = QuestionModel(
            id="q-low-2",
            workspace_id=ws.id,
            source_file_id=src.id,
            question_number=2,
            number_label="Question 2",
            text="Discuss the historical context of this course.",
            confirmed=False,
        )
        session.add(ws)
        session.add(src)
        session.add(q_high)
        session.add(q_low)
        session.commit()

        dto_high = asyncio.run(
            classify_and_persist_question_tags(
                session,
                workspace=ws,
                source=src,
                question=q_high,
                known_topics=["Sorting", "Graph Traversal", "Dynamic Programming"],
                ai_adapter=_heuristic_adapter(),
            )
        )
        assert dto_high.confirmed is True
        assert dto_high.tags.topic.value == "Sorting"
        assert dto_high.tags.topic.confidence >= CONFIDENCE_THRESHOLD
        assert dto_high.tags.topic.low_confidence is None
        session.refresh(q_high)
        assert q_high.embedding is not None and len(q_high.embedding) > 0

        dto_low = asyncio.run(
            classify_and_persist_question_tags(
                session,
                workspace=ws,
                source=src,
                question=q_low,
                known_topics=["Sorting", "Graph Traversal"],
                ai_adapter=_heuristic_adapter(),
            )
        )
        assert dto_low.confirmed is False
        assert dto_low.tags.topic.confidence < CONFIDENCE_THRESHOLD
        assert dto_low.tags.topic.low_confidence is True
        session.refresh(src)
        assert src.status == "needs_review"

    events = processing_hub.get_recent_events("ws-classify")
    event_names = [e["event"] for e in events]
    assert "TagsNeedReview" in event_names
    assert "SourceStatusChanged" in event_names


def test_partial_tag_edit_and_multi_question_source_transition(client):
    from app.infrastructure.db.session import get_engine
    from app.schemas.questions import PatchQuestionTagsRequest
    from app.services.classification_service import (
        classify_and_persist_question_tags,
        confirm_question_tags_service,
        patch_question_tags_service,
    )

    with Session(get_engine()) as session:
        ws = session.get(WorkspaceModel, "algo")
        src = session.get(SourceFileModel, "f3")
        assert ws is not None and src is not None

        # Add a second unconfirmed question to f3 (Final_2024.png)
        q_second = QuestionModel(
            id="q-final-2024-5",
            workspace_id="algo",
            source_file_id="f3",
            question_number=5,
            number_label="Question 5",
            text="Discuss the historical context of this course.",
            confirmed=False,
        )
        session.add(q_second)
        session.commit()

        asyncio.run(
            classify_and_persist_question_tags(
                session,
                workspace=ws,
                source=src,
                question=q_second,
                known_topics=["Sorting", "Graph Traversal"],
                ai_adapter=_heuristic_adapter(),
            )
        )

        # Edit only lecturer on q-final-2024-4 while topic is still low-confidence (62%)
        updated_partial = asyncio.run(
            patch_question_tags_service(
                session,
                "algo",
                "q-final-2024-4",
                PatchQuestionTagsRequest(lecturer="Dr. Lecturer C"),
            )
        )
        assert updated_partial is not None
        assert updated_partial.tags.lecturer.value == "Dr. Lecturer C"
        assert updated_partial.tags.lecturer.confidence == 100
        assert updated_partial.confirmed is False
        session.refresh(src)
        assert src.status == "needs_review"

        # Now edit topic on q-final-2024-4 -> q-final-2024-4 becomes confirmed,
        # but f3 stays needs_review because q-final-2024-5 is still unconfirmed.
        updated_first = asyncio.run(
            patch_question_tags_service(
                session,
                "algo",
                "q-final-2024-4",
                PatchQuestionTagsRequest(topic="Shortest Paths"),
            )
        )
        assert updated_first is not None
        assert updated_first.tags.topic.value == "Shortest Paths"
        assert updated_first.tags.topic.confidence == 100
        assert updated_first.tags.topic.low_confidence is None
        assert updated_first.confirmed is True
        session.refresh(src)
        assert src.status == "needs_review"

        # Confirm the second question -> now f3 transitions to done!
        confirmed_second = asyncio.run(
            confirm_question_tags_service(session, "algo", "q-final-2024-5")
        )
        assert confirmed_second is not None
        assert confirmed_second.confirmed is True
        session.refresh(src)
        assert src.status == "done"

    events = processing_hub.get_recent_events("algo")
    event_names = [e["event"] for e in events]
    assert "SourceStatusChanged" in event_names
    assert "InsightsUpdated" in event_names



def test_list_and_filter_seeded_algo_questions(client):
    # US4 AC: GET /workspaces/algo/questions?needsReview=true returns Question 4 (q-final-2024-4)
    res_review = client.get("/api/v1/workspaces/algo/questions?needsReview=true")
    assert res_review.status_code == 200
    review_qs = res_review.json()
    assert len(review_qs) == 1
    q4 = review_qs[0]
    assert q4["id"] == "q-final-2024-4"
    assert q4["numberLabel"] == "Question 4"
    assert q4["tags"]["topic"]["value"] == "Graph Traversal"
    assert q4["tags"]["topic"]["confidence"] == 62
    assert q4["tags"]["topic"]["lowConfidence"] is True

    # Filter by topic
    res_topic = client.get("/api/v1/workspaces/algo/questions?topic=Sorting")
    assert res_topic.status_code == 200
    assert [q["id"] for q in res_topic.json()] == ["q-final-2025-1"]

    # Filter by year and type
    res_yt = client.get("/api/v1/workspaces/algo/questions?year=2025&type=Calculation")
    assert res_yt.status_code == 200
    assert [q["id"] for q in res_yt.json()] == ["q-midterm-2025-2"]

    # Filter by lecturer and sourceId
    res_ls = client.get("/api/v1/workspaces/algo/questions?lecturer=Dr.%20Lecturer%20B&sourceId=f3")
    assert res_ls.status_code == 200
    assert [q["id"] for q in res_ls.json()] == ["q-final-2024-4"]

    # Single question detail
    res_one = client.get("/api/v1/workspaces/algo/questions/q-final-2024-4")
    assert res_one.status_code == 200
    assert res_one.json()["id"] == "q-final-2024-4"

    # Non-existent workspace -> 404
    res_404_ws = client.get("/api/v1/workspaces/does-not-exist/questions")
    assert res_404_ws.status_code == 404

    # Cross-workspace isolation -> 404
    res_cross = client.get("/api/v1/workspaces/db/questions/q-final-2024-4")
    assert res_cross.status_code == 404


def test_patch_question_text_and_reject_blank_payload(client):
    res = client.patch(
        "/api/v1/workspaces/algo/questions/q-final-2025-1",
        json={
            "text": "Compare worst-case and average-case complexity of Merge Sort and Quick Sort.",
            "numberLabel": "Question 1A",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["numberLabel"] == "Question 1A"
    assert "average-case" in body["text"]

    # Blank text rejected with 422
    bad_res = client.patch(
        "/api/v1/workspaces/algo/questions/q-final-2025-1",
        json={"text": "   "},
    )
    assert bad_res.status_code == 422

    # Blank tag rejected with 422
    bad_tag = client.patch(
        "/api/v1/workspaces/algo/questions/q-final-2025-1/tags",
        json={"topic": "   "},
    )
    assert bad_tag.status_code == 422


def test_patch_tags_transitions_final_2024_png_to_done(client):
    res = client.patch(
        "/api/v1/workspaces/algo/questions/q-final-2024-4/tags",
        json={"topic": "Shortest Paths"},
    )
    assert res.status_code == 200
    q4 = res.json()
    assert q4["tags"]["topic"]["value"] == "Shortest Paths"
    assert q4["tags"]["topic"]["confidence"] == 100
    assert q4["tags"]["topic"]["lowConfidence"] is None
    assert q4["confirmed"] is True

    # Parent Final_2024.png transitions from needs_review -> done; workspace ready=11, needsReview=0
    ws_res = client.get("/api/v1/workspaces/algo")
    assert ws_res.status_code == 200
    algo = ws_res.json()
    assert algo["ready"] == 11
    assert algo["needsReview"] == 0
    f3 = next(f for f in algo["files"] if f["name"] == "Final_2024.png")
    assert f3["status"] == "done"


def test_confirm_tags_endpoint_transitions_final_2024_png_to_done(client):
    res = client.post("/api/v1/workspaces/algo/questions/q-final-2024-4/tags/confirm")
    assert res.status_code == 200
    q4 = res.json()
    assert q4["confirmed"] is True
    assert q4["tags"]["topic"]["lowConfidence"] is None

    ws_res = client.get("/api/v1/workspaces/algo")
    assert ws_res.status_code == 200
    algo = ws_res.json()
    assert algo["ready"] == 11
    assert algo["needsReview"] == 0
    f3 = next(f for f in algo["files"] if f["name"] == "Final_2024.png")
    assert f3["status"] == "done"

    # Cross-workspace confirm returns 404
    cross_res = client.post("/api/v1/workspaces/db/questions/q-final-2024-4/tags/confirm")
    assert cross_res.status_code == 404
