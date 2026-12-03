import io
import json
import os
from pathlib import Path
from typing import Optional
import zipfile
from sqlmodel import Session, select
from app.infrastructure.db.models import (
    ProcessingJobModel,
    QuestionModel,
    SourceFileModel,
    WorkspaceModel,
)
from app.infrastructure.storage import get_file_storage
from app.schemas.export import ExportJobResponse
from app.services.workspace_service import (
    can_access_workspace,
    hydrate_question_dto,
    hydrate_workspace,
    owned_by,
)
from app.worker.hub import processing_hub
from app.worker.queue import job_queue


async def build_workspace_export_zip(
    session: Session, workspace_id: str, user_id: str
) -> Optional[bytes]:
    """Assemble a portable ZIP archive for a single workspace or all of the user's workspaces."""
    if workspace_id == "all":
        workspaces = list(session.exec(select(WorkspaceModel).where(owned_by(user_id))).all())
    else:
        ws = session.get(WorkspaceModel, workspace_id)
        if ws is None or not can_access_workspace(ws, user_id):
            return None
        workspaces = [ws]

    storage = get_file_storage()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        readme_lines = [
            "# Biesci Portable Workspace Export",
            "",
            f"Scope: `{workspace_id}`",
            f"Workspaces included: {len(workspaces)}",
            "",
            "Each workspace folder contains:",
            "- `metadata.json`: Workspace summary, exam context, and source file list",
            "- `extracted_questions.json`: Extracted questions with 5-tag metadata",
            "- `insights.json`: Topic map, lecturer dossiers, and ranked exam predictions",
            "- `practice_set.json`: Generated practice items and self-report ratings",
            "- `originals/`: Uploaded exam source binaries (when available in storage)",
        ]
        zf.writestr("README.md", "\n".join(readme_lines) + "\n")

        for ws_model in workspaces:
            prefix = f"workspaces/{ws_model.id}"
            ws_dto = hydrate_workspace(session, ws_model)

            metadata_payload = {
                "id": ws_dto.id,
                "name": ws_dto.name,
                "questionCount": ws_dto.question_count,
                "lastActivity": ws_dto.last_activity,
                "fileCount": ws_dto.file_count,
                "years": ws_dto.years,
                "context": ws_dto.context.model_dump(by_alias=True),
                "files": [f.model_dump(by_alias=True) for f in ws_dto.files],
            }
            zf.writestr(f"{prefix}/metadata.json", json.dumps(metadata_payload, indent=2))

            q_models = session.exec(
                select(QuestionModel)
                .where(QuestionModel.workspace_id == ws_model.id)
                .order_by(QuestionModel.question_number.asc())
            ).all()
            q_dtos = [hydrate_question_dto(session, q).model_dump(by_alias=True) for q in q_models]
            zf.writestr(f"{prefix}/extracted_questions.json", json.dumps(q_dtos, indent=2))

            insights_payload = {
                "topicMap": [r.model_dump(by_alias=True) for r in ws_dto.topic_map],
                "dossiers": [d.model_dump(by_alias=True) for d in ws_dto.dossiers],
                "predictions": [p.model_dump(by_alias=True) for p in ws_dto.predictions],
                "predictionTotal": ws_dto.prediction_total,
            }
            zf.writestr(f"{prefix}/insights.json", json.dumps(insights_payload, indent=2))

            practice_payload = [p.model_dump(by_alias=True) for p in ws_dto.practice_set]
            zf.writestr(f"{prefix}/practice_set.json", json.dumps(practice_payload, indent=2))

            source_files = session.exec(
                select(SourceFileModel).where(SourceFileModel.workspace_id == ws_model.id)
            ).all()
            used_names: set[str] = set()
            for sf in source_files:
                if not sf.storage_path:
                    continue
                raw_bytes = storage.get_file_bytes(sf.storage_path)
                if raw_bytes is None:
                    continue
                # Keep only the base name, and keep both copies when two uploads share it.
                file_name = Path(sf.name.replace("\\", "/")).name or sf.id
                if file_name in used_names:
                    file_name = f"{sf.id}_{file_name}"
                used_names.add(file_name)
                zf.writestr(f"{prefix}/originals/{file_name}", raw_bytes)

    return buf.getvalue()


async def create_export_job_service(
    session: Session, workspace_id: str, user_id: str
) -> Optional[ExportJobResponse]:
    if workspace_id != "all" and session.get(WorkspaceModel, workspace_id) is None:
        return None

    async def _work(job_id: str) -> dict[str, str]:
        archive_bytes = await build_workspace_export_zip(session, workspace_id, user_id)
        if archive_bytes is None:
            raise ValueError(f"Workspace '{workspace_id}' not found")
        base_dir = Path(
            os.environ.get("LOCAL_STORAGE_DIR")
            or (Path(__file__).resolve().parents[2] / ".storage")
        )
        export_dir = base_dir / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        archive_path = export_dir / f"{job_id}.zip"
        archive_path.write_bytes(archive_bytes)
        return {
            "archivePath": str(archive_path),
            "workspaceId": workspace_id,
            "ownerId": user_id,
        }

    job = await job_queue.run_job(
        workspace_id=workspace_id,
        job_type="workspace_export",
        work=_work,
    )
    download_url = f"/api/v1/workspaces/{workspace_id}/export/{job.id}"
    await processing_hub.publish(
        "ExportReady",
        workspace_id,
        {"jobId": job.id, "downloadUrl": download_url},
    )
    return ExportJobResponse(
        job_id=job.id,
        status=job.status,
        download_url=download_url,
    )


def get_export_zip_for_job(
    session: Session, workspace_id: str, job_id: str, user_id: str
) -> Optional[bytes]:
    job = session.get(ProcessingJobModel, job_id)
    if (
        job is None
        or job.workspace_id != workspace_id
        or job.job_type != "workspace_export"
    ):
        return None
    # An "all" export holds one user's data, so only that user may download it.
    if (job.result_payload or {}).get("ownerId") != user_id:
        return None
    archive_path_str = (job.result_payload or {}).get("archivePath")
    if not archive_path_str:
        return None
    archive_path = Path(archive_path_str)
    if not archive_path.exists():
        return None
    return archive_path.read_bytes()
