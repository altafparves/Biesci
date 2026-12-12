"""Guardrail: documents that are not exam papers (reports, briefs, ...) must not become 'questions'."""

import asyncio
import os
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.services.exam_paper_check import NOT_EXAM_MESSAGE, assess_exam_paper

EXAM_EN = """Universitas Gadjah Mada - Department of Electrical and Information Engineering
FINAL EXAM - Data Engineering - 2024
Time: 120 minutes. Closed book. Answer all questions.
Question 1 [20 pts] Explain the difference between ETL and ELT and when each is preferable.
Question 2 [30 pts] Design a star schema for an e-commerce company and justify the grain.
Question 3 [25 pts] A streaming job uses tumbling windows. Compare tumbling and sliding windows.
Question 4 [25 pts] Choose the correct statement about slowly changing dimensions.
a) Type 1 keeps history b) Type 2 adds a new row c) Type 3 drops the key d) None of these
"""

EXAM_ID = """UJIAN AKHIR SEMESTER GASAL 2025
Mata Kuliah: Rekayasa Data. Waktu: 90 menit. Sifat: tutup buku.
Jawablah semua soal berikut dengan jelas.
1. (20 poin) Jelaskan perbedaan data warehouse dan data lake beserta contoh penggunaannya.
2. (30 poin) Rancanglah skema bintang untuk sistem penjualan toko daring.
3. (25 poin) Jelaskan konsep partisi pada penyimpanan data berskala besar.
"""

DESIGN_BRIEF = """Design Brief: FreshBar Inventory Platform
Project Overview
Independent coffee shops manage fast-moving perishable ingredients across daily shift handovers.
During peak service hours, baristas focus on beverage preparation and have limited time for manual stock checks.
Problem Context and Use Case
FreshBar addresses five recurring problems in stock tracking and waste reduction for small cafes.
Requirements
The team must analyse the users, define the scope, and describe the data entities and API endpoints.
Deliverables
Submit a design report in PDF format covering the introduction, the system design, and a conclusion.
Assessment rubric: clarity of problem statement, quality of the design system, and consistency of the report.
"""

RESEARCH_REPORT = """Abstract
This report studies caching strategies for data pipelines and summarises the main findings.
1. Introduction
Caching is widely used in data engineering to reduce latency.
2. Literature Review
Earlier work on caching is summarised here with a focus on streaming systems and batch systems.
3. Methodology
We benchmarked three caching layers on a synthetic workload.
4. Conclusion
Caching improves throughput in most cases.
References
[1] A. Author, Caching in Pipelines, 2021.
[2] B. Author, Streaming Systems, 2020.
"""


def test_real_exam_papers_are_accepted():
    assert assess_exam_paper(EXAM_EN, "UAS_Data_Engineering_2024.pdf").is_exam is True
    assert assess_exam_paper(EXAM_ID, "soal_rekayasa_data.pdf").is_exam is True


def test_design_brief_and_report_are_rejected():
    assert assess_exam_paper(DESIGN_BRIEF, "Design_Brief_Report.pdf").is_exam is False
    assert assess_exam_paper(RESEARCH_REPORT, "caching-report.pdf").is_exam is False


def test_rejection_carries_a_helpful_reason():
    verdict = assess_exam_paper(DESIGN_BRIEF, "Design_Brief_Report.pdf")
    assert verdict.reason == NOT_EXAM_MESSAGE
    assert "exam" in NOT_EXAM_MESSAGE.lower()


def test_unreadable_or_short_text_is_not_rejected():
    # Scans have no text layer; tiny fixtures are too short to judge. Never reject on a guess.
    assert assess_exam_paper("", "scan.png").is_exam is None
    assert assess_exam_paper("Question one explain merge sort complexity analysis carefully", "Final_2025.pdf").is_exam is None


def test_an_exam_that_mentions_report_words_is_still_accepted():
    exam_with_report_words = EXAM_EN + "Question 5 [10 pts] Write a short report with an introduction, a conclusion and references.\n"
    assert assess_exam_paper(exam_with_report_words, "UAS_Data_Engineering_2024.pdf").is_exam is True


