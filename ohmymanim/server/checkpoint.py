"""Human checkpoint handling and approval flow."""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

from ohmymanim.server.api.models import CheckpointType, JobStatus


@dataclass
class Checkpoint:
    """Checkpoint data structure."""
    job_id: str
    checkpoint_type: CheckpointType
    data: Dict[str, Any]
    created_at: datetime
    approved: Optional[bool] = None
    feedback: Optional[str] = None
    responded_at: Optional[datetime] = None


class CheckpointManager:
    """Manages human-in-the-loop checkpoints."""

    def __init__(self):
        self._checkpoints: Dict[str, Checkpoint] = {}
        self._pending_events: Dict[str, asyncio.Event] = {}
        self._lock = asyncio.Lock()

    async def create_checkpoint(
        self,
        job_id: str,
        checkpoint_type: CheckpointType,
        data: Dict[str, Any],
    ) -> Checkpoint:
        """Create a new checkpoint."""
        async with self._lock:
            checkpoint = Checkpoint(
                job_id=job_id,
                checkpoint_type=checkpoint_type,
                data=data,
                created_at=datetime.utcnow(),
            )
            self._checkpoints[job_id] = checkpoint
            self._pending_events[job_id] = asyncio.Event()
            return checkpoint

    async def get_checkpoint(self, job_id: str) -> Optional[Checkpoint]:
        """Get checkpoint for a job."""
        async with self._lock:
            return self._checkpoints.get(job_id)

    async def approve(
        self,
        job_id: str,
        approved: bool,
        feedback: Optional[str] = None,
    ) -> bool:
        """Approve or reject a checkpoint."""
        async with self._lock:
            checkpoint = self._checkpoints.get(job_id)
            if checkpoint is None:
                return False

            checkpoint.approved = approved
            checkpoint.feedback = feedback
            checkpoint.responded_at = datetime.utcnow()

            # Signal waiting task
            event = self._pending_events.get(job_id)
            if event:
                event.set()

            return True

    async def wait_for_approval(
        self,
        job_id: str,
        timeout: float = 3600.0,
    ) -> tuple[bool, Optional[str]]:
        """Wait for checkpoint approval.
        
        Returns:
            Tuple of (approved, feedback)
        """
        event = self._pending_events.get(job_id)
        if event is None:
            return False, None

        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            return False, "Approval timeout"

        checkpoint = self._checkpoints.get(job_id)
        if checkpoint:
            return checkpoint.approved, checkpoint.feedback
        return False, None

    async def clear_checkpoint(self, job_id: str) -> None:
        """Clear checkpoint after processing."""
        async with self._lock:
            self._checkpoints.pop(job_id, None)
            self._pending_events.pop(job_id, None)

    def has_pending(self, job_id: str) -> bool:
        """Check if job has pending checkpoint."""
        return job_id in self._pending_events


# Global checkpoint manager instance
_checkpoint_manager: Optional[CheckpointManager] = None


def get_checkpoint_manager() -> CheckpointManager:
    """Get the global checkpoint manager instance."""
    global _checkpoint_manager
    if _checkpoint_manager is None:
        _checkpoint_manager = CheckpointManager()
    return _checkpoint_manager
