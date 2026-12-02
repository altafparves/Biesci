# [BE-05] Automated 5-Tag Question Classification, Low-Confidence Review Gate & Question Override API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement Automated 5-Tag Question Classification (`course`, `topic`, `year`, `lecturer`, `type`) with `< 75%` low-confidence human review gating and all 5 `/api/v1/workspaces/{wid}/questions` REST endpoints (PRD F4 / US4).

**Architecture:** A focused `classification_service.py` module handles AI-backed 5-tag classification + embedding, the `< 75` confidence threshold gate, parent `SourceFileModel` status reconciliation (`needs_review` → `done`), `ProcessingHub` event publishing (`TagsNeedReview`, `SourceStatusChanged`, `InsightsUpdated`), and filtered question queries/mutations. A thin FastAPI router (`backend/app/api/v1/questions.py`) exposes the 5 PRD Page 11 endpoints using existing `CamelModel` DTOs (`ExtractedQuestion`) and new request schemas (`backend/app/schemas/questions.py`).

**Tech Stack:** FastAPI, SQLModel/SQLAlchemy, Pydantic v2 (`CamelModel`), `MultiProviderAiAdapter` (OpenRouter Gemini 4 + `HeuristicAiEngine` failover), `ProcessingHub`, `pytest`.

**Spec:** GitHub Issue `#20` (`[BE-05] Automated 5-Tag Question Classification, <75% Low-Confidence Review Gate & Question Override API (F4)`), PRD Section 3 (F4), Section 4.4 (US4), Section II (Page 11 `{wid}/questions`).

## Global Constraints

- 3-tier Git workflow: work on `feat/be-05-question-classification-review` branched from `dev`; open PR into `dev`; never push to `main`; never include AI `Co-Authored-By` trailers.
- Confidence threshold is strictly `CONFIDENCE_THRESHOLD = 75`: any tag with `confidence < 75` gets `low_confidence = True` and `confirmed = False`; questions with all 5 tags `>= 75` are automatically `confirmed = True`.
- Inline tag override (`PATCH .../tags`) sets edited tag `confidence = 100`, `low_confidence = False`, `confirmed = True`, and transitions parent `SourceFileModel.status` from `needs_review` to `done` once all questions on that source are confirmed.
- All JSON keys use camelCase via `CamelModel` to match `src/lib/types.ts` (`ExtractedQuestion`, `QuestionTags`, `QuestionTag`).
- All tests must run offline in CI using isolated SQLite `tmp_path` databases and heuristic AI fallback.

## Review Focus

1. **Cross-workspace question isolation** (calling `GET`, `PATCH`, `PATCH /tags`, or `POST /tags/confirm` for `q-final-2024-4` under `/workspaces/db/questions/...` instead of `algo`): must return `404 Not Found` and never mutate the question. (Pinned in Task 2 tests.)
2. **Multi-question source file partial review** (a `SourceFileModel` with 2 unconfirmed questions — confirming only the first must leave the parent file in `needs_review`; confirming the second must transition it to `done`): prevents premature `needs_review` → `done` transitions. (Pinned in Task 1 & Task 2 tests.)
3. **Partial tag edit when another tag is still low-confidence** (editing `lecturer` while `topic` is still `< 75%` low-confidence): must update `lecturer` to `100%` confirmed while keeping the question unconfirmed and parent file `needs_review` until the low-confidence tag is edited or confirmed. (Pinned in Task 1 tests.)
4. **Blank/whitespace-only tag or question text override** (`PATCH /questions/{qid}` with `text: "   "` or `PATCH /tags` with `topic: ""`): must return `422 Unprocessable Entity` / `400 Bad Request` rather than saving empty strings. (Pinned in Task 2 tests.)
5. **Non-existent workspace on list or detail endpoints** (`/api/v1/workspaces/does-not-exist/questions`): must return `404 Not Found` rather than an empty `200 []`. (Pinned in Task 2 tests.)

---

## File Structure

- Create: `backend/app/schemas/questions.py` — `PatchQuestionRequest`, `PatchQuestionTagsRequest` (`CamelModel`).
- Create: `backend/app/services/classification_service.py` — 5-tag classification + `< 75%` gate, question filtering, tag override, tag confirmation, parent `SourceFileModel` status reconciliation, and `ProcessingHub` event emissions.
- Create: `backend/app/api/v1/questions.py` — FastAPI router implementing all 5 `/workspaces/{workspace_id}/questions*` endpoints.
- Modify: `backend/app/main.py` — include `questions_router` under `/api/v1`.
- Create: `backend/tests/test_be05_questions_and_tag_review.py` — unit and API integration tests for classification, threshold gating, filtering, tag editing, confirmation, isolation, and parent file status transitions.

---

### Task 1: 5-Tag Classification Service, Threshold Gate & Review State Transitions

**Files:**
- Create: `backend/app/schemas/questions.py`
- Create: `backend/app/services/classification_service.py`
- Test: `backend/tests/test_be05_questions_and_tag_review.py`

