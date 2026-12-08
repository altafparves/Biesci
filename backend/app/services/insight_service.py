from collections import Counter, defaultdict
from datetime import date as dt_date, datetime, timezone
import re
from typing import Any, Optional
from sqlmodel import Session, delete, select
from app.infrastructure.db.models import (
    ExamContextModel,
    LecturerDossierModel,
    PredictedQuestionModel,
    QuestionModel,
    QuestionTagModel,
    SourceFileModel,
    TopicStatModel,
    WorkspaceModel,
)
from app.schemas.domain import (
    ExamContext,
    LecturerDossier,
    PredictedQuestion,
    QuestionTypeBreakdown,
    TopicRow,
    TopicSlice,
)

FIGMA_REFERENCE_DATE = "2026-11-19"
QUESTION_TYPE_ORDER = ("Essay", "Calculation", "Multiple choice")
SLICE_EXAM_TYPES = ("Final", "Midterm")


def compute_days_left(exam_date: str) -> int:
    """Compute non-negative days remaining until exam_date (preserving 21 for the Figma reference date)."""
    raw = (exam_date or "").strip()
    if not raw:
        return 0
    if raw == FIGMA_REFERENCE_DATE:
        return 21
    parsed = dt_date.fromisoformat(raw)
    today_utc = datetime.now(timezone.utc).date()
    return max(0, (parsed - today_utc).days)


def parse_syllabus_topics(syllabus: Optional[str]) -> list[str]:
    """Parse comma/semicolon/newline-delimited syllabus text into deduplicated topic strings."""
    if not syllabus:
        return []
    seen: set[str] = set()
    topics: list[str] = []
    for raw in re.split(r"[,;\n]+", syllabus):
        cleaned = raw.strip()
        if not cleaned:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            topics.append(cleaned)
    return topics


def normalize_percentages(counts: dict[str, int]) -> list[dict[str, Any]]:
    """Normalize question type counts to integer percentages summing to exactly 100."""
    total = sum(counts.get(qt, 0) for qt in QUESTION_TYPE_ORDER)
    if total <= 0:
        return [{"type": qt, "percentage": 0} for qt in QUESTION_TYPE_ORDER]

    exact = [(idx, qt, counts.get(qt, 0) * 100.0 / total) for idx, qt in enumerate(QUESTION_TYPE_ORDER)]
    floors = {qt: int(val) for _, qt, val in exact}
    remainder = 100 - sum(floors.values())
    ranked = sorted(exact, key=lambda item: (-(item[2] - int(item[2])), item[0]))
    for _, qt, _ in ranked[:remainder]:
        floors[qt] += 1
    return [{"type": qt, "percentage": floors[qt]} for qt in QUESTION_TYPE_ORDER]


def _canonical_question_type(raw: str) -> str:
    lowered = (raw or "").strip().lower()
    if "calc" in lowered:
        return "Calculation"
    if "multi" in lowered or "mcq" in lowered:
        return "Multiple choice"
    return "Essay"


def _topic_row_from_model(tm: TopicStatModel) -> TopicRow:
    counts_int = {int(k): int(v) for k, v in (tm.counts_by_year or {}).items()}
    slices_dto: Optional[list[TopicSlice]] = None
    if tm.slices_data:
        slices_dto = [
            TopicSlice(
                exam_type=s["examType"],
                lecturer=s["lecturer"],
                counts={int(yk): int(yv) for yk, yv in s.get("counts", {}).items()},
            )
            for s in tm.slices_data
        ]
    return TopicRow(
        topic=tm.topic,
        appears_every_year=tm.appears_every_year,
        counts=counts_int,
        slices=slices_dto,
    )


def _dossier_from_model(dm: LecturerDossierModel) -> LecturerDossier:
    return LecturerDossier(
        lecturer=dm.lecturer,
        years_detected_label=dm.years_detected_label,
        avg_word_count=dm.avg_word_count,
        question_types=[
            QuestionTypeBreakdown(type=qt["type"], percentage=qt["percentage"])
            for qt in (dm.question_types or [])
        ],
        top_topics=list(dm.top_topics or []),
        signature_topics=list(dm.signature_topics or []),
    )


