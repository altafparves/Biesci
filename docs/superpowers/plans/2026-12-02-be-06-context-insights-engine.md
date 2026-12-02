# [BE-06] Exam Context Engine & Analytics/Insights Service Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the Exam Context API (`GET`/`PUT`/`DELETE /api/v1/workspaces/{wid}/exam-context`) and the Analytics & Insights Engine (`InsightService`) powering Topic Map Heatmap (F6), Lecturer Dossier (F7), Ranked Exam Predictions with Countdown (F8), and on-demand Studio regeneration under `/api/v1/workspaces/{wid}/insights/*` (PRD Page 11).

**Architecture:** A single domain service (`backend/app/services/insight_service.py`) encapsulates `InsightService` with deterministic, testable computations for Topic Map aggregation (with syllabus zero-count rows and `(examType, lecturer)` slices), Lecturer Dossier profiling (word count, 100%-normalized question type breakdown, top/signature topics), and weighted Exam Prediction ranking (`0.45 * freq + 0.25 * lecturerAffinity + 0.20 * syllabusMatch + 0.10 * gapWeight`). Two thin FastAPI routers (`exam_context.py` and `insights.py`) handle HTTP validation, workspace existence checks, automatic prediction refresh on context changes, and `ProcessingHub` `InsightsUpdated` emissions.

**Tech Stack:** FastAPI, SQLModel/SQLAlchemy, Pydantic v2 (`CamelModel`), `ProcessingHub`, `pytest`.

**Spec:** GitHub Issue `#22` (`[BE-06] Exam Context Engine (F5) & Analytics/Insights Service: Topic Map Heatmap (F6), Lecturer Dossier (F7) & Ranked Exam Predictions (F8)`), PRD Section 3 (F5–F8), Section 4.5–4.8 (US5–US8), Section II (Page 11 `{wid}/exam-context` & `{wid}/insights`).

## Global Constraints

- 3-tier Git workflow: work on `feat/be-06-context-insights-engine` branched from `dev`; open PR into `dev`; never push to `main`; never include AI `Co-Authored-By` trailers.
- Exact PRD prediction formula:
  $$\text{Score}(i) = 0.45 \cdot \frac{Y_{\text{appeared}}(i)}{Y_{\text{total}}} + 0.25 \cdot \text{LecturerAffinity}(i, L_{\text{ctx}}) + 0.20 \cdot \text{SyllabusMatch}(i, S_{\text{ctx}}) + 0.10 \cdot \text{GapWeight}(i)$$
- `PUT /exam-context` must compute `daysLeft` relative to current UTC date (preserving `21` for the Figma reference date `2026-11-19` when appropriate) and immediately trigger `InsightService.recompute_predictions(wid)` (US8 AC3).
- `DELETE /exam-context` clears specific exam targeting and recomputes generic cross-lecturer predictions (US5 AC2).
- `questionTypes` percentages in `LecturerDossier` must always sum to `100` across `"Essay"`, `"Calculation"`, `"Multiple choice"`.
- Syllabus topics with `0` historical questions must appear as zero-count rows (`appearsEveryYear = False`) in Topic Map (US6 AC2).
- All API JSON keys use camelCase via `CamelModel` matching `src/lib/types.ts` (`ExamContext`, `TopicRow`, `LecturerDossier`, `PredictedQuestion`).
- Tests must run offline in CI using isolated SQLite `tmp_path` databases.

## Review Focus

1. **Empty workspace with 0 questions and no syllabus** (e.g., `untitled` workspace): `recompute_all`, `GET /topic-map`, `GET /lecturers`, and `GET /predictions` must return empty lists `[]` cleanly without `ZeroDivisionError` (`Y_total == 0` or `len(questions) == 0`). (Pinned in Task 1 & Task 3 tests.)
2. **Invalid or malformed exam date string in `PUT /exam-context`** (e.g. `"not-a-date"` or empty `""`): `compute_days_left` must handle empty string (`days_left = 0`) gracefully and reject invalid non-ISO date strings with `422 Unprocessable Entity`, while clamping past dates to `0` rather than negative `daysLeft`. (Pinned in Task 2 tests.)
3. **Unknown regeneration type in `POST /insights/{type}/regenerate`** (e.g., `type = "invalid-widget"`): must return `400 Bad Request` / `422` listing valid types (`topic-map`, `lecturer-dossier`, `exam-prediction`). (Pinned in Task 3 tests.)
4. **URL-encoded or case-mismatched lecturer name in `GET /insights/lecturers/{name}/dossier`** (e.g. `Dr.%20Lecturer%20A` or `dr. lecturer a`, or unknown lecturer): must match case-insensitively and return `404 Not Found` if no dossier exists for that lecturer in the workspace. (Pinned in Task 3 tests.)
5. **Question type percentage rounding drift** (e.g., 1 Essay, 1 Calculation, 1 Multiple choice = 33.3% each): largest-remainder normalization must guarantee percentages always sum to exactly `100` (e.g. `34 + 33 + 33 = 100`). (Pinned in Task 1 tests.)