**Interfaces:**
- Consumes:
  - `app.infrastructure.ai.get_ai_adapter`, `MultiProviderAiAdapter`
  - `app.infrastructure.db.models` (`WorkspaceModel`, `SourceFileModel`, `QuestionModel`, `QuestionTagModel`)
  - `app.schemas.domain.ExtractedQuestion`, `CamelModel`
  - `app.services.workspace_service.hydrate_question_dto`
  - `app.worker.hub.processing_hub`
- Produces:
  - `CONFIDENCE_THRESHOLD = 75`
  - `PatchQuestionRequest(CamelModel)` (`text: Optional[str] = None`, `number_label: Optional[str] = None`)
  - `PatchQuestionTagsRequest(CamelModel)` (`course`, `topic`, `year`, `lecturer`, `type` all `Optional[str] = None`)
  - `async def classify_and_persist_question_tags(session: Session, *, workspace: WorkspaceModel, source: SourceFileModel, question: QuestionModel, known_topics: Optional[list[str]] = None, ai_adapter: Optional[MultiProviderAiAdapter] = None) -> ExtractedQuestion`
  - `list_questions_service(session: Session, workspace_id: str, *, topic: Optional[str] = None, year: Optional[str] = None, lecturer: Optional[str] = None, question_type: Optional[str] = None, needs_review: Optional[bool] = None, source_id: Optional[str] = None) -> list[ExtractedQuestion]`
  - `get_question_service(session: Session, workspace_id: str, question_id: str) -> Optional[ExtractedQuestion]`
  - `patch_question_service(session: Session, workspace_id: str, question_id: str, body: PatchQuestionRequest) -> Optional[ExtractedQuestion]`
  - `async def patch_question_tags_service(session: Session, workspace_id: str, question_id: str, body: PatchQuestionTagsRequest) -> Optional[ExtractedQuestion]`
  - `async def confirm_question_tags_service(session: Session, workspace_id: str, question_id: str) -> Optional[ExtractedQuestion]`

- [ ] **Step 1: Write failing unit tests in `backend/tests/test_be05_questions_and_tag_review.py`**

Tests to include:
- `test_classification_gate_auto_confirms_high_confidence_and_flags_low_confidence(client)`:
  - Creates a workspace and a `SourceFileModel`, inserts 2 questions:
    1. A clear Sorting/Merge Sort question (all 5 tags `>= 75`) -> asserts `confirmed is True`, all 5 tags have `lowConfidence is None`, `embedding` is populated.
    2. An ambiguous question (`"Discuss the historical context of this course."`, topic confidence `< 75`) -> asserts `confirmed is False`, `tags.topic.lowConfidence is True`, parent `SourceFileModel.status == "needs_review"`, and `ProcessingHub` recorded `TagsNeedReview`.
- `test_partial_tag_edit_and_multi_question_source_transition(client)`:
  - Adds a second unconfirmed question to a `needs_review` source file.
  - Edits only `lecturer` on the first question while `topic` is still low-confidence -> asserts `lecturer.confidence == 100`, question stays `confirmed is False`, parent file stays `needs_review`.
  - Edits `topic` on the first question -> asserts first question becomes `confirmed is True`, but parent file stays `needs_review` because the second question is still unconfirmed.
  - Confirms the second question -> asserts parent file transitions to `done` and `ProcessingHub` emits `SourceStatusChanged` and `InsightsUpdated`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be05_questions_and_tag_review.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'app.services.classification_service'`).

- [ ] **Step 3: Implement `backend/app/schemas/questions.py` and `backend/app/services/classification_service.py`**

- `PatchQuestionRequest` and `PatchQuestionTagsRequest` validate non-blank strings when provided (using Pydantic `field_validator`).
- `classify_and_persist_question_tags`: runs `ai_adapter.classify_question_tags(...)` and `ai_adapter.embed_query(...)` (when embedding missing), applies `CONFIDENCE_THRESHOLD = 75`, upserts all 5 `QuestionTagModel` rows, sets `question.confirmed`, updates `source.status` (`"needs_review"` if low-confidence else reconciles), and publishes `ProcessingHub` events.
- `patch_question_tags_service`: updates supplied tags to `confidence=100, low_confidence=False, confirmed=True`, updates `question.confirmed` when all tags are confirmed & non-low-confidence, reconciles parent `SourceFileModel.status`, updates workspace activity, and publishes `SourceStatusChanged` + `InsightsUpdated` on transition.
- `confirm_question_tags_service`: marks all tags on the question `low_confidence=False, confirmed=True` and `question.confirmed=True`, reconciles parent `SourceFileModel.status`, updates workspace activity, and publishes `SourceStatusChanged` + `InsightsUpdated` on transition.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be05_questions_and_tag_review.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/questions.py backend/app/services/classification_service.py backend/tests/test_be05_questions_and_tag_review.py
git commit -m "feat(be): add 5-tag classification service and low-confidence review gate"
```