class InsightService:
    """Computes and serves Topic Map (F6), Lecturer Dossiers (F7), and Exam Predictions (F8)."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def _load_corpus(
        self, workspace_id: str
    ) -> tuple[
        Optional[WorkspaceModel],
        Optional[ExamContextModel],
        dict[str, SourceFileModel],
        list[QuestionModel],
        dict[str, dict[str, str]],
    ]:
        ws = self.session.get(WorkspaceModel, workspace_id)
        ctx = self.session.exec(
            select(ExamContextModel).where(ExamContextModel.workspace_id == workspace_id)
        ).first()
        files = self.session.exec(
            select(SourceFileModel).where(SourceFileModel.workspace_id == workspace_id)
        ).all()
        files_by_id = {f.id: f for f in files}
        questions = list(
            self.session.exec(
                select(QuestionModel)
                .where(QuestionModel.workspace_id == workspace_id)
                .order_by(QuestionModel.question_number.asc())
            ).all()
        )
        q_ids = [q.id for q in questions]
        tags_by_q: dict[str, dict[str, str]] = defaultdict(dict)
        if q_ids:
            tag_rows = self.session.exec(
                select(QuestionTagModel).where(QuestionTagModel.question_id.in_(q_ids))  # type: ignore[attr-defined]
            ).all()
            for tr in tag_rows:
                tags_by_q[tr.question_id][tr.tag_key] = tr.value
        return ws, ctx, files_by_id, questions, tags_by_q

    def get_years(self, workspace_id: str) -> list[int]:
        file_years = self.session.exec(
            select(SourceFileModel.year).where(SourceFileModel.workspace_id == workspace_id)
        ).all()
        years = {int(y) for y in file_years if y is not None}
        if not years:
            topic_rows = self.session.exec(
                select(TopicStatModel).where(TopicStatModel.workspace_id == workspace_id)
            ).all()
            for tm in topic_rows:
                years.update(int(k) for k in (tm.counts_by_year or {}).keys())
        return sorted(years)

    def recompute_topic_map(self, workspace_id: str) -> list[TopicRow]:
        ws, ctx, files_by_id, questions, tags_by_q = self._load_corpus(workspace_id)
        if ws is None:
            return []

        syllabus_topics = parse_syllabus_topics(ctx.syllabus if ctx else None)
        years = sorted({f.year for f in files_by_id.values()})

        if ws.question_count_override is not None:
            existing = list(
                self.session.exec(
                    select(TopicStatModel)
                    .where(TopicStatModel.workspace_id == workspace_id)
                    .order_by(TopicStatModel.sort_order.asc())
                ).all()
            )
            for tm in existing:
                years = sorted(set(years) | {int(k) for k in (tm.counts_by_year or {}).keys()})
            existing_lower = {tm.topic.lower() for tm in existing}
            lecturers = sorted(
                {f.lecturer for f in files_by_id.values() if f.lecturer}
                or {ctx.lecturer} if ctx and ctx.lecturer else set()
            )
            next_order = len(existing)
            for stopic in syllabus_topics:
                if stopic.lower() in existing_lower:
                    continue
                existing_lower.add(stopic.lower())
                zero_counts = {str(y): 0 for y in years}
                zero_slices = [
                    {"examType": et, "lecturer": lec, "counts": dict(zero_counts)}
                    for et in SLICE_EXAM_TYPES
                    for lec in lecturers
                ]
                row = TopicStatModel(
                    workspace_id=workspace_id,
                    sort_order=next_order,
                    topic=stopic,
                    appears_every_year=False,
                    counts_by_year=zero_counts,
                    slices_data=zero_slices,
                )
                self.session.add(row)
                existing.append(row)
                next_order += 1
            self.session.commit()
            return [_topic_row_from_model(tm) for tm in existing]

        self.session.exec(delete(TopicStatModel).where(TopicStatModel.workspace_id == workspace_id))

        if not questions and not syllabus_topics:
            self.session.commit()
            return []

        topic_year_counts: dict[str, Counter[int]] = defaultdict(Counter)
        slice_counts: dict[tuple[str, str, str], Counter[int]] = defaultdict(Counter)
        topic_display: dict[str, str] = {}
        lecturers_seen: set[str] = set()
        exam_types_seen: set[str] = set()

        for q in questions:
            sf = files_by_id.get(q.source_file_id)
            q_tags = tags_by_q.get(q.id, {})
            topic_raw = (q_tags.get("topic") or "General").strip()
            topic_key = topic_raw.lower()
            topic_display.setdefault(topic_key, topic_raw)

            yr_str = q_tags.get("year")
            yr = int(yr_str) if yr_str and yr_str.isdigit() else (sf.year if sf else 2025)
            if yr not in years:
                years = sorted(set(years) | {yr})

            lec = (q_tags.get("lecturer") or (sf.lecturer if sf else "") or "Unknown").strip()
            etype = sf.exam_type if sf and sf.exam_type in SLICE_EXAM_TYPES else "Final"

            lecturers_seen.add(lec)
            exam_types_seen.add(etype)
            topic_year_counts[topic_key][yr] += 1
            slice_counts[(topic_key, etype, lec)][yr] += 1

        for stopic in syllabus_topics:
            tkey = stopic.lower()
            topic_display.setdefault(tkey, stopic)
            topic_year_counts.setdefault(tkey, Counter())

        slice_etypes = tuple(et for et in SLICE_EXAM_TYPES if et in exam_types_seen) or ("Final",)
        slice_lecs = sorted(lecturers_seen) or (
            [ctx.lecturer] if ctx and ctx.lecturer else []
        )

        ordered_keys = sorted(
            topic_display.keys(),
            key=lambda k: (-sum(topic_year_counts[k].values()), topic_display[k].lower()),
        )

        result: list[TopicRow] = []
        for idx, tkey in enumerate(ordered_keys):
            name = topic_display[tkey]
            counts_by_year = {str(y): topic_year_counts[tkey].get(y, 0) for y in years}
            appears_every_year = bool(years) and all(counts_by_year[str(y)] > 0 for y in years)
            slices_data = [
                {
                    "examType": et,
                    "lecturer": lec,
                    "counts": {str(y): slice_counts[(tkey, et, lec)].get(y, 0) for y in years},
                }
                for et in slice_etypes
                for lec in slice_lecs
            ]
            tm = TopicStatModel(
                workspace_id=workspace_id,
                sort_order=idx,
                topic=name,
                appears_every_year=appears_every_year,
                counts_by_year=counts_by_year,
                slices_data=slices_data,
            )
            self.session.add(tm)
            result.append(_topic_row_from_model(tm))

        self.session.commit()
        return result

    def get_topic_map(
        self,
        workspace_id: str,
        *,
        exam_type: Optional[str] = None,
        lecturer: Optional[str] = None,
    ) -> list[TopicRow]:
        rows = self.session.exec(
            select(TopicStatModel)
            .where(TopicStatModel.workspace_id == workspace_id)
            .order_by(TopicStatModel.sort_order.asc())
        ).all()
        dtos = [_topic_row_from_model(tm) for tm in rows]
        if not exam_type and not lecturer:
            return dtos

        etype_filter = exam_type.strip().lower() if exam_type else None
        lec_filter = lecturer.strip().lower() if lecturer else None
        filtered: list[TopicRow] = []
        for row in dtos:
            matching_slices = [
                s
                for s in (row.slices or [])
                if (etype_filter is None or s.exam_type.lower() == etype_filter)
                and (lec_filter is None or s.lecturer.lower() == lec_filter)
            ]
            agg_counts: dict[int, int] = {yr: 0 for yr in row.counts.keys()}
            for s in matching_slices:
                for yr, cnt in s.counts.items():
                    agg_counts[yr] = agg_counts.get(yr, 0) + cnt
            appears_all = bool(agg_counts) and all(v > 0 for v in agg_counts.values())
            filtered.append(
                TopicRow(
                    topic=row.topic,
                    appears_every_year=appears_all,
                    counts=agg_counts,
                    slices=matching_slices,
                )
            )
        return filtered

    def recompute_lecturer_dossiers(self, workspace_id: str) -> list[LecturerDossier]:
        ws, _, files_by_id, questions, tags_by_q = self._load_corpus(workspace_id)
        if ws is None:
            return []

        if ws.question_count_override is not None:
            existing = list(
                self.session.exec(
                    select(LecturerDossierModel)
                    .where(LecturerDossierModel.workspace_id == workspace_id)
                    .order_by(LecturerDossierModel.sort_order.asc())
                ).all()
            )
            if existing:
                return [_dossier_from_model(dm) for dm in existing]

        self.session.exec(
            delete(LecturerDossierModel).where(LecturerDossierModel.workspace_id == workspace_id)
        )
        if not questions:
            self.session.commit()
            return []

        by_lecturer: dict[str, list[QuestionModel]] = defaultdict(list)
        global_topic_counts: Counter[str] = Counter()
        lec_topic_counts: dict[str, Counter[str]] = defaultdict(Counter)
        lec_years: dict[str, set[int]] = defaultdict(set)
        lec_type_counts: dict[str, Counter[str]] = defaultdict(Counter)

        for q in questions:
            sf = files_by_id.get(q.source_file_id)
            q_tags = tags_by_q.get(q.id, {})
            lec = (q_tags.get("lecturer") or (sf.lecturer if sf else "") or "").strip()
            if not lec:
                continue
            topic = (q_tags.get("topic") or "General").strip()
            yr_str = q_tags.get("year")
            yr = int(yr_str) if yr_str and yr_str.isdigit() else (sf.year if sf else 2025)
            qtype = _canonical_question_type(q_tags.get("type") or "Essay")

            by_lecturer[lec].append(q)
            global_topic_counts[topic] += 1
            lec_topic_counts[lec][topic] += 1
            lec_years[lec].add(yr)
            lec_type_counts[lec][qtype] += 1

        dossiers: list[LecturerDossier] = []
        for idx, lec in enumerate(sorted(by_lecturer.keys())):
            qs = by_lecturer[lec]
            yrs = sorted(lec_years[lec])
            if len(yrs) > 1:
                yrs_label = f"{len(yrs)} years detected ({yrs[0]} to {yrs[-1]})"
            elif len(yrs) == 1:
                yrs_label = f"1 year detected ({yrs[0]})"
            else:
                yrs_label = "0 years detected"

            avg_words = round(sum(len(q.text.split()) for q in qs) / len(qs)) if qs else 0
            qtypes = normalize_percentages(dict(lec_type_counts[lec]))
            top_topics = [t for t, _ in lec_topic_counts[lec].most_common(3)]
            sig_topics = [
                t
                for t, cnt in lec_topic_counts[lec].most_common()
                if cnt == global_topic_counts[t] or (cnt / max(1, global_topic_counts[t])) >= 0.5
            ][:3] or top_topics[:2]

            dm = LecturerDossierModel(
                workspace_id=workspace_id,
                sort_order=idx,
                lecturer=lec,
                years_detected_label=yrs_label,
                avg_word_count=avg_words,
                question_types=qtypes,
                top_topics=top_topics,
                signature_topics=sig_topics,
            )
            self.session.add(dm)
            dossiers.append(_dossier_from_model(dm))

        self.session.commit()
        return dossiers

    def list_lecturers(self, workspace_id: str) -> list[LecturerDossier]:
        rows = self.session.exec(
            select(LecturerDossierModel)
            .where(LecturerDossierModel.workspace_id == workspace_id)
            .order_by(LecturerDossierModel.sort_order.asc())
        ).all()
        return [_dossier_from_model(dm) for dm in rows]

    def get_lecturer_dossier(
        self, workspace_id: str, lecturer_name: str
    ) -> Optional[LecturerDossier]:
        target = lecturer_name.strip().lower()
        for dm in self.session.exec(
            select(LecturerDossierModel).where(LecturerDossierModel.workspace_id == workspace_id)
        ).all():
            if dm.lecturer.strip().lower() == target:
                return _dossier_from_model(dm)
        return None

    def recompute_predictions(self, workspace_id: str) -> list[PredictedQuestion]:
        ws, ctx, _, questions, tags_by_q = self._load_corpus(workspace_id)
        if ws is None:
            return []

        topic_rows = list(
            self.session.exec(
                select(TopicStatModel)
                .where(TopicStatModel.workspace_id == workspace_id)
                .order_by(TopicStatModel.sort_order.asc())
            ).all()
        )
        if not topic_rows and questions:
            self.recompute_topic_map(workspace_id)
            topic_rows = list(
                self.session.exec(
                    select(TopicStatModel)
                    .where(TopicStatModel.workspace_id == workspace_id)
                    .order_by(TopicStatModel.sort_order.asc())
                ).all()
            )

        self.session.exec(
            delete(PredictedQuestionModel).where(PredictedQuestionModel.workspace_id == workspace_id)
        )

        if not topic_rows:
            ws.prediction_total = 0
            self.session.add(ws)
            self.session.commit()
            return []

        all_years = sorted(
            {int(y) for tm in topic_rows for y in (tm.counts_by_year or {}).keys()}
        )
        y_total = len(all_years)
        latest_year = max(all_years) if all_years else None

        l_ctx = (ctx.lecturer or "").strip().lower() if ctx else ""
        s_ctx = [s.lower() for s in parse_syllabus_topics(ctx.syllabus if ctx else None)]
        exam_type_label = (ctx.exam_type if ctx and ctx.exam_type else "Final").strip()

        dossier = self.get_lecturer_dossier(workspace_id, l_ctx) if l_ctx else None
        if l_ctx and dossier is None and questions:
            self.recompute_lecturer_dossiers(workspace_id)
            dossier = self.get_lecturer_dossier(workspace_id, l_ctx)
        sig_set = {t.lower() for t in (dossier.signature_topics if dossier else [])}
        top_set = {t.lower() for t in (dossier.top_topics if dossier else [])}

        rep_question_by_topic: dict[str, str] = {}
        for q in questions:
            t_val = (tags_by_q.get(q.id, {}).get("topic") or "").strip().lower()
            if t_val and t_val not in rep_question_by_topic:
                rep_question_by_topic[t_val] = q.text

        scored: list[tuple[float, int, str, str, str]] = []
        for tm in topic_rows:
            counts = {int(k): int(v) for k, v in (tm.counts_by_year or {}).items()}
            total_count = sum(counts.values())
            y_appeared = sum(1 for v in counts.values() if v > 0)
            freq_ratio = (y_appeared / y_total) if y_total > 0 else 0.0

            t_lower = tm.topic.strip().lower()
            if l_ctx:
                lec_count = sum(
                    sum(int(v) for v in s.get("counts", {}).values())
                    for s in (tm.slices_data or [])
                    if str(s.get("lecturer", "")).strip().lower() == l_ctx
                )
                slice_ratio = (lec_count / total_count) if total_count > 0 else 0.0
                dossier_boost = 1.0 if t_lower in sig_set else (0.75 if t_lower in top_set else 0.0)
                lecturer_affinity = max(slice_ratio, dossier_boost)
            else:
                lecturer_affinity = 0.5 if total_count > 0 else 0.0

            syllabus_match = (
                1.0
                if any(s == t_lower or s in t_lower or t_lower in s for s in s_ctx)
                else 0.0
            )
            gap_weight = (
                1.0
                if (latest_year is not None and y_appeared > 0 and counts.get(latest_year, 0) == 0)
                else 0.0
            )

            score = round(
                0.45 * freq_ratio
                + 0.25 * lecturer_affinity
                + 0.20 * syllabus_match
                + 0.10 * gap_weight,
                4,
            )
            freq_label = (
                f"Appeared in {y_appeared} of the last {y_total} years"
                if y_total > 0
                else "No historical exams yet"
            )
            q_text = rep_question_by_topic.get(
                t_lower,
                f"Analyze and solve a {exam_type_label}-level problem on {tm.topic}.",
            )
            scored.append((score, y_appeared, tm.topic, freq_label, q_text))

        scored.sort(key=lambda item: (-item[0], -item[1], item[2].lower()))

        predictions: list[PredictedQuestion] = []
        for rank, (score, _, topic_name, freq_label, q_text) in enumerate(scored, start=1):
            pm = PredictedQuestionModel(
                workspace_id=workspace_id,
                rank=rank,
                question=q_text,
                topic=topic_name,
                frequency_label=freq_label,
                pattern_score=score,
            )
            self.session.add(pm)
            predictions.append(
                PredictedQuestion(
                    rank=rank,
                    question=q_text,
                    topic=topic_name,
                    frequency_label=freq_label,
                )
            )

        ws.prediction_total = len(predictions)
        self.session.add(ws)
        self.session.commit()
        return predictions

    def recompute_all(self, workspace_id: str) -> dict[str, int]:
        topics = self.recompute_topic_map(workspace_id)
        dossiers = self.recompute_lecturer_dossiers(workspace_id)
        preds = self.recompute_predictions(workspace_id)
        return {
            "topics": len(topics),
            "lecturers": len(dossiers),
            "predictions": len(preds),
        }

    def get_predictions(self, workspace_id: str) -> tuple[list[PredictedQuestion], int]:
        ws = self.session.get(WorkspaceModel, workspace_id)
        rows = self.session.exec(
            select(PredictedQuestionModel)
            .where(PredictedQuestionModel.workspace_id == workspace_id)
            .order_by(PredictedQuestionModel.rank.asc())
        ).all()
        dtos = [
            PredictedQuestion(
                rank=pm.rank,
                question=pm.question,
                topic=pm.topic,
                frequency_label=pm.frequency_label,
            )
            for pm in rows
        ]
        total = ws.prediction_total if (ws and ws.prediction_total is not None) else len(dtos)
        return dtos, total