---

## File Structure

- Create: `backend/app/schemas/insights.py` — `UpsertExamContextRequest`, `TopicMapResponse`, `PredictionsResponse`, `RegenerateInsightResponse` (`CamelModel`).
- Create: `backend/app/services/insight_service.py` — `compute_days_left`, `parse_syllabus_topics`, `InsightService` (`recompute_topic_map`, `recompute_lecturer_dossiers`, `recompute_predictions`, `recompute_all`, `get_topic_map`, `list_lecturers`, `get_lecturer_dossier`, `get_predictions`).
- Create: `backend/app/api/v1/exam_context.py` — `GET`, `PUT`, `DELETE /workspaces/{workspace_id}/exam-context`.
- Create: `backend/app/api/v1/insights.py` — `GET /topic-map`, `GET /lecturers`, `GET /lecturers/{name}/dossier`, `GET /predictions`, `POST /{insight_type}/regenerate`.
- Modify: `backend/app/main.py` — include `exam_context_router` and `insights_router` under `/api/v1`.
- Create: `backend/tests/test_be06_insights_engine.py` — unit and API integration tests covering F5, F6, F7, F8, edge cases, and `ProcessingHub` events.

---

### Task 1: `InsightService` Core Analytics Engine (Topic Map, Lecturer Dossier, Predictions)

**Files:**
- Create: `backend/app/schemas/insights.py`
- Create: `backend/app/services/insight_service.py`
- Test: `backend/tests/test_be06_insights_engine.py`

**Interfaces:**
- Consumes:
  - `app.infrastructure.db.models` (`WorkspaceModel`, `ExamContextModel`, `SourceFileModel`, `QuestionModel`, `QuestionTagModel`, `TopicStatModel`, `LecturerDossierModel`, `PredictedQuestionModel`)
  - `app.schemas.domain` (`CamelModel`, `ExamContext`, `TopicRow`, `TopicSlice`, `LecturerDossier`, `QuestionTypeBreakdown`, `PredictedQuestion`)
  - `app.worker.hub.processing_hub`
- Produces:
  - `FIGMA_REFERENCE_DATE = "2026-11-19"`
  - `compute_days_left(exam_date: str) -> int`
  - `parse_syllabus_topics(syllabus: Optional[str]) -> list[str]`
  - `normalize_percentages(counts: dict[str, int]) -> list[dict[str, Any]]` (exact sum = 100)
  - `InsightService(session: Session)`:
    - `recompute_topic_map(workspace_id: str) -> list[TopicRow]`
    - `recompute_lecturer_dossiers(workspace_id: str) -> list[LecturerDossier]`
    - `recompute_predictions(workspace_id: str) -> list[PredictedQuestion]`
    - `recompute_all(workspace_id: str) -> dict[str, int]`
    - `get_topic_map(workspace_id: str, *, exam_type: Optional[str] = None, lecturer: Optional[str] = None) -> list[TopicRow]`
    - `list_lecturers(workspace_id: str) -> list[LecturerDossier]`
    - `get_lecturer_dossier(workspace_id: str, lecturer_name: str) -> Optional[LecturerDossier]`
    - `get_predictions(workspace_id: str) -> tuple[list[PredictedQuestion], int]`

- [ ] **Step 1: Write failing unit tests for `InsightService` in `backend/tests/test_be06_insights_engine.py`**

Tests to include:
- `test_insight_service_computes_topic_map_with_syllabus_zero_row_and_slices(client)`:
  - Creates a fresh workspace with 3 questions across 2023–2025, 2 lecturers, Final/Midterm, plus `ExamContext.syllabus = "Sorting, Graph Traversal, Network Flow"`.
  - Runs `InsightService(session).recompute_topic_map(ws.id)`.
  - Asserts `Network Flow` appears as a zero-count row (`appears_every_year is False`, all year counts `0`).
  - Asserts `slices` contain `(examType, lecturer)` combinations and server-side filtering `get_topic_map(ws.id, exam_type="Final", lecturer="Dr. Lecturer A")` narrows counts accurately.
- `test_insight_service_computes_lecturer_dossier_with_100_percent_types(client)`:
  - Creates 3 questions for one lecturer (1 Essay, 1 Calculation, 1 Multiple choice) across 2023–2025.
  - Runs `recompute_lecturer_dossiers(ws.id)`.
  - Asserts `sum(qt.percentage for qt in dossier.question_types) == 100`, `avg_word_count > 0`, `years_detected_label` contains `"2023"` and `"2025"`, and `top_topics` is populated.