---

### Task 2: Questions & Tag Review REST Endpoints (`/api/v1/workspaces/{wid}/questions*`)

**Files:**
- Create: `backend/app/api/v1/questions.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_be05_questions_and_tag_review.py`

**Interfaces:**
- Consumes: `app.schemas.questions.*`, `app.services.classification_service.*`, `app.schemas.domain.ExtractedQuestion`
- Produces:
  - `GET /api/v1/workspaces/{workspace_id}/questions` (query: `topic`, `year`, `lecturer`, `type`, `needsReview`, `sourceId`)
  - `GET /api/v1/workspaces/{workspace_id}/questions/{question_id}`
  - `PATCH /api/v1/workspaces/{workspace_id}/questions/{question_id}`
  - `PATCH /api/v1/workspaces/{workspace_id}/questions/{question_id}/tags`
  - `POST /api/v1/workspaces/{workspace_id}/questions/{question_id}/tags/confirm`

- [ ] **Step 1: Write failing API integration tests in `backend/tests/test_be05_questions_and_tag_review.py`**

Tests to include:
- `test_list_and_filter_seeded_algo_questions(client)`:
  - `GET /api/v1/workspaces/algo/questions?needsReview=true` returns `[q-final-2024-4]` with `tags.topic.value == "Graph Traversal"`, `confidence == 62`, `lowConfidence is True`.
  - `GET /api/v1/workspaces/algo/questions?topic=Sorting` returns `[q-final-2025-1]`.
  - `GET /api/v1/workspaces/algo/questions?year=2025&type=Calculation` returns `[q-midterm-2025-2]`.
  - `GET /api/v1/workspaces/algo/questions?lecturer=Dr.%20Lecturer%20B&sourceId=f3` returns `[q-final-2024-4]`.
  - `GET /api/v1/workspaces/algo/questions/q-final-2024-4` returns single detail.
  - `GET /api/v1/workspaces/nonexistent/questions` returns `404`.
  - Cross-workspace isolation: `GET /api/v1/workspaces/db/questions/q-final-2024-4` returns `404`.
- `test_patch_question_text_and_reject_blank_payload(client)`:
  - `PATCH /api/v1/workspaces/algo/questions/q-final-2025-1` updates `text` and `numberLabel`.
  - `PATCH /api/v1/workspaces/algo/questions/q-final-2025-1` with `{"text": "   "}` returns `422`.
- `test_patch_tags_and_confirm_transitions_final_2024_png_to_done(client)`:
  - Calls `PATCH /api/v1/workspaces/algo/questions/q-final-2024-4/tags` with `{"topic": "Shortest Paths"}` -> asserts `200`, `tags.topic.value == "Shortest Paths"`, `confidence == 100`, `lowConfidence is None`, `confirmed is True`.
  - Calls `GET /api/v1/workspaces/algo` -> asserts `ready == 11`, `needsReview == 0`, and `Final_2024.png` has `status == "done"`.
  - Verifies `POST /api/v1/workspaces/algo/questions/q-final-2024-4/tags/confirm` on a fresh seeded client also clears `lowConfidence`, confirms the question, and updates `algo` to `ready == 11, needsReview == 0`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be05_questions_and_tag_review.py -v`
Expected: FAIL (`404 Not Found` on `/api/v1/workspaces/algo/questions`).

- [ ] **Step 3: Implement `backend/app/api/v1/questions.py` and wire router in `backend/app/main.py`**

- Implement all 5 endpoints with `_require_workspace` check and `404` for missing workspace or question.
- Use `Query(default=None, alias="type")`, `Query(default=None, alias="needsReview")`, `Query(default=None, alias="sourceId")` so camelCase query parameters match PRD Page 11 exactly.
- Register `questions_router` in `backend/app/main.py` under `/api/v1`.

- [ ] **Step 4: Run full backend and frontend verification**

Run:
```bash
PYTHONPATH=backend backend/.venv/bin/python -m compileall backend/app backend/tests
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v
npm run lint && npx next typegen && npx tsc --noEmit && npm run build
```
Expected: All backend tests pass, compileall succeeds, and frontend lint/typecheck/build pass cleanly.

- [ ] **Step 5: Commit, push branch, and open PR to `dev`**

```bash
git add backend/app/api/v1/questions.py backend/app/main.py backend/tests/test_be05_questions_and_tag_review.py docs/superpowers/plans/2026-12-02-be-05-question-classification-review.md
git commit -m "feat(be): [BE-05] implement 5-tag confidence classification and low-confidence tag review API (Closes #20)"
git push -u origin feat/be-05-question-classification-review
gh pr create --base dev --head feat/be-05-question-classification-review \
  --title "feat(be): [BE-05] Automated 5-Tag Classification & Low-Confidence Tag Review API (F4)" \
  --body "Closes #20"
```

