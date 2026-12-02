# Option 1 AI Model Stack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Switch Biesci's default OpenRouter AI models and secondary fallbacks from the expensive Gemini 4 stack to the Option 1 multi-vendor stack (`google/gemini-2.5-flash-lite`, `deepseek/deepseek-v4.1-flash`, `qwen/qwen3-embedding-8b`).

**Architecture:** All OpenRouter model slugs are configured in `backend/app/config.py` (`Settings`), wired into the ordered failover chain in `backend/app/infrastructure/ai/multi_provider.py` (`MultiProviderAiAdapter.get_provider_chain`), and exposed via `/api/v1/health`. Because `QuestionModel.embedding` is a flexible `JSON` column and `cosine_similarity` already returns `0.0` on mismatched vector dimensions, no DB migration is required.

**Tech Stack:** Python 3.14, FastAPI, Pydantic Settings, OpenAI Python SDK (OpenRouter), Pytest.

**Spec:** `docs/superpowers/specs/2026-12-03-option1-ai-model-stack-design.md`

## Global Constraints
- Never push to `main`; branch off `dev` (e.g., `feat/ai-option1-model-stack`).
- Never include `Co-Authored-By` or AI attribution in commits.
- Preserve the full failover chain order: `openrouter-primary` → `openrouter-secondary` → `openrouter-free` → `gemini-free-tier` → `groq-free-tier` → `heuristic`.
- Never commit secrets or `.env` files.
- Exact Option 1 slugs:
  - `openrouter_vision_model`: `"google/gemini-2.5-flash-lite"`
  - `openrouter_reasoning_model`: `"deepseek/deepseek-v4.1-flash"`
  - `openrouter_embedding_model`: `"qwen/qwen3-embedding-8b"`
  - `openrouter_fallback_vision_model`: `"google/gemini-3.1-flash-lite"`
  - `openrouter_fallback_free_model`: `"google/gemma-4-31b-it:free"`
  - Secondary fallback embedding in `multi_provider.py`: `"openai/text-embedding-3-small"`

## Review Focus
- **Stale `.env` override shadows code defaults:** If a developer's local `.env` still defines `OPENROUTER_VISION_MODEL=google/gemini-4-hydrogen`, `Settings` will silently use the old expensive model; `.env.example` must reflect Option 1 and tests must not leak local `.env` overrides into default assertions.
- **Mixed embedding vector lengths in existing DB rows:** Older rows embedded with `gemini-embedding-2` may coexist with new `qwen/qwen3-embedding-8b` query vectors; `cosine_similarity` must safely return `0.0` without raising an exception.
- **Secondary fallback preserves multimodal + cheap reasoning + cheap embeddings:** `openrouter-secondary` must use `google/gemini-3.1-flash-lite` (vision), `google/gemini-2.5-flash-lite` (reasoning), and `openai/text-embedding-3-small` (embedding).

---

### Task 1: Update OpenRouter Model Defaults, Failover Chain & Tests

**Files:**
- Modify: `backend/app/config.py:26-35`
- Modify: `backend/app/infrastructure/ai/multi_provider.py:55-63`, `backend/app/infrastructure/ai/multi_provider.py:87-107`
- Modify: `backend/tests/test_be01_schema_and_workspaces.py:39-52`
- Modify: `backend/tests/test_be03_ai_worker_and_hub.py:29-48`

**Interfaces:**
- Produces: `Settings.openrouter_vision_model`, `Settings.openrouter_reasoning_model`, `Settings.openrouter_embedding_model`, `Settings.openrouter_fallback_vision_model`, `MultiProviderAiAdapter.get_provider_chain() -> list[ProviderTarget]`.

- [ ] **Step 1: Update unit tests to expect Option 1 primary & secondary models**

In `backend/tests/test_be01_schema_and_workspaces.py`, update `test_health_reports_openrouter_gemini4_defaults` (rename to `test_health_reports_openrouter_option1_defaults`) to assert:
```python
assert body["openrouterVisionModel"] == "google/gemini-2.5-flash-lite"
assert body["openrouterReasoningModel"] == "deepseek/deepseek-v4.1-flash"
assert body["openrouterEmbeddingModel"] == "qwen/qwen3-embedding-8b"
```

