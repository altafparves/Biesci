"""Cheap, offline check that an uploaded document looks like an exam paper.

It only ever rejects when the evidence is clear (a report, brief or article full of report
vocabulary and no exam vocabulary). Anything uncertain, such as scans without a text layer or very
short text, is allowed through, so a real exam is never turned away on a guess.
"""

import re
from dataclasses import dataclass
from typing import Optional

NOT_EXAM_MESSAGE = "This doesn't look like an exam paper. Upload past exam or quiz papers."

MIN_TEXT_CHARS = 300  # shorter text is too little to judge
LONG_TEXT_CHARS = 1500

_EXAM_SIGNALS: dict[str, re.Pattern[str]] = {
    "numbered_questions": re.compile(r"(?i)\b(?:question|soal|problem)\s*\d+"),
    "points": re.compile(r"(?i)\b\d+\s*(?:pts?|points?|marks?|poin|skor)\b"),
    "exam_words": re.compile(r"(?i)\b(?:final exam|mid-?term|uas|uts|ujian|quiz|kuis|exam)\b"),
    "instructions": re.compile(
        r"(?i)\b(?:answer all|jawablah|jawab semua|closed book|open book|tutup buku|buka buku|choose the correct|pilihlah)\b"
    ),
    "time_limit": re.compile(r"(?i)\b(?:time|duration|waktu)\b\s*[:\-]?\s*\d+\s*(?:min|minutes|menit|hours?|jam)\b"),
    "options": re.compile(r"(?m)\b[a-d]\)\s"),
}
_MIN_OPTION_MARKERS = 3  # "a) ... b) ... c) ..." is the shape of a multiple-choice question

_DOCUMENT_SIGNALS: dict[str, re.Pattern[str]] = {
    "abstract": re.compile(r"(?i)\babstract\b"),
    "references": re.compile(r"(?i)\b(?:references|bibliography|daftar pustaka)\b"),
    "contents": re.compile(r"(?i)\b(?:table of contents|daftar isi)\b"),
    "introduction": re.compile(r"(?i)\b(?:introduction|pendahuluan)\b"),
    "conclusion": re.compile(r"(?i)\b(?:conclusions?|kesimpulan)\b"),
    "literature": re.compile(r"(?i)\b(?:literature review|tinjauan pustaka)\b"),
    "methodology": re.compile(r"(?i)\b(?:methodology|metodologi)\b"),
    "deliverables": re.compile(r"(?i)\bdeliverables?\b"),
    "rubric": re.compile(r"(?i)\b(?:rubric|rubrik|assessment criteria)\b"),
    "requirements": re.compile(r"(?i)\brequirements\b"),
    "overview": re.compile(r"(?i)\b(?:project overview|executive summary|use case)\b"),
    "submission": re.compile(r"(?i)\b(?:submit|submission|dikumpulkan)\b"),
    "report": re.compile(r"(?i)\b(?:design brief|proposal|report|laporan)\b"),
}


@dataclass(frozen=True)
class ExamPaperVerdict:
    # True: looks like an exam. False: clearly not one. None: cannot tell, so allow it.
    is_exam: Optional[bool]
    reason: str = ""


def _exam_signal_count(text: str) -> int:
    count = 0
    for name, pattern in _EXAM_SIGNALS.items():
        hits = len(pattern.findall(text))
        needed = _MIN_OPTION_MARKERS if name == "options" else 1
        if name == "numbered_questions":
            needed = 2
        if hits >= needed:
            count += 1
    return count


def assess_exam_paper(raw_text: str, filename: str = "") -> ExamPaperVerdict:
    text = (raw_text or "").strip()
    if len(text) < MIN_TEXT_CHARS:
        return ExamPaperVerdict(None)

    exam_score = _exam_signal_count(text)
    document_score = sum(1 for pattern in _DOCUMENT_SIGNALS.values() if pattern.search(text))

    if exam_score >= 2:
        return ExamPaperVerdict(True)
    if document_score >= 3 and exam_score <= 1:
        return ExamPaperVerdict(False, NOT_EXAM_MESSAGE)
    if exam_score == 0 and document_score >= 1 and len(text) >= LONG_TEXT_CHARS:
        return ExamPaperVerdict(False, NOT_EXAM_MESSAGE)
    return ExamPaperVerdict(None)
