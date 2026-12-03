"""Tests for BE-07: Style-Matched Practice Set Generator (F9), Hidden Answer Gate & Self-Report Rating API (F10)."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be07.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app
    from app.worker.hub import processing_hub

    processing_hub.clear_history()
    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def _heuristic_adapter():
    from app.infrastructure.ai import HeuristicAiEngine

    return HeuristicAiEngine()


@pytest.mark.anyio
async def test_resolve_profile_and_generate_exact_count_scoped_to_topics(client):
    from app.infrastructure.db.session import get_engine
    from app.schemas.practice import GeneratePracticeSetRequest
    from app.services.practice_service import generate_practice_set_service

    with Session(get_engine()) as session:
        result = await generate_practice_set_service(
            session,
            "algo",
            GeneratePracticeSetRequest(count=6, topics=["Sorting", "Greedy"]),
            ai_adapter=_heuristic_adapter(),
        )
        assert result is not None
        assert result.count == 6
        assert len(result.items) == 6
        assert [item.number_label for item in result.items] == [f"Q{i}" for i in range(1, 7)]
        for item in result.items:
            assert item.topic in {"Sorting", "Greedy"}
            assert item.rating == "unrated"
            assert item.model_answer.strip() != ""


@pytest.mark.anyio
async def test_generate_tops_up_when_llm_returns_fewer_drafts_and_handles_empty_workspace(client):
    from app.infrastructure.ai import GeneratedPracticeDraft
    from app.infrastructure.db.session import get_engine
    from app.schemas.practice import GeneratePracticeSetRequest
    from app.services.practice_service import generate_practice_set_service

    class _ShortStubAdapter:
        async def generate_practice_questions(
            self,
            *,
            course_name: str,
            dossier,
            topics: list[str],
            count: int,
            corpus_questions: list[str],
        ):
            return [
                GeneratedPracticeDraft(
                    number_label="Q1",
                    prompt="Stub prompt 1",
                    topic=topics[0],
                    model_answer="Stub answer 1",
                ),
                GeneratedPracticeDraft(
                    number_label="Q2",
                    prompt="Stub prompt 2",
                    topic=topics[0],
                    model_answer="Stub answer 2",
                ),
            ]

    with Session(get_engine()) as session:
        result = await generate_practice_set_service(
            session,
            "algo",
            GeneratePracticeSetRequest(count=5, topics=["Sorting"]),
            ai_adapter=_ShortStubAdapter(),  # type: ignore[arg-type]
        )
        assert result is not None
        assert result.count == 5
        assert len(result.items) == 5
        assert [item.number_label for item in result.items] == [f"Q{i}" for i in range(1, 6)]

        empty_res = await generate_practice_set_service(
            session,
            "untitled",
            GeneratePracticeSetRequest(count=3),
            ai_adapter=_heuristic_adapter(),
        )
        assert empty_res is not None
        assert empty_res.count == 3
        assert len(empty_res.items) == 3
        assert [item.number_label for item in empty_res.items] == ["Q1", "Q2", "Q3"]


def test_post_and_get_practice_sets_endpoints(client, monkeypatch):
    from app.services import practice_service

    monkeypatch.setattr(practice_service, "get_ai_adapter", _heuristic_adapter)

    # POST valid practice set -> 201 Created
    post_res = client.post(
        "/api/v1/workspaces/algo/practice-sets",
        json={"count": 5, "topics": ["Sorting", "Greedy"]},
    )
    assert post_res.status_code == 201
    created = post_res.json()
    assert created["workspaceId"] == "algo"
    assert created["count"] == 5
    assert len(created["items"]) == 5
    psid = created["id"]

    # GET list -> latest generated set first alongside seeded set
    list_res = client.get("/api/v1/workspaces/algo/practice-sets")
    assert list_res.status_code == 200
    sets = list_res.json()
    assert len(sets) >= 2
    assert sets[0]["id"] == psid
    assert any(s["id"] == "ps-algo-default" for s in sets)

    # GET specific set
    get_res = client.get(f"/api/v1/workspaces/algo/practice-sets/{psid}")
    assert get_res.status_code == 200
    assert len(get_res.json()["items"]) == 5

    # Out-of-range count -> 422
    assert (
        client.post("/api/v1/workspaces/algo/practice-sets", json={"count": 0}).status_code
        == 422
    )
    assert (
        client.post("/api/v1/workspaces/algo/practice-sets", json={"count": 21}).status_code
        == 422
    )

    # Missing workspace -> 404
    assert (
        client.post("/api/v1/workspaces/nonexistent/practice-sets", json={"count": 3}).status_code
        == 404
    )
    assert client.get("/api/v1/workspaces/nonexistent/practice-sets").status_code == 404


def test_hidden_answer_gate_and_self_report_rating_endpoints(client):
    # Seeded MCQ item p1 -> correctChoiceId == "b"
    ans_res = client.get("/api/v1/workspaces/algo/practice-sets/items/p1/answer")
    assert ans_res.status_code == 200
    ans = ans_res.json()
    assert ans["id"] == "p1"
    assert ans["numberLabel"] == "Q1"
    assert ans["correctChoiceId"] == "b"
    assert ans["modelAnswer"].strip() != ""

    # Seeded non-MCQ item p2 -> correctChoiceId is None
    ans_p2 = client.get("/api/v1/workspaces/algo/practice-sets/items/p2/answer")
    assert ans_p2.status_code == 200
    assert ans_p2.json()["correctChoiceId"] is None

    # Self-report rating updates ratedCount / totalCount
    r1 = client.put(
        "/api/v1/workspaces/algo/practice-sets/items/p1/rating",
        json={"rating": "understood"},
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1["item"]["rating"] == "understood"
    assert body1["totalCount"] == 8
    initial_rated = body1["ratedCount"]
    assert initial_rated >= 1

    r2 = client.put(
        "/api/v1/workspaces/algo/practice-sets/items/p5/rating",
        json={"rating": "unsure"},
    )
    assert r2.status_code == 200
    assert r2.json()["ratedCount"] == initial_rated + 1

    # Invalid rating -> 422
    assert (
        client.put(
            "/api/v1/workspaces/algo/practice-sets/items/p1/rating",
            json={"rating": "perfect"},
        ).status_code
        == 422
    )

    # Cross-workspace isolation -> 404
    assert client.get("/api/v1/workspaces/db/practice-sets/items/p1/answer").status_code == 404
    assert (
        client.put(
            "/api/v1/workspaces/db/practice-sets/items/p1/rating",
            json={"rating": "understood"},
        ).status_code
        == 404
    )
