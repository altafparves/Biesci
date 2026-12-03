# [BE-07] Style-Matched Practice Set Generator, Hidden Answer Gate & Self-Report Rating API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the corpus-calibrated Style-Matched Practice Set Generator (F9 / US9) and the Hidden Model Answer Gate & 1-Tap Self-Report Rating API (F10 / US10) under `/api/v1/workspaces/{wid}/practice-sets/*` (PRD Page 11).

**Architecture:** A focused `practice_service.py` module resolves the workspace's active lecturer dossier (or averaged workspace dossier), target topics (requested `topics[]` or weighted by `topTopics` + `PredictedQuestionModel` ranks), and corpus questions, then delegates generation to `ILlmService.generate_practice_questions(...)` via `MultiProviderAiAdapter` (`google/gemini-4-argon` primary with automatic failover to `HeuristicAiEngine`), guarantees exact requested `count` (`1..20`), and persists `PracticeSetModel` + `PracticeItemModel` rows. A thin FastAPI router (`backend/app/api/v1/practice_sets.py`) exposes all 5 endpoints with Pydantic `CamelModel` DTOs and emits `InsightsUpdated` on generation.

**Tech Stack:** FastAPI, SQLModel/SQLAlchemy, Pydantic v2 (`CamelModel`), `MultiProviderAiAdapter` (OpenRouter `google/gemini-4-argon` + `HeuristicAiEngine` failover), `ProcessingHub`, `pytest`.

**Spec:** GitHub Issue `#23` (`[BE-07] Style-Matched Practice Set Generator (F9), Hidden Answer Gate & Self-Report Rating API (F10)`), PRD Section 3 (F9, F10), Section 4.9–4.10 (US9, US10), Section II (Page 11 `{wid}/practice-sets`).

## Global Constraints

- 3-tier Git workflow: work on `feat/be-07-practice-sets-generator` branched from `dev`; open PR into `dev`; never push to `main`; never include AI `Co-Authored-By` trailers.
- `count` must be bounded `1 <= count <= 20`; out-of-range values return `422 Unprocessable Entity`.
- Generated items are numbered `Q1`..`Q{count}` with initial `rating = "unrated"` and must always match the exact requested `count` even if an upstream LLM returns fewer/more drafts.
- Valid self-report ratings are strictly `"understood" | "unsure" | "not_yet" | "unrated"` (`SelfReportRating`); invalid values return `422`.
- All API JSON keys use camelCase via `CamelModel` matching `src/lib/types.ts` (`PracticeQuestion`, `PracticeTable`, `PracticeChoice`, `SelfReportRating`).
- Automated tests must run offline and deterministically in CI (injecting heuristic adapter) while production routes use `get_ai_adapter()` (OpenRouter `google/gemini-4-argon` when `OPENROUTER_API_KEY` is configured).

## Review Focus

1. **Out-of-range `count` (`0`, `-1`, `21`) or invalid `rating` (`"perfect"`)**: Pydantic validation must reject with `422 Unprocessable Entity` before touching the DB or calling the LLM. (Pinned in Task 2 tests.)
2. **Upstream LLM returning fewer or more items than requested `count`**: `practice_service` must trim excess drafts or top-up missing items using `HeuristicAiEngine` so the persisted set always has exactly `count` items labeled `Q1..Q{count}`. (Pinned in Task 1 tests.)
3. **Cross-workspace isolation on `{psid}`, `items/{iid}/answer`, and `items/{iid}/rating`**: accessing an `algo` practice set or item (`p1`) via `/api/v1/workspaces/db/practice-sets/...` must return `404 Not Found` and never leak answers or mutate ratings. (Pinned in Task 2 tests.)
4. **Empty workspace with no dossiers, predictions, or questions** (e.g., `untitled` workspace): `POST /practice-sets` must still succeed gracefully using fallback course-name topics without crashing on empty dossier/prediction lists. (Pinned in Task 1 tests.)
5. **Non-MCQ vs MCQ `correctChoiceId` in `GET .../items/{iid}/answer`**: MCQ items return the `id` of the choice with `isCorrect: true` (e.g. `"b"` for seeded `p1`); essay/table items return `correctChoiceId: null`. (Pinned in Task 2 tests.)

---

## File Structure

- Create: `backend/app/schemas/practice.py` — `GeneratePracticeSetRequest`, `PracticeSetResponse`, `PracticeAnswerResponse`, `UpdatePracticeRatingRequest`, `UpdatePracticeRatingResponse` (`CamelModel`).
- Create: `backend/app/services/practice_service.py` — dossier & topic resolver, corpus-calibrated generation + exact-count normalization, persistence, list/get sets, hidden answer lookup, and self-report rating update with `ratedCount`/`totalCount`.
- Create: `backend/app/api/v1/practice_sets.py` — FastAPI router implementing all 5 `/workspaces/{workspace_id}/practice-sets*` endpoints.
- Modify: `backend/app/main.py` — include `practice_sets_router` under `/api/v1`.
- Create: `backend/tests/test_be07_practice_sets.py` — unit and API integration tests for generation calibration, exact-count guarantee, hidden answer gate, self-report ratings, validation, and isolation.