In `backend/tests/test_be03_ai_worker_and_hub.py`, update `test_provider_chain_prioritizes_openrouter_gemini4` (rename to `test_provider_chain_prioritizes_openrouter_option1`) to assert both `chain[0]` (`openrouter-primary`) and `chain[1]` (`openrouter-secondary`):
```python
assert chain[0].vision_model == "google/gemini-2.5-flash-lite"
assert chain[0].reasoning_model == "deepseek/deepseek-v4.1-flash"
assert chain[0].embedding_model == "qwen/qwen3-embedding-8b"
assert chain[1].name == "openrouter-secondary"
assert chain[1].vision_model == "google/gemini-3.1-flash-lite"
assert chain[1].reasoning_model == "google/gemini-2.5-flash-lite"
assert chain[1].embedding_model == "openai/text-embedding-3-small"
```
Also add a small regression test `test_cosine_similarity_handles_mismatched_embedding_dimensions` in `backend/tests/test_be03_ai_worker_and_hub.py` asserting `cosine_similarity([1.0, 0.0], [1.0, 0.0, 0.0]) == 0.0`.

- [ ] **Step 2: Run targeted tests to verify they fail before implementation**

Run: `cd backend && .venv/bin/pytest tests/test_be01_schema_and_workspaces.py tests/test_be03_ai_worker_and_hub.py -v`
Expected: FAIL on the updated Option 1 model assertions (still returning `google/gemini-4-hydrogen`, `google/gemini-4-argon`, `google/gemini-embedding-2`).

- [ ] **Step 3: Update `Settings` defaults in `backend/app/config.py`**

Update lines 26–35 of `backend/app/config.py` to set:
- `openrouter_vision_model: str = "google/gemini-2.5-flash-lite"`
- `openrouter_reasoning_model: str = "deepseek/deepseek-v4.1-flash"`
- `openrouter_embedding_model: str = "qwen/qwen3-embedding-8b"`
- `openrouter_fallback_vision_model: str = "google/gemini-3.1-flash-lite"`
- `openrouter_fallback_free_model: str = "google/gemma-4-31b-it:free"`

- [ ] **Step 4: Update `MultiProviderAiAdapter` secondary fallback & docstrings in `backend/app/infrastructure/ai/multi_provider.py`**

Update class docstring (lines 55–63) to document Option 1 primary models, and update `openrouter-secondary` (lines 97–106) so `embedding_model="openai/text-embedding-3-small"` (while keeping `vision_model=s.openrouter_fallback_vision_model` and `reasoning_model=s.openrouter_vision_model`).

- [ ] **Step 5: Run targeted tests to verify they pass**

Run: `cd backend && .venv/bin/pytest tests/test_be01_schema_and_workspaces.py tests/test_be03_ai_worker_and_hub.py -v`
Expected: PASS (note: if local `.env` overrides `OPENROUTER_*_MODEL`, clear those overrides in test fixture or verify default `Settings(_env_file=None)`).

- [ ] **Step 6: Commit Task 1**

```bash
git add backend/app/config.py backend/app/infrastructure/ai/multi_provider.py backend/tests/test_be01_schema_and_workspaces.py backend/tests/test_be03_ai_worker_and_hub.py
git commit -m "feat(ai): switch OpenRouter defaults and fallbacks to Option 1 cost-optimized stack"
```

---

### Task 2: Sync `.env.example`, Comments & Full Backend Verification

**Files:**
- Modify: `backend/.env.example:12-19`
- Modify: `backend/app/services/ingestion_service.py:194`

**Interfaces:**
- Consumes: Option 1 model slugs locked in Task 1 (`config.py`).

- [ ] **Step 1: Update `backend/.env.example` and comment in `backend/app/services/ingestion_service.py`**

In `backend/.env.example`:
- Update comment on line 12 to reflect Option 1 (`Gemini 2.5 Flash Lite + DeepSeek V4.1 Flash + Qwen3 Embedding 8B`).
- Set:
  - `OPENROUTER_VISION_MODEL=google/gemini-2.5-flash-lite`
  - `OPENROUTER_REASONING_MODEL=deepseek/deepseek-v4.1-flash`
  - `OPENROUTER_EMBEDDING_MODEL=qwen/qwen3-embedding-8b`

In `backend/app/services/ingestion_service.py:194`, update the stale comment from `google/gemini-embedding-2` to `configured OpenRouter embedding model (qwen/qwen3-embedding-8b, with fallback)`.

- [ ] **Step 2: Run full backend test suite**

Run: `cd backend && .venv/bin/pytest -v`
Expected: 100% PASS with 0 failures.

- [ ] **Step 3: Commit Task 2 (and spec/plan docs)**

```bash
git add backend/.env.example backend/app/services/ingestion_service.py docs/superpowers/specs/2026-12-03-option1-ai-model-stack-design.md docs/superpowers/plans/2026-12-03-option1-ai-model-stack.md
git commit -m "docs(ai): update .env.example, comments, and Option 1 model stack plan"
```

