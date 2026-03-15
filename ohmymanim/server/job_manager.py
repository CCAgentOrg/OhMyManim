"""Job management system - in-memory job queue and progress tracking."""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, Optional

from ohmymanim.server.api.models import JobStatus


@dataclass
class Job:
    """Job data structure."""
    id: str
    topic: str
    status: JobStatus
    duration: int
    language: str
    provider: Optional[str]
    created_at: datetime
    updated_at: datetime
    progress: int = 0
    current_step: Optional[str] = None
    error: Optional[str] = None
    checkpoint: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    auto_approve: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "topic": self.topic,
            "status": self.status.value,
            "duration": self.duration,
            "language": self.language,
            "provider": self.provider,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "progress": self.progress,
            "current_step": self.current_step,
            "error": self.error,
            "checkpoint": self.checkpoint,
            "result": self.result,
        }


class JobManager:
    """In-memory job manager."""

    def __init__(self):
        self._jobs: Dict[str, Job] = {}
        self._lock = asyncio.Lock()
        self._running_tasks: Dict[str, asyncio.Task] = {}

    async def create_job(
        self,
        topic: str,
        duration: int = 60,
        language: str = "en",
        provider: Optional[str] = None,
        auto_approve: bool = False,
    ) -> Job:
        """Create a new job."""
        async with self._lock:
            job_id = str(uuid.uuid4())[:8]
            now = datetime.utcnow()
            job = Job(
                id=job_id,
                topic=topic,
                status=JobStatus.PENDING,
                duration=duration,
                language=language,
                provider=provider,
                created_at=now,
                updated_at=now,
                auto_approve=auto_approve,
            )
            self._jobs[job_id] = job
            return job

    async def get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID."""
        async with self._lock:
            return self._jobs.get(job_id)

    async def list_jobs(self, limit: int = 50) -> list[Job]:
        """List all jobs."""
        async with self._lock:
            jobs = sorted(
                self._jobs.values(),
                key=lambda j: j.created_at,
                reverse=True
            )
            return jobs[:limit]

    async def update_status(
        self,
        job_id: str,
        status: JobStatus,
        progress: Optional[int] = None,
        current_step: Optional[str] = None,
        error: Optional[str] = None,
        checkpoint: Optional[Dict[str, Any]] = None,
        result: Optional[Dict[str, Any]] = None,
    ) -> Optional[Job]:
        """Update job status."""
        async with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None

            job.status = status
            job.updated_at = datetime.utcnow()

            if progress is not None:
                job.progress = progress
            if current_step is not None:
                job.current_step = current_step
            if error is not None:
                job.error = error
            if checkpoint is not None:
                job.checkpoint = checkpoint
            if result is not None:
                job.result = result

            return job

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a job."""
        async with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return False

            if job.status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
                return False

            job.status = JobStatus.CANCELLED
            job.updated_at = datetime.utcnow()

            # Cancel running task if any
            task = self._running_tasks.get(job_id)
            if task and not task.done():
                task.cancel()

            return True

    async def delete_job(self, job_id: str) -> bool:
        """Delete a job."""
        async with self._lock:
            if job_id in self._jobs:
                del self._jobs[job_id]
                return True
            return False

    def register_task(self, job_id: str, task: asyncio.Task) -> None:
        """Register a running task."""
        self._running_tasks[job_id] = task

    def unregister_task(self, job_id: str) -> None:
        """Unregister a task."""
        self._running_tasks.pop(job_id, None)


# Global job manager instance
_job_manager: Optional[JobManager] = None


def get_job_manager() -> JobManager:
    """Get the global job manager instance."""
    global _job_manager
    if _job_manager is None:
        _job_manager = JobManager()
    return _job_manager