---

### Task 1: Corpus-Calibrated Practice Service (`practice_service.py`) & Schemas

**Files:**
- Create: `backend/app/schemas/practice.py`
- Create: `backend/app/services/practice_service.py`
- Test: `backend/tests/test_be07_practice_sets.py`

**Interfaces:**
- Consumes:
  - `app.infrastructure.ai` (`MultiProviderAiAdapter`, `HeuristicAiEngine`, `GeneratedPracticeDraft`, `get_ai_adapter`)
  - `app.infrastructure.db.models` (`WorkspaceModel`, `ExamContextModel`, `LecturerDossierModel`, `PredictedQuestionModel`, `QuestionModel`, `PracticeSetModel`, `PracticeItemModel`)
  - `app.schemas.domain` (`CamelModel`, `PracticeQuestion`, `PracticeTable`, `PracticeChoice`, `SelfReportRating`)
  - `app.worker.hub.processing_hub`
- Produces:
  - `GeneratePracticeSetRequest(CamelModel)`: `count: int = Field(default=5, ge=1, le=20)`, `topics: list[str] = Field(default_factory=list)`
  - `PracticeSetResponse(CamelModel)`: `id`, `workspace_id`, `title`, `target_topics`, `count`, `created_at`, `items: list[PracticeQuestion]`
  - `PracticeAnswerResponse(CamelModel)`: `id`, `number_label`, `model_answer`, `correct_choice_id: Optional[str] = None`
  - `UpdatePracticeRatingRequest(CamelModel)`: `rating: SelfReportRating`
  - `UpdatePracticeRatingResponse(CamelModel)`: `item: PracticeQuestion`, `rated_count: int`, `total_count: int`
  - `resolve_generation_profile(session: Session, workspace_id: str, requested_topics: list[str]) -> tuple[Optional[dict[str, Any]], list[str], list[str]]`
  - `async def generate_practice_set_service(session: Session, workspace_id: str, body: GeneratePracticeSetRequest, *, ai_adapter: Optional[MultiProviderAiAdapter] = None) -> Optional[PracticeSetResponse]`
  - `list_practice_sets_service(session: Session, workspace_id: str) -> list[PracticeSetResponse]`
  - `get_practice_set_service(session: Session, workspace_id: str, practice_set_id: str) -> Optional[PracticeSetResponse]`
  - `get_practice_item_answer_service(session: Session, workspace_id: str, item_id: str) -> Optional[PracticeAnswerResponse]`
  - `update_practice_item_rating_service(session: Session, workspace_id: str, item_id: str, rating: SelfReportRating) -> Optional[UpdatePracticeRatingResponse]`

- [ ] **Step 1: Write failing unit tests for `practice_service.py` in `backend/tests/test_be07_practice_sets.py`**

Tests to include:
- `test_resolve_profile_and_generate_exact_count_scoped_to_topics(client)`:
  - Calls `generate_practice_set_service(session, "algo", GeneratePracticeSetRequest(count=6, topics=["Sorting", "Greedy"]), ai_adapter=_heuristic_adapter())`.
  - Asserts `result.count == 6`, `len(result.items) == 6`, labels are `Q1..Q6`, every item's `topic` is in `{"Sorting", "Greedy"}`, every item has `rating == "unrated"`, and `model_answer` is non-empty.
- `test_generate_tops_up_when_llm_returns_fewer_drafts_and_handles_empty_workspace(client)`:
  - Stubs an adapter whose `generate_practice_questions` returns only 2 drafts when `count=5` -> asserts `practice_service` tops up to exactly `5` items (`Q1..Q5`).
  - Generates a 3-question set on empty `"untitled"` workspace -> asserts `count == 3` with no error.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be07_practice_sets.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'app.services.practice_service'`).

- [ ] **Step 3: Implement `backend/app/schemas/practice.py` and `backend/app/services/practice_service.py`**

- `resolve_generation_profile`:
  - Loads `ExamContextModel` and `LecturerDossierModel` rows for `workspace_id`. Matches the active context lecturer's dossier (case-insensitively), or averages `avg_word_count` / `question_types` across all workspace dossiers if no specific lecturer matches.
  - Target topics: uses cleaned non-blank `requested_topics` when provided; otherwise merges `PredictedQuestionModel.topic` (ordered by rank) + dossier `top_topics`, falling back to `[workspace.name]`.
  - Collects up to 15 corpus question texts from `QuestionModel` as style exemplars.
- `generate_practice_set_service`:
  - Calls `adapter.generate_practice_questions(course_name=ws.name, dossier=dossier_dict, topics=target_topics, count=body.count, corpus_questions=corpus_questions)`.
  - Normalizes draft count: trims if `> body.count`, tops up with `HeuristicAiEngine().generate_practice_questions(...)` if `< body.count`, re-numbers `Q1..Q{count}`.
  - Persists `PracticeSetModel` and `PracticeItemModel` rows, updates `ws.last_activity_at` / `last_activity_label = "Just now"`, commits, publishes `InsightsUpdated` (`{"updatedTypes": ["practice-set"]}`), and returns `PracticeSetResponse`.
- `get_practice_item_answer_service`: enforces `item.workspace_id == workspace_id`, finds `correct_choice_id` from `item.choices_data` where `isCorrect` or `is_correct` is truthy.
- `update_practice_item_rating_service`: updates `item.rating`, commits, computes `rated_count` (`rating != "unrated"`) and `total_count` across the item's `practice_set_id`, and returns `UpdatePracticeRatingResponse`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be07_practice_sets.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/practice.py backend/app/services/practice_service.py backend/tests/test_be07_practice_sets.py
git commit -m "feat(be): add corpus-calibrated PracticeSet generator service and schemas"
```

