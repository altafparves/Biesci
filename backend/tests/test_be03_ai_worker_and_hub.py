"""Tests for BE-03: OpenRouter Gemini 4 AI Adapters, Failover Chain, AsyncJobQueue & ProcessingHub."""

import asyncio
import os
from unittest.mock import AsyncMock
import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.infrastructure.ai.heuristics import cosine_similarity
from app.infrastructure.ai.multi_provider import MultiProviderAiAdapter
from app.worker.hub import processing_hub
from app.worker.queue import job_queue


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be03.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    processing_hub.clear_history()
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app

    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_provider_chain_prioritizes_openrouter_option1(monkeypatch):
    for env_key in (
        "OPENROUTER_VISION_MODEL",
        "OPENROUTER_REASONING_MODEL",
        "OPENROUTER_EMBEDDING_MODEL",
        "OPENROUTER_FALLBACK_VISION_MODEL",
        "OPENROUTER_FALLBACK_FREE_MODEL",
    ):
        monkeypatch.delenv(env_key, raising=False)
    settings = Settings(
        _env_file=None,
        llm_provider="auto",
        openrouter_api_key="sk-or-test-key",
        gemini_api_key="gm-test-key",
        groq_api_key="gsk-test-key",
    )
    adapter = MultiProviderAiAdapter(settings=settings)
    chain = adapter.get_provider_chain()
    names = [t.name for t in chain]
    assert names[0] == "openrouter-primary"
    assert chain[0].vision_model == "google/gemini-2.5-flash-lite"
    assert chain[0].reasoning_model == "deepseek/deepseek-v4.1-flash"
    assert chain[0].embedding_model == "qwen/qwen3-embedding-8b"
    assert chain[1].name == "openrouter-secondary"
    assert chain[1].vision_model == "google/gemini-3.1-flash-lite"
    assert chain[1].reasoning_model == "google/gemini-2.5-flash-lite"
    assert chain[1].embedding_model == "openai/text-embedding-3-small"
    assert "openrouter-free" in names
    assert "gemini-free-tier" in names
    assert "groq-free-tier" in names
    assert names[-1] == "heuristic"


def test_cosine_similarity_handles_mismatched_embedding_dimensions():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0, 0.0]) == 0.0


def test_automatic_failover_on_upstream_402_or_429_to_heuristic():
    settings = Settings(llm_provider="auto", openrouter_api_key="sk-or-invalid")
    adapter = MultiProviderAiAdapter(settings=settings)

    # Force every remote client call in the chain to fail with 402 Payment Required
    chain = adapter.get_provider_chain()
    for target in chain:
        if target.client is not None:
            target.client.chat.completions.create = AsyncMock(side_effect=RuntimeError("402 Payment Required"))
            target.client.embeddings.create = AsyncMock(side_effect=RuntimeError("429 Too Many Requests"))

    adapter.get_provider_chain = lambda: chain  # type: ignore[method-assign]

    exam_text = (
        "Question 1: Compare the worst-case time complexity of Merge Sort and Quick Sort (O(n log n) vs O(n^2)).\n"
        "Question 2: Explain how Dijkstra's algorithm computes shortest paths in a weighted graph."
    )
    extracted = asyncio.run(
        adapter.extract_questions_from_document(
            file_bytes=exam_text.encode("utf-8"),
            filename="Final_2025.pdf",
            mime_type="application/pdf",
            raw_text=exam_text,
        )
    )
    assert len(extracted) == 2
    assert extracted[0].question_number == 1
    assert "Merge Sort" in extracted[0].text
    assert extracted[1].question_number == 2
    assert "Dijkstra" in extracted[1].text

    tags = asyncio.run(
        adapter.classify_question_tags(
            question_text=extracted[1].text,
            course_name="Algorithms and Data Structure",
            filename_meta={"year": 2025, "lecturer": "Dr. Lecturer A"},
            known_topics=["Sorting", "Graph Traversal", "Dynamic Programming"],
        )
    )
    assert tags.topic.value == "Graph Traversal"
    assert tags.year.value == "2025"
    assert tags.type.value in ("Essay", "Calculation", "Multiple choice")

    # Ambiguous / unmatched question should flag low_confidence (< 75)
    ambiguous = asyncio.run(
        adapter.classify_question_tags(
            question_text="Discuss the historical context of this course.",
            course_name="Algorithms",
            filename_meta={"year": 2024, "lecturer": "Dr. Lecturer B"},
            known_topics=["Sorting", "Graph Traversal"],
        )
    )
    assert ambiguous.topic.confidence < 75
    assert ambiguous.topic.low_confidence is True

    # Practice set generation fallback
    drafts = asyncio.run(
        adapter.generate_practice_questions(
            course_name="Algorithms",
            dossier={"avgWordCount": 38, "topTopics": ["Sorting", "Graph Traversal"]},
            topics=["Sorting", "Greedy"],
            count=3,
            corpus_questions=[extracted[0].text],
        )
    )
    assert len(drafts) == 3
    assert drafts[0].number_label == "Q1"

    # Semantic embeddings fallback + cosine similarity ranking
    vecs = asyncio.run(
        adapter.embed_texts(
            [
                "Explain Dijkstra shortest path algorithm on weighted graphs",
                "Shortest path in weighted graph using Dijkstra algorithm",
                "Normalize a relational SQL database schema into 3NF and BCNF",
            ]
        )
    )
    assert len(vecs) == 3
    sim_related = cosine_similarity(vecs[0], vecs[1])
    sim_unrelated = cosine_similarity(vecs[0], vecs[2])
    assert sim_related > sim_unrelated


