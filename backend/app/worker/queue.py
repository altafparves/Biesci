import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, Optional
import uuid
from sqlmodel import Session
from app.infrastructure.db.models import ProcessingJobModel
from app.infrastructure.db.session import get_engine

JobCoroutine = Callable[[str], Awaitable[dict[str, Any]]]


class AsyncJobQueue:
    """Tracks background jobs in the processing_jobs table and runs async coroutines safely."""

    def create_job(
        self,
        *,
        workspace_id: str,
        job_type: str,
        initial_payload: Optional[dict[str, Any]] = None,
    ) -> ProcessingJobModel:
        job = ProcessingJobModel(
            id=f"job-{uuid.uuid4().hex[:10]}",
            workspace_id=workspace_id,
            job_type=job_type,
            status="queued",
            progress_pct=0,
            result_payload=initial_payload or {},
        )
        with Session(get_engine()) as session:
            session.add(job)
            session.commit()
            session.refresh(job)
        return job

    def update_job(
        self,
        job_id: str,
        *,
        status: Optional[str] = None,
        progress_pct: Optional[int] = None,
        result_payload: Optional[dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ) -> Optional[ProcessingJobModel]:
        with Session(get_engine()) as session:
            job = session.get(ProcessingJobModel, job_id)
            if job is None:
                return None
            if status is not None:
                job.status = status
            if progress_pct is not None:
                job.progress_pct = progress_pct
            if result_payload is not None:
                job.result_payload = result_payload
            if error_message is not None:
                job.error_message = error_message
            job.updated_at = datetime.now(timezone.utc)
            session.add(job)
            session.commit()
            session.refresh(job)
            return job

    def get_job(self, job_id: str) -> Optional[ProcessingJobModel]:
        with Session(get_engine()) as session:
            return session.get(ProcessingJobModel, job_id)

    async def run_job(
        self,
        *,
        workspace_id: str,
        job_type: str,
        work: JobCoroutine,
    ) -> ProcessingJobModel:
        """Creates a ProcessingJobModel row and executes the async work, updating status transitions."""
        job = self.create_job(workspace_id=workspace_id, job_type=job_type)
        self.update_job(job.id, status="running", progress_pct=15)
        try:
            result = await work(job.id)
            updated = self.update_job(
                job.id,
                status="completed",
                progress_pct=100,
                result_payload=result,
            )
            return updated or job
        except Exception as exc:
            failed = self.update_job(
                job.id,
                status="failed",
                error_message=str(exc),
            )
            return failed or job

    def enqueue_background(
        self,
        *,
        workspace_id: str,
        job_type: str,
        work: JobCoroutine,
    ) -> ProcessingJobModel:
        """Creates a queued job immediately and schedules async execution on the running event loop."""
        job = self.create_job(workspace_id=workspace_id, job_type=job_type)

        async def _runner() -> None:
            self.update_job(job.id, status="running", progress_pct=15)
            try:
                result = await work(job.id)
                self.update_job(
                    job.id,
                    status="completed",
                    progress_pct=100,
                    result_payload=result,
                )
            except Exception as exc:
                self.update_job(job.id, status="failed", error_message=str(exc))

        asyncio.create_task(_runner())
        return job


job_queue = AsyncJobQueue()
