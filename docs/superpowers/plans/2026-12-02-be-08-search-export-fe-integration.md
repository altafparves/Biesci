# [BE-08] Cross-Workspace Filtered Search, Portable Workspace ZIP Export & Next.js Frontend Wiring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement Hybrid Cross-Workspace Filtered Search (`GET /api/v1/search`, F11), Portable Workspace ZIP Export (`POST`/`GET /api/v1/workspaces/{wid}/export*`, F12), and full Next.js-to-FastAPI wiring in `src/lib/api.ts` and interactive React components with automatic offline mock fallback.

**Architecture:** Three cleanly separated subsystems: (1) `search_service.py` + `search.py` combining keyword matching and `IEmbeddingService` (`google/gemini-embedding-2` with heuristic failover) cosine similarity across questions, practice items, predictions, and topic stats with 5 filter parameters; (2) `export_service.py` + `export.py` assembling a portable `zipfile.ZipFile` archive (`README.md`, per-workspace JSON exports, and original binaries from `IFileStorage`) tracked via `AsyncJobQueue` and broadcasting `ExportReady` via `ProcessingHub`; (3) `src/lib/api.ts` upgraded to call `NEXT_PUBLIC_API_URL` (defaulting to `http://localhost:8000/api/v1`) with graceful fallback to `mockWorkspaces` when unreachable during static SSR/prerendering, wired into the existing workspace/auth/settings React components.

**Tech Stack:** FastAPI, SQLModel, `zipfile`, `MultiProviderAiAdapter` (`IEmbeddingService`), `IFileStorage`, `AsyncJobQueue`, `ProcessingHub`, `pytest`, Next.js 16 App Router, TypeScript, React.

**Spec:** GitHub Issue `#24` (`[BE-08] Cross-Workspace Filtered Search (F11), Portable Workspace ZIP Export (F12) & Full Next.js Frontend Wiring`), PRD Section 3 (F11, F12), Section 4.11–4.12 (US11, US12), Section II (Page 11 `search` & `{wid}/export`).

## Global Constraints

- 3-tier Git workflow: work on `feat/be-08-search-export-fe-integration` branched from `dev` (after BE-04..BE-07 are merged, or rebased on latest `dev`); open PR into `dev`; never push to `main`; never include AI `Co-Authored-By` trailers.
- `GET /api/v1/search` supports `q`, `workspace`, `course`, `topic`, `year`, and `lecturer` query parameters and returns `list[SearchResult]` matching `src/lib/types.ts`.
- `POST /api/v1/workspaces/{wid}/export` supports both `wid = "all"` and a specific workspace ID, creates a `ProcessingJobModel` row, emits `ExportReady` via `ProcessingHub`, and returns `202 Accepted` with `{ jobId, status: "completed", downloadUrl }`.
- `GET /api/v1/workspaces/{wid}/export/{jobId}` and `GET /api/v1/workspaces/{wid}/export/download` stream `application/zip` containing `README.md`, `workspaces/<slug>/metadata.json`, `extracted_questions.json`, `insights.json`, `practice_set.json`, and `originals/<filename>` for any stored binaries.
- Frontend `src/lib/api.ts` must never crash during `next build` static prerendering when the FastAPI server is offline — every fetch falls back cleanly to `mockWorkspaces` / local state.
- Full verification required: `compileall`, `pytest`, `npm run lint`, `npx next typegen`, `npx tsc --noEmit`, `npm run build`.

## Review Focus

1. **Empty query `q=""` with active filters** (e.g., `GET /api/v1/search?topic=Sorting&year=2025` without `q`): must still return matching filtered results rather than an empty list, while empty `q` AND no filters returns `[]`. (Pinned in Task 1 tests.)
2. **Non-numeric or invalid `year` filter in `GET /api/v1/search`** (e.g., `year=abc`): FastAPI query validation (`Optional[int]`) must reject cleanly with `422` rather than crashing with `ValueError`. (Pinned in Task 1 tests.)
3. **Exporting a non-existent workspace or unknown `jobId`** (`POST /workspaces/nope/export` or `GET /workspaces/algo/export/job-missing`): must return `404 Not Found` and never leak another workspace's export archive. (Pinned in Task 2 tests.)
4. **Original binary missing from `IFileStorage` during ZIP export** (e.g., seeded files in `algo` with `storage_path=None`): `export_service` must skip missing binaries cleanly without raising `FileNotFoundError` while still bundling binaries for any uploaded files that exist in storage. (Pinned in Task 2 tests.)
5. **Next.js static prerendering & offline backend resilience** (`npm run build` with FastAPI stopped): `src/lib/api.ts` must use a short timeout / `try-catch` fallback to `mockWorkspaces` and never hang `next build` or throw unhandled rejections in Server Components. (Pinned in Task 3 verification.)