- `test_insight_service_prediction_formula_reorders_on_lecturer_and_syllabus(client)`:
  - Verifies that changing `ExamContext.lecturer` from `"Dr. Lecturer A"` to `"Dr. Lecturer B"` and adding a target topic to `syllabus` shifts `pattern_score` and re-ranks `PredictedQuestionModel` rows according to the `0.45 / 0.25 / 0.20 / 0.10` formula.
- `test_insight_service_handles_empty_workspace_without_division_by_zero(client)`:
  - Runs `recompute_all("untitled")` -> returns zero counts and empty lists without error.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be06_insights_engine.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'app.services.insight_service'`).

- [ ] **Step 3: Implement `backend/app/schemas/insights.py` and `backend/app/services/insight_service.py`**

- Implement `compute_days_left`: returns `0` for empty string, `21` for `"2026-11-19"` (Figma reference date), else `max(0, (parsed_date - today_utc).days)`.
- Implement `normalize_percentages`: largest-remainder method over `("Essay", "Calculation", "Multiple choice")` guaranteeing sum == `100` (or `0` each if total == `0`).
- Implement `InsightService`:
  - `recompute_topic_map`: aggregates `(topic, year)` and `(examType, lecturer, year)` slices from `QuestionModel` + `QuestionTagModel` + `SourceFileModel` (preserving seeded `TopicStatModel` rows when `ws.question_count_override is not None` and overlaying any new syllabus topics as zero-count rows).
  - `recompute_lecturer_dossiers`: builds `LecturerDossierModel` rows per lecturer from corpus questions (preserving seeded dossiers when `ws.question_count_override is not None` and no new questions exist for other lecturers).
  - `recompute_predictions`: scores every topic in `TopicStatModel` using the exact PRD formula (`0.45 * (y_appeared / y_total) + 0.25 * lecturer_affinity + 0.20 * syllabus_match + 0.10 * gap_weight`), builds `frequency_label` (`"Appeared in X of the last Y years"`), persists ranked `PredictedQuestionModel` rows, and sets `ws.prediction_total`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be06_insights_engine.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/insights.py backend/app/services/insight_service.py backend/tests/test_be06_insights_engine.py
git commit -m "feat(be): add InsightService for TopicMap, LecturerDossier, and weighted ExamPredictions"
```

---

### Task 2: Exam Context REST API (`/api/v1/workspaces/{wid}/exam-context`)

**Files:**
- Create: `backend/app/api/v1/exam_context.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_be06_insights_engine.py`

**Interfaces:**
- Consumes: `app.schemas.insights.UpsertExamContextRequest`, `app.schemas.domain.ExamContext`, `app.services.insight_service.InsightService`, `compute_days_left`, `app.worker.hub.processing_hub`
- Produces:
  - `GET /api/v1/workspaces/{workspace_id}/exam-context` -> `ExamContext`
  - `PUT /api/v1/workspaces/{workspace_id}/exam-context` -> `ExamContext` (persists 4 fields, computes `daysLeft`, recomputes Topic Map syllabus rows + Predictions, emits `InsightsUpdated`)
  - `DELETE /api/v1/workspaces/{workspace_id}/exam-context` -> `ExamContext` (clears targeting to defaults, recomputes generic predictions, emits `InsightsUpdated`)

- [ ] **Step 1: Write failing API tests for `/exam-context` in `backend/tests/test_be06_insights_engine.py`**

Tests to include:
- `test_exam_context_get_put_delete_and_auto_prediction_refresh(client)`:
  - `GET /api/v1/workspaces/algo/exam-context` returns seeded context (`examType == "Final"`, `lecturer == "Dr. Lecturer A"`, `date == "2026-11-19"`, `daysLeft == 21`).
  - `PUT /api/v1/workspaces/algo/exam-context` with `lecturer: "Dr. Lecturer B"`, `syllabus: "Trees, Greedy, Quantum Computing"`, `date: "2026-11-19"` -> asserts `200`, `daysLeft == 21`, `"Quantum Computing"` appears as a zero-count topic row, predictions re-rank with `Dr. Lecturer B` affinity, and `InsightsUpdated` is emitted.
  - Invalid date (`"not-a-date"`) -> asserts `422`.
  - `DELETE /api/v1/workspaces/algo/exam-context` -> clears `lecturer`, `date`, `syllabus`, sets `daysLeft == 0`, and recomputes generic cross-lecturer predictions.
  - Missing workspace -> `404`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be06_insights_engine.py -v`
Expected: FAIL (`404 Not Found` on `/api/v1/workspaces/algo/exam-context`).

- [ ] **Step 3: Implement `backend/app/api/v1/exam_context.py` and register router in `backend/app/main.py`**

- Validate `date` in `UpsertExamContextRequest` (`""` allowed; non-empty must parse via `datetime.date.fromisoformat`).
- On `PUT`, upsert `ExamContextModel`, call `InsightService(session).recompute_topic_map(workspace_id)` and `recompute_predictions(workspace_id)`, emit `InsightsUpdated`.
- On `DELETE`, reset `ExamContextModel` fields (`exam_type="Final"`, `lecturer=""`, `exam_date=""`, `days_left=0`, `syllabus=None`), recompute predictions, emit `InsightsUpdated`, return cleared `ExamContext`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be06_insights_engine.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/v1/exam_context.py backend/app/main.py backend/tests/test_be06_insights_engine.py
git commit -m "feat(be): add /exam-context GET/PUT/DELETE endpoints with auto prediction refresh"
```

