"""Pydantic models for API requests and responses."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    """Job status enum."""
    PENDING = "pending"
    RESEARCHING = "researching"
    SCRIPTING = "scripting"
    AWAITING_APPROVAL = "awaiting_approval"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CheckpointType(str, Enum):
    """Checkpoint type enum."""
    RESEARCH = "research"
    SCRIPT = "script"
    RENDER = "render"


class GenerateRequest(BaseModel):
    """Request to generate a video."""
    topic: str = Field(..., description="Topic for the video")
    duration: int = Field(60, description="Video duration in seconds")
    language: str = Field("en", description="Language for TTS (en or ta)")
    provider: Optional[str] = Field(None, description="LLM provider to use")
    auto_approve: bool = Field(False, description="Skip human approval checkpoints")


class GenerateResponse(BaseModel):
    """Response from video generation request."""
    job_id: str
    status: JobStatus
    topic: str
    created_at: datetime


class JobDetail(BaseModel):
    """Detailed job information."""
    id: str
    topic: str
    status: JobStatus
    duration: int
    language: str
    provider: Optional[str]
    created_at: datetime
    updated_at: datetime
    progress: int = Field(0, ge=0, le=100)
    current_step: Optional[str] = None
    error: Optional[str] = None
    checkpoint: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None


class JobList(BaseModel):
    """List of jobs."""
    jobs: List[JobDetail]
    total: int


class ApproveRequest(BaseModel):
    """Request to approve a checkpoint."""
    approved: bool = Field(..., description="Whether to approve or reject")
    feedback: Optional[str] = Field(None, description="Feedback for rejection")


class ApproveResponse(BaseModel):
    """Response from approval."""
    job_id: str
    status: JobStatus
    message: str


class VideoInfo(BaseModel):
    """Video information."""
    id: str
    job_id: str
    topic: str
    duration: int
    language: str
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    created_at: datetime


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
