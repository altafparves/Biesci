import json
from typing import Any, Optional

OCR_SYSTEM_PROMPT = """You are an expert university exam OCR and layout extraction engine.
Given an exam paper image or extracted text, split it into individual exam questions while preserving:
- Exact mathematical notation (e.g., O(n log n), Σ, recurrences, matrices)
- Numbered sub-parts, tables, and figure references
If the document is NOT an exam paper, quiz or test (for example a report, assignment brief, slides, article, notes or a syllabus), return {"isExamPaper": false, "questions": []}. Never invent questions that are not printed in the document.
Return ONLY a valid JSON object matching this schema:
{
  "isExamPaper": true,
  "questions": [
    {
      "questionNumber": 1,
      "numberLabel": "Question 1",
      "text": "Full question text...",
      "layoutMetadata": {"hasTable": false, "hasFigure": false}
    }
  ]
}"""

CLASSIFICATION_SYSTEM_PROMPT = """You are an academic exam question classifier.
Given a university exam question, course name, filename metadata (including `documentHeader` if available), and known syllabus topics, assign 5 tags with calibrated confidence scores (0-100).
Rules:
- `type` MUST be one of: "Essay", "Calculation", "Multiple choice".
- `lecturer`: Extract the actual lecturer/instructor name from `documentHeader` or `filename_meta.lecturer` if present. Never invent placeholder names like "Dr. Lecturer A". If no lecturer name can be found, use "Unknown" with lowConfidence: true.
- If a tag is ambiguous or uncertain (confidence < 75), set "lowConfidence": true.
Return ONLY a valid JSON object matching this schema:
{
  "course": {"label": "Course", "value": "...", "confidence": 99, "lowConfidence": false},
  "topic": {"label": "Topic", "value": "...", "confidence": 88, "lowConfidence": false},
  "year": {"label": "Year", "value": "2024", "confidence": 98, "lowConfidence": false},
  "lecturer": {"label": "Lecturer", "value": "<extracted lecturer name or Unknown>", "confidence": 92, "lowConfidence": false},
  "type": {"label": "Type", "value": "Essay", "confidence": 95, "lowConfidence": false}
}"""

PRACTICE_SYSTEM_PROMPT = """You are a university professor creating a style-matched exam practice set.
Match the target lecturer's average word count, question-type proportions (`questionTypes` in the dossier: Essay, Calculation, Multiple choice), and technical depth.
Rules:
- If the dossier is mostly or 100% Essay, generate Essay questions; if it mixes Multiple choice and Essay, match those proportions.
- For Essay and Calculation questions, set "choices": null (do NOT generate multiple-choice options for essay/calculation items).
- For Multiple choice questions, provide 4 options in "choices" with exactly one having "isCorrect": true.
Return ONLY a valid JSON object matching this schema:
{
  "items": [
    {
      "numberLabel": "Q1",
      "prompt": "...",
      "topic": "...",
      "figureLabel": null,
      "table": null,
      "choices": null,
      "modelAnswer": "Clear step-by-step model answer..."
    }
  ]
}"""


def build_ocr_user_prompt(filename: str, raw_text: str) -> str:
    if raw_text.strip():
        return (
            f"Filename: {filename}\n\n"
            f"Extracted raw text:\n{raw_text[:12000]}\n\n"
            "Split this exam paper into individual questions as strict JSON."
        )
    return (
        f"Filename: {filename}\n"
        "Transcribe and split every exam question visible in the attached image into strict JSON."
    )


def build_classification_user_prompt(
    *,
    question_text: str,
    course_name: str,
    filename_meta: dict[str, Any],
    known_topics: list[str],
) -> str:
    return (
        f"Course: {course_name}\n"
        f"File metadata: {json.dumps(filename_meta)}\n"
        f"Known syllabus topics: {json.dumps(known_topics)}\n\n"
        f"Question:\n{question_text}\n\n"
        "Return the 5-tag classification JSON."
    )


def build_practice_user_prompt(
    *,
    course_name: str,
    dossier: Optional[dict[str, Any]],
    topics: list[str],
    count: int,
    corpus_questions: list[str],
) -> str:
    sample_corpus = corpus_questions[:8]
    return (
        f"Course: {course_name}\n"
        f"Requested question count: {count}\n"
        f"Target topics: {json.dumps(topics)}\n"
        f"Lecturer dossier style profile: {json.dumps(dossier or {})}\n"
        f"Sample historical exam questions:\n{json.dumps(sample_corpus, indent=2)}\n\n"
        f"Generate exactly {count} style-matched practice questions in strict JSON."
    )
