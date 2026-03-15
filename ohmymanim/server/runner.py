"""Async task runner for video generation pipeline."""

import asyncio
from typing import Any, Dict, Optional

from ohmymanim.agents.composer import VideoComposer
from ohmymanim.llm.factory import get_provider
from ohmymanim.server.api.models import CheckpointType, JobStatus
from ohmymanim.server.checkpoint import get_checkpoint_manager
from ohmymanim.server.job_manager import get_job_manager


async def run_video_generation(job_id: str) -> None:
    """Run video generation pipeline for a job.
    
    This is the main async task that runs the full pipeline:
    Research → Script → TTS → Manim → Video → Merge
    """
    job_manager = get_job_manager()
    checkpoint_manager = get_checkpoint_manager()

    # Get job
    job = await job_manager.get_job(job_id)
    if job is None:
        return

    try:
        # Initialize LLM provider
        provider = None
        if job.provider:
            provider = get_provider(job.provider)

        # Update status to researching
        await job_manager.update_status(
            job_id,
            JobStatus.RESEARCHING,
            progress=10,
            current_step="Researching topic..."
        )

        # Phase 1: Research
        # Create composer with provider
        composer = VideoComposer(
            llm=provider,
            config={
                "duration": job.duration,
                "language": job.language,
            },
        )

        # Run research
        research_result = await composer.run_research(job.topic)

        if not research_result.success:
            await job_manager.update_status(
                job_id,
                JobStatus.FAILED,
                error=research_result.error,
            )
            return

        # Create checkpoint for research
        await checkpoint_manager.create_checkpoint(
            job_id,
            CheckpointType.RESEARCH,
            {"research": research_result.data}
        )

        # Update status to awaiting approval
        await job_manager.update_status(
            job_id,
            JobStatus.AWAITING_APPROVAL,
            progress=25,
            current_step="Research complete - awaiting approval",
            checkpoint={"type": "research", "data": research_result.data}
        )

        # Wait for approval (or auto-approve)
        if job.auto_approve:
            await checkpoint_manager.approve(job_id, approved=True)
        else:
            approved, feedback = await checkpoint_manager.wait_for_approval(job_id)
            if not approved:
                await job_manager.update_status(
                    job_id,
                    JobStatus.FAILED,
                    error=f"Research rejected: {feedback}",
                )
                await checkpoint_manager.clear_checkpoint(job_id)
                return

        # Clear checkpoint
        await checkpoint_manager.clear_checkpoint(job_id)

        # Phase 2: Script
        await job_manager.update_status(
            job_id,
            JobStatus.SCRIPTING,
            progress=30,
            current_step="Creating scene script..."
        )

        script_result = await composer.run_script(research_result.data)

        if not script_result.success:
            await job_manager.update_status(
                job_id,
                JobStatus.FAILED,
                error=script_result.error,
            )
            return

        # Create checkpoint for script
        await checkpoint_manager.create_checkpoint(
            job_id,
            CheckpointType.SCRIPT,
            {"script": script_result.data}
        )

        # Update status to awaiting approval
        await job_manager.update_status(
            job_id,
            JobStatus.AWAITING_APPROVAL,
            progress=50,
            current_step="Script complete - awaiting approval",
            checkpoint={"type": "script", "data": script_result.data}
        )

        # Wait for approval (or auto-approve)
        if job.auto_approve:
            await checkpoint_manager.approve(job_id, approved=True)
        else:
            approved, feedback = await checkpoint_manager.wait_for_approval(job_id)
            if not approved:
                await job_manager.update_status(
                    job_id,
                    JobStatus.FAILED,
                    error=f"Script rejected: {feedback}",
                )
                await checkpoint_manager.clear_checkpoint(job_id)
                return

        # Clear checkpoint
        await checkpoint_manager.clear_checkpoint(job_id)

        # Phase 3: TTS
        await job_manager.update_status(
            job_id,
            JobStatus.RENDERING,
            progress=60,
            current_step="Generating audio..."
        )

        tts_result = await composer.run_tts(script_result.data)

        if not tts_result.success:
            await job_manager.update_status(
                job_id,
                JobStatus.FAILED,
                error=tts_result.error,
            )
            return

        # Phase 4: Manim rendering
        await job_manager.update_status(
            job_id,
            JobStatus.RENDERING,
            progress=70,
            current_step="Rendering Manim video..."
        )

        manim_result = await composer.run_manim(script_result.data)

        if not manim_result.success:
            await job_manager.update_status(
                job_id,
                JobStatus.FAILED,
                error=manim_result.error,
            )
            return

        # Phase 5: Video merge
        await job_manager.update_status(
            job_id,
            JobStatus.RENDERING,
            progress=90,
            current_step="Merging video and audio..."
        )

        video_result = await composer.run_video(manim_result.data)

        if not video_result.success:
            await job_manager.update_status(
                job_id,
                JobStatus.FAILED,
                error=video_result.error,
            )
            return

        # Complete!
        await job_manager.update_status(
            job_id,
            JobStatus.COMPLETED,
            progress=100,
            current_step="Complete",
            result={
                "video_path": video_result.data.get("video_path"),
                "duration": video_result.data.get("duration"),
            }
        )

    except asyncio.CancelledError:
        await job_manager.update_status(
            job_id,
            JobStatus.CANCELLED,
            error="Job cancelled",
        )
        checkpoint_manager.clear_checkpoint(job_id)

    except Exception as e:
        await job_manager.update_status(
            job_id,
            JobStatus.FAILED,
            error=str(e),
        )
        checkpoint_manager.clear_checkpoint(job_id)

    finally:
        job_manager.unregister_task(job_id)