---

## File Structure

- Create: `backend/app/schemas/export.py` — `ExportJobResponse` (`CamelModel`).
- Create: `backend/app/services/search_service.py` — hybrid keyword + semantic cosine similarity search across questions, practice items, predictions, and topic stats with 5 filters.
- Create: `backend/app/api/v1/search.py` — `GET /api/v1/search`.
- Create: `backend/app/services/export_service.py` — portable ZIP archive builder (`README.md`, JSON exports, `originals/`), `AsyncJobQueue` job persistence, and `ExportReady` event emission.
- Create: `backend/app/api/v1/export.py` — `POST /workspaces/{wid}/export`, `GET /workspaces/{wid}/export/download`, `GET /workspaces/{wid}/export/{job_id}`.
- Modify: `backend/app/main.py` — include `search_router` and `export_router` under `/api/v1`.
- Create: `backend/tests/test_be08_search_and_export.py` — backend unit & API integration tests for hybrid search, all 5 filters, and ZIP archive contents.
- Modify: `src/lib/api.ts` — full FastAPI client with `NEXT_PUBLIC_API_URL`, auth token header helper, and offline mock fallback.
- Modify: `src/components/workspace/SourcesPanel.tsx`, `StudioPanel.tsx`, `PracticeSet.tsx`, `WorkspaceView.tsx`, `src/components/home/GlobalSearch.tsx`, `src/components/auth/LoginForm.tsx`, `SignupForm.tsx`, `src/components/settings/SettingsView.tsx` — wire interactive actions to `src/lib/api.ts` while preserving optimistic/offline fallback behavior.

---

### Task 1: Cross-Workspace Hybrid Filtered Search (`search_service.py` & `search.py`)

**Files:**
- Create: `backend/app/services/search_service.py`
- Create: `backend/app/api/v1/search.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_be08_search_and_export.py`

**Interfaces:**
- Consumes:
  - `app.infrastructure.db.models` (`WorkspaceModel`, `QuestionModel`, `QuestionTagModel`, `SourceFileModel`, `PracticeItemModel`, `PredictedQuestionModel`, `TopicStatModel`)
  - `app.infrastructure.ai` (`MultiProviderAiAdapter`, `cosine_similarity`, `get_ai_adapter`)
  - `app.schemas.domain.SearchResult`
- Produces:
  - `async def search_across_workspaces_service(session: Session, *, q: str = "", workspace: Optional[str] = None, course: Optional[str] = None, topic: Optional[str] = None, year: Optional[int] = None, lecturer: Optional[str] = None, limit: int = 50, ai_adapter: Optional[MultiProviderAiAdapter] = None) -> list[SearchResult]`
  - `GET /api/v1/search?q=&workspace=&course=&topic=&year=&lecturer=` -> `list[SearchResult]`

- [ ] **Step 1: Write failing search tests in `backend/tests/test_be08_search_and_export.py`**

Tests to include:
- `test_global_hybrid_search_and_all_five_filters(client, monkeypatch)`:
  - Monkeypatches `get_ai_adapter` in `search_service` to heuristic adapter for deterministic offline CI.
  - `GET /api/v1/search?q=Dijkstra` -> returns matches from `algo` including `Question 4` (`kind == "question"`) and predicted question (`kind == "insight"`).
  - `GET /api/v1/search?q=sort&workspace=algo&topic=Sorting` -> every result has `workspaceId == "algo"` and `topic == "Sorting"`.
  - `GET /api/v1/search?course=Algorithms&year=2024&lecturer=Dr.%20Lecturer%20B` (filter-only without `q`) -> returns `q-final-2024-4`.
  - `GET /api/v1/search` (no `q`, no filters) -> returns `[]`.
  - `GET /api/v1/search?year=invalid` -> returns `422`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be08_search_and_export.py -v`
Expected: FAIL (`404 Not Found` on `/api/v1/search`).

- [ ] **Step 3: Implement `backend/app/services/search_service.py`, `backend/app/api/v1/search.py`, and register in `backend/app/main.py`**

- Load candidate workspaces filtered by `workspace` (exact ID) and `course` (case-insensitive substring of `ws.name`).
- When `q` is non-empty, compute `query_vec = await adapter.embed_query(q)` once.
- Score candidates across:
  1. `QuestionModel` + `QuestionTagModel` (`kind="question"`, carrying `topic`, `year`, `lecturer`; hybrid score = keyword match bonus + `cosine_similarity(query_vec, embedding)`).
  2. `PracticeItemModel` (`kind="question"`, carrying `topic`).
  3. `PredictedQuestionModel` (`kind="insight"`, carrying `topic`).
  4. `TopicStatModel` (`kind="insight"`, formatted `"{topic}: {total} questions across {len(years)} years"`).
- Apply `topic`, `year`, and `lecturer` filters consistently; sort descending by hybrid score; return top `limit` `SearchResult` items.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be08_search_and_export.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/search_service.py backend/app/api/v1/search.py backend/app/main.py backend/tests/test_be08_search_and_export.py
git commit -m "feat(be): add hybrid cross-workspace filtered search API (F11)"
```