# --- through the API -----------------------------------------------------------------------------


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_guardrail.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["LOCAL_STORAGE_DIR"] = str(tmp_path / "storage")
    from app.infrastructure.ai import HeuristicAiEngine
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.infrastructure.storage import get_file_storage
    from app.main import create_app

    monkeypatch.setattr(get_file_storage(), "_local_root", tmp_path / "files")
    monkeypatch.setattr(get_file_storage(), "_get_supabase", lambda: None)
    monkeypatch.setattr("app.services.ingestion_service.get_ai_adapter", lambda: HeuristicAiEngine())
    reset_engine_for_tests(f"sqlite:///{db_file}")
    with TestClient(create_app()) as test_client:
        yield test_client


def _upload(client, files):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": "guard@example.com", "password": "Password12345", "fullName": "Student"},
    )
    h = {"Authorization": f"Bearer {res.json()['accessToken']}"}
    ws = client.post("/api/v1/workspaces", json={"name": "Data Engineering", "fileNames": []}, headers=h).json()["id"]
    up = client.post(
        f"/api/v1/workspaces/{ws}/sources",
        files=[("files", (name, b"%PDF-1.4 " + text.encode(), "application/pdf")) for name, text in files],
        headers=h,
    )
    assert up.status_code == 202, up.text
    listed = client.get(f"/api/v1/workspaces/{ws}/sources", headers=h).json()
    return {f["name"]: f for f in listed["files"]}, h, ws


def test_upload_rejects_a_report_and_accepts_an_exam(client):
    files, h, ws = _upload(client, [("Design_Brief_Report.pdf", DESIGN_BRIEF), ("UAS_Data_Engineering_2024.pdf", EXAM_EN)])
    assert files["Design_Brief_Report.pdf"]["status"] == "failed"
    assert files["Design_Brief_Report.pdf"]["errorReason"] == NOT_EXAM_MESSAGE
    assert files["UAS_Data_Engineering_2024.pdf"]["status"] in ("done", "needs_review")
    questions = client.get(f"/api/v1/workspaces/{ws}/questions", headers=h).json()
    assert questions, "the real exam should still produce questions"
    assert not any("FreshBar" in q["text"] for q in questions), "the report must not leak into the question bank"


def test_existing_fake_exam_fixtures_still_upload(client):
    files, _, _ = _upload(
        client,
        [("Final_2025.pdf", "Question one explain merge sort complexity analysis carefully")],
    )
    assert files["Final_2025.pdf"]["status"] in ("done", "needs_review")


# --- the model itself says "not an exam" ---------------------------------------------------------


class _FakeCompletions:
    def __init__(self, content):
        self.content = content

    async def create(self, **_kwargs):
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def _adapter_returning(content):
    from app.infrastructure.ai.multi_provider import MultiProviderAiAdapter, ProviderTarget

    adapter = MultiProviderAiAdapter()
    client = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions(content)))
    target = ProviderTarget(name="fake", client=client, vision_model="v", reasoning_model="r")
    adapter.get_provider_chain = lambda: [target]  # type: ignore[method-assign]
    return adapter


def _extract(adapter, text):
    return asyncio.run(
        adapter.extract_questions_from_document(
            file_bytes=b"%PDF", filename="doc.pdf", mime_type="application/pdf", raw_text=text
        )
    )


def test_model_saying_not_an_exam_yields_no_questions_and_no_heuristic_fallback():
    adapter = _adapter_returning('{"isExamPaper": false, "questions": []}')
    assert _extract(adapter, DESIGN_BRIEF) == []


def test_model_questions_are_still_returned_for_an_exam():
    payload = '{"isExamPaper": true, "questions": [{"questionNumber": 1, "text": "Explain ETL."}]}'
    questions = _extract(_adapter_returning(payload), EXAM_EN)
    assert [q.text for q in questions] == ["Explain ETL."]


def test_empty_extraction_marks_the_file_failed(client, monkeypatch):
    class _EmptyAi:
        async def extract_questions_from_document(self, **_kwargs):
            return []

        async def embed_texts(self, texts):
            return []

    monkeypatch.setattr("app.services.ingestion_service.get_ai_adapter", lambda: _EmptyAi())
    files, _, _ = _upload(client, [("Notes.pdf", EXAM_EN)])
    assert files["Notes.pdf"]["status"] == "failed"
    assert files["Notes.pdf"]["errorReason"] == NOT_EXAM_MESSAGE