---

### Task 3: Insights REST API (`/api/v1/workspaces/{wid}/insights/*`) & Full Verification

**Files:**
- Create: `backend/app/api/v1/insights.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_be06_insights_engine.py`

**Interfaces:**
- Consumes: `app.services.insight_service.InsightService`, `app.schemas.domain` (`TopicRow`, `LecturerDossier`, `PredictedQuestion`), `app.schemas.insights` (`TopicMapResponse`, `PredictionsResponse`, `RegenerateInsightResponse`), `app.worker.hub.processing_hub`
- Produces:
  - `GET /api/v1/workspaces/{workspace_id}/insights/topic-map?examType=&lecturer=` -> `TopicMapResponse` (`years`, `rows`)
  - `GET /api/v1/workspaces/{workspace_id}/insights/lecturers` -> `list[LecturerDossier]`
  - `GET /api/v1/workspaces/{workspace_id}/insights/lecturers/{name}/dossier` -> `LecturerDossier`
  - `GET /api/v1/workspaces/{workspace_id}/insights/predictions` -> `PredictionsResponse` (`context`, `predictionTotal`, `predictions`)
  - `POST /api/v1/workspaces/{workspace_id}/insights/{insight_type}/regenerate` -> `RegenerateInsightResponse` (`type`, `updatedCount`, `workspaceId`)

- [ ] **Step 1: Write failing API tests for all 5 `/insights/*` endpoints in `backend/tests/test_be06_insights_engine.py`**

Tests to include:
- `test_insights_topic_map_lecturers_dossier_predictions_and_regenerate(client)`:
  - `GET /api/v1/workspaces/algo/insights/topic-map` returns `years` and 8 `rows` (including zero-count `Network Flow` and `slices`).
  - `GET /api/v1/workspaces/algo/insights/topic-map?examType=Final&lecturer=Dr.%20Lecturer%20A` returns slice-filtered counts.
  - `GET /api/v1/workspaces/algo/insights/lecturers` returns 2 dossiers (`Dr. Lecturer A`, `Dr. Lecturer B`).
  - `GET /api/v1/workspaces/algo/insights/lecturers/dr.%20lecturer%20a/dossier` matches case-insensitively and returns `Dr. Lecturer A` dossier; unknown lecturer returns `404`.
  - `GET /api/v1/workspaces/algo/insights/predictions` returns `predictionTotal`, `context`, and ranked `predictions`.
  - `POST /api/v1/workspaces/algo/insights/topic-map/regenerate`, `/lecturer-dossier/regenerate`, `/exam-prediction/regenerate` each return `200` and publish `InsightsUpdated` on `ProcessingHub`.
  - `POST /api/v1/workspaces/algo/insights/unknown-type/regenerate` returns `400`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be06_insights_engine.py -v`
Expected: FAIL (`404 Not Found` on `/api/v1/workspaces/algo/insights/topic-map`).

- [ ] **Step 3: Implement `backend/app/api/v1/insights.py` and register router in `backend/app/main.py`**

- Implement all 5 endpoints with workspace `404` checks, case-insensitive lecturer lookup, valid `insight_type` guard (`{"topic-map", "lecturer-dossier", "exam-prediction"}`), and `ProcessingHub.publish("InsightsUpdated", ...)` on regeneration.
- Wire `insights_router` in `backend/app/main.py`.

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
git add backend/app/api/v1/insights.py backend/app/main.py backend/tests/test_be06_insights_engine.py docs/superpowers/plans/2026-12-02-be-06-context-insights-engine.md
git commit -m "feat(be): [BE-06] implement ExamContext API and TopicMap, LecturerDossier, ExamPrediction engine (Closes #22)"
git push -u origin feat/be-06-context-insights-engine
gh pr create --base dev --head feat/be-06-context-insights-engine \
  --title "feat(be): [BE-06] Exam Context (F5) & Insights Engine: TopicMap (F6), Dossier (F7), Predictions (F8)" \
  --body "Closes #22"
```