---

### Task 2: Portable Workspace ZIP Export (`export_service.py` & `export.py`)

**Files:**
- Create: `backend/app/schemas/export.py`
- Create: `backend/app/services/export_service.py`
- Create: `backend/app/api/v1/export.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_be08_search_and_export.py`

**Interfaces:**
- Consumes:
  - `app.infrastructure.db.models` (`WorkspaceModel`, `SourceFileModel`, `QuestionModel`, `ProcessingJobModel`)
  - `app.services.workspace_service` (`hydrate_workspace`, `hydrate_question_dto`)
  - `app.infrastructure.storage.get_file_storage` (optional graceful import if BE-04 is present)
  - `app.worker.queue.job_queue`
  - `app.worker.hub.processing_hub`
- Produces:
  - `ExportJobResponse(CamelModel)`: `job_id: str`, `status: str`, `download_url: str`
  - `build_workspace_export_zip(session: Session, workspace_id: str) -> Optional[bytes]` (supports `"all"` or specific workspace ID)
  - `async def create_export_job_service(session: Session, workspace_id: str) -> Optional[ExportJobResponse]`
  - `get_export_zip_for_job(session: Session, workspace_id: str, job_id: str) -> Optional[bytes]`
  - `POST /api/v1/workspaces/{workspace_id}/export` (`202 Accepted`) -> `ExportJobResponse`
  - `GET /api/v1/workspaces/{workspace_id}/export/download` (`200 OK`, `application/zip`)
  - `GET /api/v1/workspaces/{workspace_id}/export/{job_id}` (`200 OK`, `application/zip`)

- [ ] **Step 1: Write failing ZIP export tests in `backend/tests/test_be08_search_and_export.py`**

Tests to include:
- `test_workspace_zip_export_single_and_all_with_originals(client, tmp_path)`:
  - `POST /api/v1/workspaces/algo/export` -> asserts `202 Accepted`, `jobId` present, `status == "completed"`, `downloadUrl == f"/api/v1/workspaces/algo/export/{jobId}"`, and `ProcessingHub` recorded `ExportReady`.
  - `GET /api/v1/workspaces/algo/export/{jobId}` -> asserts `200`, `content-type == "application/zip"`, opens via `zipfile.ZipFile(io.BytesIO(res.content))`, verifies `README.md`, `workspaces/algo/metadata.json`, `workspaces/algo/extracted_questions.json`, `workspaces/algo/insights.json`, `workspaces/algo/practice_set.json` all exist and parse as valid JSON.
  - `GET /api/v1/workspaces/all/export/download` -> asserts `200` valid ZIP containing `workspaces/algo/metadata.json` and `workspaces/db/metadata.json`.
  - Error cases: `POST /api/v1/workspaces/does-not-exist/export` -> `404`; `GET /api/v1/workspaces/algo/export/job-missing` -> `404`; cross-workspace job download (`GET /api/v1/workspaces/db/export/{algo_job_id}`) -> `404`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be08_search_and_export.py -v`
Expected: FAIL (`404 Not Found` on `/api/v1/workspaces/algo/export`).

- [ ] **Step 3: Implement `export.py` schema, `export_service.py`, `api/v1/export.py`, and register in `backend/app/main.py`**

- Register `/export/download` before `/export/{job_id}` so `"download"` is never captured as `job_id`.
- `build_workspace_export_zip`: builds an in-memory `zipfile.ZipFile` (`ZIP_DEFLATED`) with `README.md` + per-workspace folder `workspaces/<ws.id>/` containing `metadata.json`, `extracted_questions.json`, `insights.json`, `practice_set.json`, and `originals/<filename>` for any `SourceFileModel` with a retrievable binary in `IFileStorage`.
- `create_export_job_service`: runs via `job_queue.run_job(workspace_id=..., job_type="workspace_export", ...)`, persists archive path/metadata on the job (saving ZIP under local export cache dir), emits `ExportReady`, and returns `ExportJobResponse`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_be08_search_and_export.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/export.py backend/app/services/export_service.py backend/app/api/v1/export.py backend/app/main.py backend/tests/test_be08_search_and_export.py
git commit -m "feat(be): add portable Workspace ZIP Export API and ExportReady job pipeline (F12)"
```

