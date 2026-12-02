# Option 1 AI Model Stack — Short Design

**Date:** 2026-12-03
**Scope:** Small change — swap Biesci's default OpenRouter AI models from the expensive Gemini 4 stack to the Option 1 cost-optimized multi-vendor stack.

## Intent & Why
Biesci's primary inputs are clean typed PDFs (sent as extracted text in `extract_questions_from_document`, with image vision only used for `JPG`/`PNG`/`HEIC` uploads). Running `google/gemini-4-hydrogen` (\$1.50/\$7.50) and `google/gemini-4-argon` (\$4.00/\$20.00) burns 30–50x more OpenRouter credits than needed for a student project. Switching to Option 1 preserves multimodal OCR, strong STEM reasoning, and multilingual search at a fraction of the cost.

## Goals / Non-Goals / Anti-Goals
- **Goals:** Replace primary OpenRouter defaults + secondary fallbacks across config, adapter chain, `.env.example`, and unit tests; keep image uploads working; ensure semantic search handles any mixed embedding vector lengths safely without crashing.
- **Non-Goals:** No database schema migrations (`QuestionModel.embedding` is already a flexible `JSON` float list), no prompt rewrites, no new provider SDKs.
- **Anti-Goals:** Never break the existing failover chain (`openrouter-primary` → `openrouter-secondary` → `openrouter-free` → `gemini-free-tier` → `groq-free-tier` → `heuristic`), and never commit `.env` secrets.

## Approaches Considered
1. **Option 1 — Best Price-to-Quality Mix (Picked):** `google/gemini-2.5-flash-lite` + `deepseek/deepseek-v4.1-flash` + `qwen/qwen3-embedding-8b`. ~30–50x cheaper, handles clean PDFs + occasional images, strong STEM reasoning, \$0.01/M embeddings.
2. **Option 2 — 100% Open-Weights (`qwen/qwen3.6-plus` + DeepSeek + Qwen Embed):** Zero Google dependency, but pricier on extraction/tagging (\$0.33/\$1.95 vs \$0.10/\$0.40).
3. **Option 3 — Maximum Demo Stability (`openai/gpt-4o-mini` + DeepSeek + `openai/text-embedding-3-small`):** Rock-solid JSON/uptime, but 2–4x pricier than Option 1.

## Target Model Mapping (Decided)

| Task | Current Model | New Model (Option 1) | Secondary Fallback | Free Fallback |
| :--- | :--- | :--- | :--- | :--- |
| Vision OCR & 5-Tag Classification (`openrouter_vision_model`) | `google/gemini-4-hydrogen` | `google/gemini-2.5-flash-lite` | `google/gemini-3.1-flash-lite` | `google/gemma-4-31b-it:free` |
| Deep Reasoning & Practice Generation (`openrouter_reasoning_model`) | `google/gemini-4-argon` | `deepseek/deepseek-v4.1-flash` | `google/gemini-2.5-flash-lite` | `google/gemma-4-31b-it:free` |
| Vector Embeddings (`openrouter_embedding_model`) | `google/gemini-embedding-2` | `qwen/qwen3-embedding-8b` | `openai/text-embedding-3-small` | `nvidia/nemotron-3.5-embed-8b:free` |

## Files to Touch (Left to Builder / Plan)
- `backend/app/config.py`: Update OpenRouter primary & secondary fallback model defaults.
- `backend/app/infrastructure/ai/multi_provider.py`: Update docstring and secondary fallback embedding (`openai/text-embedding-3-small`).
- `backend/app/services/ingestion_service.py`: Update comment referencing `gemini-embedding-2`.
- `backend/app/services/search_service.py`: Verify `cosine_similarity` safely handles mismatched vector lengths if older stored embeddings exist alongside new `qwen3-embedding-8b` vectors.
- `backend/.env.example`: Update example model env vars to Option 1 (and note for local `.env` if overridden).
- `backend/tests/test_be01_schema_and_workspaces.py` & `backend/tests/test_be03_ai_worker_and_hub.py`: Update model assertions and run full `pytest`.

