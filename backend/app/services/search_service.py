from collections import defaultdict
from typing import Optional
from sqlmodel import Session, select
from app.infrastructure.ai import (
    MultiProviderAiAdapter,
    cosine_similarity,
    get_ai_adapter,
)
from app.infrastructure.db.models import (
    PracticeItemModel,
    PredictedQuestionModel,
    QuestionModel,
    QuestionTagModel,
    SourceFileModel,
    TopicStatModel,
    WorkspaceModel,
)
from app.schemas.domain import SearchResult
from app.services.workspace_service import owned_by


def _keyword_score(query: str, *fields: Optional[str]) -> float:
    q = query.strip().lower()
    if not q:
        return 0.0
    tokens = [tok for tok in q.split() if tok]
    combined = " ".join((f or "").lower() for f in fields)
    if not combined:
        return 0.0
    if q in combined:
        return 1.0
    matched = sum(1 for tok in tokens if tok in combined)
    return (matched / len(tokens)) * 0.7 if tokens else 0.0


def _matches_filters(
    *,
    topic_val: Optional[str],
    year_val: Optional[int],
    lecturer_val: Optional[str],
    topic_filter: Optional[str],
    year_filter: Optional[int],
    lecturer_filter: Optional[str],
) -> bool:
    if topic_filter:
        if not topic_val or topic_filter.lower() not in topic_val.lower():
            return False
    if year_filter is not None:
        if year_val != year_filter:
            return False
    if lecturer_filter:
        if not lecturer_val or lecturer_filter.lower() not in lecturer_val.lower():
            return False
    return True