---

### Task 2: Practice Sets REST Endpoints (`/api/v1/workspaces/{wid}/practice-sets*`) & Full Verification

**Files:**
- Create: `backend/app/api/v1/practice_sets.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_be07_practice_sets.py`

**Interfaces:**
- Consumes: `app.schemas.practice.*`, `app.services.practice_service.*`
- Produces:
  - `POST /api/v1/workspaces/{workspace_id}/practice-sets` (`201 Created`) -> `PracticeSetResponse`
  - `GET /api/v1/workspaces/{workspace_id}/practice-sets` (`200 OK`) -> `list[PracticeSetResponse]`
  - `GET /api/v1/workspaces/{workspace_id}/practice-sets/items/{item_id}/answer` (`200 OK`) -> `PracticeAnswerResponse`
  - `PUT /api/v1/workspaces/{workspace_id}/practice-sets/items/{item_id}/rating` (`200 OK`) -> `UpdatePracticeRatingResponse`
  - `GET /api/v1/workspaces/{workspace_id}/practice-sets/{practice_set_id}` (`200 OK`) -> `PracticeSetResponse`

- [ ] **Step 1: Write failing API integration tests in `backend/tests/test_be07_practice_sets.py`**

Tests to include:
- `test_post_and_get_practice_sets_endpoints(client, monkeypatch)`:
  - Monkeypatches `get_ai_adapter` in `practice_service` to `_heuristic_adapter()` for fast offline CI execution.
  - `POST /api/v1/workspaces/algo/practice-sets` with `{"count": 5, "topics": ["Sorting", "Greedy"]}` -> asserts `201 Created`, `count == 5`, `len(items) == 5`, `workspaceId == "algo"`.
  - `GET /api/v1/workspaces/algo/practice-sets` -> returns latest generated set first alongside seeded `"ps-algo-default"`.
  - `GET /api/v1/workspaces/algo/practice-sets/{psid}` -> returns the specific set and its 5 items.
  - `POST` with `{"count": 0}` or `{"count": 21}` -> returns `422`.
  - Missing workspace -> returns `404`.
- `test_hidden_answer_gate_and_self_report_rating_endpoints(client)`:
  - `GET /api/v1/workspaces/algo/practice-sets/items/p1/answer` -> asserts `200`, `id == "p1"`, `numberLabel == "Q1"`, `correctChoiceId == "b"`, non-empty `modelAnswer`.
  - Non-MCQ item (`p2` or essay item) -> `correctChoiceId is None`.
  - `PUT /api/v1/workspaces/algo/practice-sets/items/p1/rating` with `{"rating": "understood"}` -> asserts `200`, `item.rating == "understood"`, `ratedCount >= 1`, `totalCount == 8`.
  - `PUT` with `{"rating": "unsure"}` on `p2` -> `ratedCount` increments by 1.
  - `PUT` with invalid `{"rating": "perfect"}` -> `422`.
  - Cross-workspace isolation: `GET /api/v1/workspaces/db/practice-sets/items/p1/answer` and `PUT /api/v1/workspaces/db/practice-sets/items/p1/rating` -> both `404`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be07_practice_sets.py -v`
Expected: FAIL (`404 Not Found` on `/api/v1/workspaces/algo/practice-sets`).

- [ ] **Step 3: Implement `backend/app/api/v1/practice_sets.py` and wire router in `backend/app/main.py`**

- Register `/items/{item_id}/answer` and `/items/{item_id}/rating` before `/{practice_set_id}` to avoid path-parameter ambiguity.
- Validate workspace existence (`_require_workspace`) on all 5 routes; return `404` when workspace, practice set, or item is not found in that workspace.
- Include `practice_sets_router` in `backend/app/main.py` under `/api/v1`.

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
git add backend/app/api/v1/practice_sets.py backend/app/main.py backend/tests/test_be07_practice_sets.py docs/superpowers/plans/2026-12-02-be-07-practice-sets-generator.md
git commit -m "feat(be): [BE-07] implement style-matched Practice Set generator and self-report rating API (Closes #23)"
git push -u origin feat/be-07-practice-sets-generator
gh pr create --base dev --head feat/be-07-practice-sets-generator \
  --title "feat(be): [BE-07] Style-Matched Practice Set Generator (F9) & Self-Report API (F10)" \
  --body "Closes #23"
```
