"""CLI commands for OhMyManim."""

import os
import sys
from typing import Optional

import click

from ohmymanim.cli.client import APIClient
from ohmymanim.cli.ui import (
    console,
    print_error,
    print_info,
    print_job_detail,
    print_jobs_table,
    print_status,
    print_success,
    ProgressTracker,
)


@click.group()
@click.option(
    "--server",
    "-s",
    default=os.environ.get("OHMYMANIM_SERVER_URL", "http://localhost:8000"),
    help="Server URL",
)
@click.pass_context
def cli(ctx: click.Context, server: str) -> None:
    """OhMyManim CLI - Video generation client."""
    ctx.ensure_object(dict)
    ctx.obj["server"] = server


@cli.command("create")
@click.argument("topic")
@click.option("--duration", "-d", default=60, help="Video duration in seconds")
@click.option("--language", "-l", default="en", type=click.Choice(["en", "ta"]), help="TTS language")
@click.option("--provider", "-p", default=None, help="LLM provider (openai, anthropic, ollama)")
@click.option("--auto-approve", "-a", is_flag=True, help="Skip approval checkpoints")
@click.option("--watch", "-w", is_flag=True, help="Watch job progress")
@click.pass_context
def create(
    ctx: click.Context,
    topic: str,
    duration: int,
    language: str,
    provider: Optional[str],
    auto_approve: bool,
    watch: bool,
) -> None:
    """Create a new video generation job."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            # Create job
            print_status(f"Creating video job for: {topic}")
            result = client.create_job(
                topic=topic,
                duration=duration,
                language=language,
                provider=provider,
                auto_approve=auto_approve,
            )

            job_id = result["job_id"]
            print_success(f"Job created: {job_id}")

            if watch:
                watch_job(client, job_id)
            else:
                print_info(f"Use 'ohmymanim status {job_id}' to check progress")

        except Exception as e:
            print_error(f"Failed to create job: {e}")
            sys.exit(1)


@cli.command("status")
@click.argument("job_id")
@click.pass_context
def status(ctx: click.Context, job_id: str) -> None:
    """Get job status."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            job = client.get_job(job_id)
            print_job_detail(job)
        except Exception as e:
            print_error(f"Failed to get job: {e}")
            sys.exit(1)


@cli.command("list")
@click.option("--limit", "-n", default=20, help="Number of jobs to show")
@click.pass_context
def list_jobs(ctx: click.Context, limit: int) -> None:
    """List all jobs."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            result = client.list_jobs(limit=limit)
            jobs = result.get("jobs", [])
            if jobs:
                print_jobs_table(jobs)
            else:
                print_info("No jobs found")
        except Exception as e:
            print_error(f"Failed to list jobs: {e}")
            sys.exit(1)


@cli.command("approve")
@click.argument("job_id")
@click.option("--reject", "-r", is_flag=True, help="Reject instead of approve")
@click.option("--feedback", "-f", default=None, help="Feedback for rejection")
@click.pass_context
def approve(ctx: click.Context, job_id: str, reject: bool, feedback: Optional[str]) -> None:
    """Approve or reject a job checkpoint."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            result = client.approve_job(
                job_id=job_id,
                approved=not reject,
                feedback=feedback,
            )
            print_success(result["message"])
        except Exception as e:
            print_error(f"Failed to approve job: {e}")
            sys.exit(1)


@cli.command("cancel")
@click.argument("job_id")
@click.pass_context
def cancel(ctx: click.Context, job_id: str) -> None:
    """Cancel a running job."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            result = client.cancel_job(job_id)
            print_success(f"Job {job_id} cancelled")
        except Exception as e:
            print_error(f"Failed to cancel job: {e}")
            sys.exit(1)


@cli.command("delete")
@click.argument("job_id")
@click.pass_context
def delete(ctx: click.Context, job_id: str) -> None:
    """Delete a job."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            client.delete_job(job_id)
            print_success(f"Job {job_id} deleted")
        except Exception as e:
            print_error(f"Failed to delete job: {e}")
            sys.exit(1)


@cli.command("download")
@click.argument("job_id")
@click.option("--output", "-o", default=None, help="Output file path")
@click.pass_context
def download(ctx: click.Context, job_id: str, output: Optional[str]) -> None:
    """Download completed video."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        try:
            # Get video info first
            video_info = client.get_video(job_id)

            if output is None:
                output = f"{video_info['topic'][:30]}_{job_id}.mp4"

            print_status(f"Downloading to {output}...")

            client.download_video(job_id, output)

            print_success(f"Video downloaded: {output}")

        except Exception as e:
            print_error(f"Failed to download video: {e}")
            sys.exit(1)


@cli.command("watch")
@click.argument("job_id")
@click.pass_context
def watch(ctx: click.Context, job_id: str) -> None:
    """Watch job progress."""
    server = ctx.obj["server"]

    with APIClient(server) as client:
        watch_job(client, job_id)


def watch_job(client: APIClient, job_id: str) -> None:
    """Watch job until completion."""
    import time

    print_status(f"Watching job {job_id}...")

    while True:
        try:
            job = client.get_job(job_id)
            status = job.get("status")
            progress = job.get("progress", 0)
            step = job.get("current_step", "")

            # Clear line and print status
            console.print(f"\r  {status:20} | {progress:3d}% | {step:40}", end="")

            if status in ("completed", "failed", "cancelled"):
                console.print()  # Newline
                print_job_detail(job)
                break

            time.sleep(2)

        except KeyboardInterrupt:
            console.print("\nStopped watching")
            break
        except Exception as e:
            print_error(f"Error: {e}")
            break


# Export CLI for main.py
__all__ = ["cli"]