---

### Task 3: Next.js Frontend Wiring (`src/lib/api.ts` & Interactive Components)

**Files:**
- Modify: `src/lib/api.ts`
- Modify: `src/components/workspace/SourcesPanel.tsx`
- Modify: `src/components/workspace/StudioPanel.tsx`
- Modify: `src/components/workspace/PracticeSet.tsx`
- Modify: `src/components/workspace/WorkspaceView.tsx`
- Modify: `src/components/home/GlobalSearch.tsx`
- Modify: `src/components/auth/LoginForm.tsx`
- Modify: `src/components/auth/SignupForm.tsx`
- Modify: `src/components/settings/SettingsView.tsx`

**Interfaces:**
- Consumes: FastAPI `/api/v1/*` endpoints from BE-01 through BE-08 via `process.env.NEXT_PUBLIC_API_URL` (default `http://localhost:8000/api/v1` when configured, with automatic fallback to `mockWorkspaces` when unreachable).
- Produces in `src/lib/api.ts`:
  - `listWorkspaces()`, `getWorkspace(id)`, `createWorkspaceRemote(name, fileNames)`, `renameWorkspaceRemote(id, name)`, `deleteWorkspaceRemote(id)`
  - `uploadSourceFiles(workspaceId, files)`, `confirmQuestionTags(workspaceId, questionId)`, `updateQuestionTags(workspaceId, questionId, tags)`
  - `saveExamContext(workspaceId, context)`
  - `regenerateInsight(workspaceId, toolKey)`, `generatePracticeSet(workspaceId, count, topics)`, `ratePracticeItem(workspaceId, itemId, rating)`
  - `searchAcrossWorkspaces(query, filters?)`
  - `loginUser(email, password)`, `registerUser(email, password, fullName?)`, `updateUserProfile(profile)`, `exportWorkspaceZip(workspaceId)`

- [ ] **Step 1: Upgrade `src/lib/api.ts` with FastAPI fetch wrapper, bearer token storage helper, and offline mock fallback**

- Implement `apiFetch<T>(path, options)` with `AbortSignal.timeout(4000)` and automatic `Authorization: Bearer <token>` from `localStorage` (browser-only guard `typeof window !== "undefined"`).
- Every exported function calls FastAPI when reachable and gracefully falls back to `mockWorkspaces` / local behavior when offline (so `next build` static prerendering and Vercel previews without a backend URL never fail).

- [ ] **Step 2: Wire interactive React components to `src/lib/api.ts`**

- `GlobalSearch.tsx`: calls `searchAcrossWorkspaces(query, filters)` with debounced async state.
- `SourcesPanel.tsx`: wires file upload -> `uploadSourceFiles`, inline tag edit -> `updateQuestionTags`, Confirm tags -> `confirmQuestionTags`, Exam Context save -> `saveExamContext`.
- `StudioPanel.tsx`: wires generator buttons -> `regenerateInsight` and `generatePracticeSet`.
- `PracticeSet.tsx`: wires rating taps -> `ratePracticeItem`.
- `WorkspaceView.tsx`: refreshes workspace state after mutations.
- `LoginForm.tsx` & `SignupForm.tsx`: wires form submit -> `loginUser` / `registerUser` (storing JWT token on success, preserving demo navigation fallback).
- `SettingsView.tsx`: wires profile save -> `updateUserProfile` and ZIP export -> `exportWorkspaceZip` (falling back to client `src/lib/zip.ts` when backend is offline).

- [ ] **Step 3: Run full backend and frontend verification**

Run:
```bash
PYTHONPATH=backend backend/.venv/bin/python -m compileall backend/app backend/tests
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v
npm run lint && npx next typegen && npx tsc --noEmit && npm run build
```
Expected: All backend tests pass, compileall succeeds, and Next.js lint, typegen, tsc, and production build pass with zero errors.

- [ ] **Step 4: Commit, push branch, and open PR to `dev`**

```bash
git add src/ backend/ docs/superpowers/plans/2026-12-02-be-08-search-export-fe-integration.md
git commit -m "feat(full-stack): [BE-08] implement filtered global search, ZIP export API, and Next.js frontend integration (Closes #24)"
git push -u origin feat/be-08-search-export-fe-integration
gh pr create --base dev --head feat/be-08-search-export-fe-integration \
  --title "feat(full-stack): [BE-08] Filtered Global Search (F11), Server ZIP Export (F12) & Next.js Integration" \
  --body "Closes #24"
```