async def search_across_workspaces_service(
    session: Session,
    *,
    user_id: str,
    q: str = "",
    workspace: Optional[str] = None,
    course: Optional[str] = None,
    topic: Optional[str] = None,
    year: Optional[int] = None,
    lecturer: Optional[str] = None,
    limit: int = 50,
    ai_adapter: Optional[MultiProviderAiAdapter] = None,
) -> list[SearchResult]:
    q_clean = (q or "").strip()
    ws_filter = (workspace or "").strip() or None
    course_filter = (course or "").strip() or None
    topic_filter = (topic or "").strip() or None
    lecturer_filter = (lecturer or "").strip() or None

    has_any_filter = any(
        [ws_filter, course_filter, topic_filter, year is not None, lecturer_filter]
    )
    if not q_clean and not has_any_filter:
        return []

    workspaces = list(session.exec(select(WorkspaceModel).where(owned_by(user_id))).all())
    if ws_filter:
        workspaces = [w for w in workspaces if w.id == ws_filter]
    if course_filter:
        workspaces = [w for w in workspaces if course_filter.lower() in w.name.lower()]
    if not workspaces:
        return []

    ws_by_id = {w.id: w for w in workspaces}
    ws_ids = list(ws_by_id.keys())

    query_vec: Optional[list[float]] = None
    if q_clean:
        adapter = ai_adapter or get_ai_adapter()
        query_vec = await adapter.embed_query(q_clean)

    # Preload source files & question tags for candidate workspaces
    files = session.exec(
        select(SourceFileModel).where(SourceFileModel.workspace_id.in_(ws_ids))  # type: ignore[attr-defined]
    ).all()
    files_by_id = {f.id: f for f in files}

    questions = list(
        session.exec(
            select(QuestionModel).where(QuestionModel.workspace_id.in_(ws_ids))  # type: ignore[attr-defined]
        ).all()
    )
    q_ids = [item.id for item in questions]
    tags_by_q: dict[str, dict[str, str]] = defaultdict(dict)
    if q_ids:
        tag_rows = session.exec(
            select(QuestionTagModel).where(QuestionTagModel.question_id.in_(q_ids))  # type: ignore[attr-defined]
        ).all()
        for tr in tag_rows:
            tags_by_q[tr.question_id][tr.tag_key] = tr.value

    candidates: list[tuple[float, SearchResult]] = []

    # 1. Extracted Questions
    for qm in questions:
        ws = ws_by_id[qm.workspace_id]
        sf = files_by_id.get(qm.source_file_id)
        qtags = tags_by_q.get(qm.id, {})
        q_topic = qtags.get("topic")
        yr_raw = qtags.get("year")
        q_year = int(yr_raw) if yr_raw and yr_raw.isdigit() else (sf.year if sf else None)
        q_lecturer = qtags.get("lecturer") or (sf.lecturer if sf else None)

        if not _matches_filters(
            topic_val=q_topic,
            year_val=q_year,
            lecturer_val=q_lecturer,
            topic_filter=topic_filter,
            year_filter=year,
            lecturer_filter=lecturer_filter,
        ):
            continue

        kw = _keyword_score(q_clean, qm.text, q_topic, q_lecturer, ws.name)
        sem = (
            max(0.0, cosine_similarity(query_vec, qm.embedding))
            if (query_vec and qm.embedding)
            else 0.0
        )
        if q_clean and kw == 0.0 and sem < 0.2:
            continue
        score = (kw * 1.2 + sem * 0.6) if q_clean else 0.5
        candidates.append(
            (
                score,
                SearchResult(
                    workspace_id=ws.id,
                    workspace_name=ws.name,
                    kind="question",
                    text=qm.text,
                    topic=q_topic,
                    year=q_year,
                    lecturer=q_lecturer,
                ),
            )
        )

    # 2. Practice Items
    practice_items = session.exec(
        select(PracticeItemModel).where(PracticeItemModel.workspace_id.in_(ws_ids))  # type: ignore[attr-defined]
    ).all()
    for pi in practice_items:
        ws = ws_by_id[pi.workspace_id]
        if not _matches_filters(
            topic_val=pi.topic,
            year_val=None,
            lecturer_val=None,
            topic_filter=topic_filter,
            year_filter=year,
            lecturer_filter=lecturer_filter,
        ):
            continue
        kw = _keyword_score(q_clean, pi.prompt, pi.topic, ws.name)
        if q_clean and kw == 0.0:
            continue
        score = kw if q_clean else 0.4
        candidates.append(
            (
                score,
                SearchResult(
                    workspace_id=ws.id,
                    workspace_name=ws.name,
                    kind="question",
                    text=pi.prompt,
                    topic=pi.topic,
                ),
            )
        )

    # 3. Predicted Questions (insights)
    predictions = session.exec(
        select(PredictedQuestionModel).where(PredictedQuestionModel.workspace_id.in_(ws_ids))  # type: ignore[attr-defined]
    ).all()
    for pm in predictions:
        ws = ws_by_id[pm.workspace_id]
        if not _matches_filters(
            topic_val=pm.topic,
            year_val=None,
            lecturer_val=None,
            topic_filter=topic_filter,
            year_filter=year,
            lecturer_filter=lecturer_filter,
        ):
            continue
        kw = _keyword_score(q_clean, pm.question, pm.topic, ws.name)
        if q_clean and kw == 0.0:
            continue
        score = (kw + 0.1) if q_clean else 0.45
        candidates.append(
            (
                score,
                SearchResult(
                    workspace_id=ws.id,
                    workspace_name=ws.name,
                    kind="insight",
                    text=pm.question,
                    topic=pm.topic,
                ),
            )
        )

    # 4. Topic Stats (insights)
    topic_stats = session.exec(
        select(TopicStatModel).where(TopicStatModel.workspace_id.in_(ws_ids))  # type: ignore[attr-defined]
    ).all()
    for ts in topic_stats:
        ws = ws_by_id[ts.workspace_id]
        counts = ts.counts_by_year or {}
        if not _matches_filters(
            topic_val=ts.topic,
            year_val=year if (year is not None and counts.get(str(year), 0) > 0) else None,
            lecturer_val=None,
            topic_filter=topic_filter,
            year_filter=year,
            lecturer_filter=lecturer_filter,
        ):
            continue
        total = sum(int(v) for v in counts.values())
        summary = f"{ts.topic}: {total} questions across {len(counts)} years"
        kw = _keyword_score(q_clean, ts.topic, summary, ws.name)
        if q_clean and kw == 0.0:
            continue
        score = kw if q_clean else 0.35
        candidates.append(
            (
                score,
                SearchResult(
                    workspace_id=ws.id,
                    workspace_name=ws.name,
                    kind="insight",
                    text=summary,
                    topic=ts.topic,
                ),
            )
        )

    candidates.sort(key=lambda item: -item[0])
    seen_keys: set[tuple[str, str, str]] = set()
    results: list[SearchResult] = []
    for _, res in candidates:
        dedup_key = (res.workspace_id, res.kind, res.text)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        results.append(res)
        if len(results) >= limit:
            break
    return results