def test_async_job_queue_and_processing_hub_ws_and_sse(client):
    async def sample_work(job_id: str) -> dict:
        await processing_hub.publish(
            "SourceStatusChanged",
            "algo",
            {"sourceId": "f1", "status": "done", "errorReason": None},
        )
        await processing_hub.publish(
            "QuestionsExtracted",
            "algo",
            {"sourceId": "f1", "count": 5},
        )
        await processing_hub.publish(
            "TagsNeedReview",
            "algo",
            {"sourceId": "f3", "questionId": "q-final-2024-4", "lowConfidenceTags": ["Topic"]},
        )
        await processing_hub.publish(
            "InsightsUpdated",
            "algo",
            {"updatedTypes": ["topic-map", "lecturer-dossier", "exam-prediction"]},
        )
        await processing_hub.publish(
            "ExportReady",
            "algo",
            {"jobId": job_id, "downloadUrl": f"/api/v1/workspaces/algo/export/{job_id}"},
        )
        return {"processed": True}

    job = asyncio.run(
        job_queue.run_job(
            workspace_id="algo",
            job_type="source_ingestion",
            work=sample_work,
        )
    )
    assert job.status == "completed"
    assert job.progress_pct == 100

    # Verify Job Polling Endpoint
    job_res = client.get(f"/api/v1/hubs/processing/jobs/{job.id}")
    assert job_res.status_code == 200
    assert job_res.json()["status"] == "completed"
    assert job_res.json()["resultPayload"]["processed"] is True

    # Verify SSE stream flushes all 5 PRD events
    sse_res = client.get("/api/v1/hubs/processing/stream?workspaceId=algo&once=true")
    assert sse_res.status_code == 200
    body = sse_res.text
    for ev_name in (
        "SourceStatusChanged",
        "QuestionsExtracted",
        "TagsNeedReview",
        "InsightsUpdated",
        "ExportReady",
    ):
        assert f"event: {ev_name}" in body

    # Verify WebSocket live event delivery
    with client.websocket_connect("/api/v1/hubs/processing?workspaceId=algo") as ws:
        asyncio.run(
            processing_hub.publish(
                "InsightsUpdated",
                "algo",
                {"updatedTypes": ["exam-prediction"]},
            )
        )
        msg = ws.receive_json()
        assert msg["event"] == "InsightsUpdated"
        assert msg["workspaceId"] == "algo"
        assert msg["updatedTypes"] == ["exam-prediction"]
