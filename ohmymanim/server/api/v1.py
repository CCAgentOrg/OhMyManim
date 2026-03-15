"""API v1 routes - endpoints for video generation."""

import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from ohmymanim.server import __version__
from ohmymanim.server.api.models import (
    ApproveRequest,
    ApproveResponse,
    ErrorResponse,
    GenerateRequest,
    GenerateResponse,
    HealthResponse,
    JobDetail,
    JobList,
    JobStatus,
    VideoInfo,
)
from ohmymanim.server.checkpoint import get_checkpoint_manager
from ohmymanim.server.job_manager import get_job_manager
from ohmymanim.server.runner import run_video_generation


router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", version=__version__)


@router.post("/generate", response_model=GenerateResponse)
async def generate_video(request: GenerateRequest):
    """Start a new video generation job."""
    job_manager = get_job_manager()

    # Create job
    job = await job_manager.create_job(
        topic=request.topic,
        duration=request.duration,
        language=request.language,
        provider=request.provider,
        auto_approve=request.auto_approve,
    )

    # Start background task
    task = asyncio.create_task(run_video_generation(job.id))
    job_manager.register_task(job.id, task)

    return GenerateResponse(
        job_id=job.id,
        status=job.status,
        topic=job.topic,
        created_at=job.created_at,
    )


@router.get("/jobs", response_model=JobList)
async def list_jobs(limit: int = 50):
    """List all jobs."""
    job_manager = get_job_manager()
    jobs = await job_manager.list_jobs(limit=limit)
    
    return JobList(
        jobs=[
            JobDetail(
                id=j.id,
                topic=j.topic,
                status=j.status,
                duration=j.duration,
                language=j.language,
                provider=j.provider,
                created_at=j.created_at,
                updated_at=j.updated_at,
                progress=j.progress,
                current_step=j.current_step,
                error=j.error,
                checkpoint=j.checkpoint,
                result=j.result,
            )
            for j in jobs
        ],
        total=len(jobs),
    )


@router.get("/jobs/{job_id}", response_model=JobDetail)
async def get_job(job_id: str):
    """Get job details."""
    job_manager = get_job_manager()
    job = await job_manager.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    return JobDetail(
        id=job.id,
        topic=job.topic,
        status=job.status,
        duration=job.duration,
        language=job.language,
        provider=job.provider,
        created_at=job.created_at,
        updated_at=job.updated_at,
        progress=job.progress,
        current_step=job.current_step,
        error=job.error,
        checkpoint=job.checkpoint,
        result=job.result,
    )


@router.post("/jobs/{job_id}/approve", response_model=ApproveResponse)
async def approve_job(job_id: str, request: ApproveRequest):
    """Approve or reject a checkpoint."""
    job_manager = get_job_manager()
    checkpoint_manager = get_checkpoint_manager()

    # Get job
    job = await job_manager.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    # Check if job is awaiting approval
    if job.status != JobStatus.AWAITING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job {job_id} is not awaiting approval"
        )

    # Check if checkpoint exists
    checkpoint = await checkpoint_manager.get_checkpoint(job_id)
    if checkpoint is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No pending checkpoint for job {job_id}"
        )

    # Approve or reject
    success = await checkpoint_manager.approve(
        job_id,
        approved=request.approved,
        feedback=request.feedback,
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process approval"
        )

    # Update job status based on approval
    if request.approved:
        new_status = JobStatus.RENDERING
        message = "Approved - continuing to next phase"
    else:
        new_status = JobStatus.FAILED
        message = f"Rejected: {request.feedback or 'No feedback'}"

    await job_manager.update_status(job_id, new_status)

    return ApproveResponse(
        job_id=job_id,
        status=new_status,
        message=message,
    )


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a job."""
    job_manager = get_job_manager()
    job = await job_manager.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    # Cancel if running
    if job.status not in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
        await job_manager.cancel_job(job_id)

    # Delete
    deleted = await job_manager.delete_job(job_id)

    if deleted:
        return {"message": f"Job {job_id} deleted"}
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete job"
        )


@router.get("/videos/{job_id}", response_model=VideoInfo)
async def get_video(job_id: str):
    """Get video information."""
    job_manager = get_job_manager()
    job = await job_manager.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job {job_id} is not completed (status: {job.status})"
        )

    if job.result is None or not job.result.get("video_path"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No video found for job {job_id}"
        )

    video_path = job.result["video_path"]

    return VideoInfo(
        id=job_id,
        job_id=job_id,
        topic=job.topic,
        duration=job.duration,
        language=job.language,
        file_path=video_path,
        file_size=0,  # Could add file size check
        created_at=job.updated_at,
    )


@router.get("/videos/{job_id}/download")
async def download_video(job_id: str):
    """Download the generated video."""
    job_manager = get_job_manager()
    job = await job_manager.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job {job_id} is not completed"
        )

    if job.result is None or not job.result.get("video_path"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No video found for job {job_id}"
        )

    video_path = job.result["video_path"]

    # Check file exists
    from pathlib import Path
    if not Path(video_path).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video file not found"
        )

    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=f"{job.topic[:30]}_{job_id}.mp4"
    )
