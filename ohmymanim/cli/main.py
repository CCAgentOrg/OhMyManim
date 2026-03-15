#!/usr/bin/env python
"""OhMyManim CLI - Main entry point."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import click
from rich.console import Console
from rich.table import Table

from ohmymanim import __version__
from ohmymanim.llm import get_provider, list_available_providers
from ohmymanim.config import get_config
from ohmymanim.constants import VERSION, APP_NAME, DESCRIPTION


console = Console()


@click.group()
@click.version_option(version=VERSION, prog_name=APP_NAME)
@click.pass_context
def cli(ctx):
    """OhMyManim - AI-powered video generation from topics.
    
    Transform any topic into a professional educational video with
    Manim animations and synced audio narration.
    """
    ctx.ensure_object(dict)


@cli.command()
@click.option("--topic", "-t", required=True, help="Video topic or subject")
@click.option("--duration", "-d", default=60, help="Target duration in seconds")
@click.option("--language", "-l", default="en", type=click.Choice(["en", "ta"]), help="Language code (en, ta)")
@click.option("--provider", "-p", default=None, help="LLM provider (openai, anthropic, ollama)")
@click.option("--auto-approve", "-a", is_flag=True, help="Skip approval checkpoints")
@click.option("--watch", "-w", is_flag=True, help="Watch job progress")
@click.option("--server", "-s", default=None, help="Server URL (default: OHMYMANIM_SERVER_URL or localhost:8000)")
@click.pass_context
def create(ctx, topic: str, duration: int, language: str, provider: str, auto_approve: bool, watch: bool, server: str):
    """Create a new video from a topic.
    
    Example:
        ohmymanim create "Photosynthesis" --duration 120 --language en
    """
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_success, print_info, print_job_detail

    server_url = server or "http://localhost:8000"

    console.print(f"[bold cyan]{APP_NAME} v{VERSION}[/bold cyan]")

    with APIClient(server_url) as client:
        try:
            # Create job
            console.print(f"Topic: {topic}")
            console.print(f"Duration: {duration}s")
            console.print(f"Language: {language}")
            if provider:
                console.print(f"Provider: {provider}")
            console.print()

            result = client.create_job(
                topic=topic,
                duration=duration,
                language=language,
                provider=provider,
                auto_approve=auto_approve,
            )

            job_id = result["job_id"]
            console.print(f"[green]✓ Job created: {job_id}[/green]")

            if watch:
                watch_job(client, job_id)
            else:
                console.print(f"[dim]Use 'ohmymanim status {job_id}' to check progress[/dim]")

        except Exception as e:
            console.print(f"[red]✗ Failed to create job: {e}[/red]")
            sys.exit(1)


def watch_job(client: "APIClient", job_id: str) -> None:
    """Watch job until completion."""
    import time

    console.print(f"[cyan]Watching job {job_id}...[/cyan]")

    while True:
        try:
            job = client.get_job(job_id)
            status = job.get("status")
            progress = job.get("progress", 0)
            step = job.get("current_step", "")

            console.print(f"\r  {status:20} | {progress:3d}% | {step:40}", end="")

            if status in ("completed", "failed", "cancelled"):
                console.print()
                print_job_detail(job)
                break

            time.sleep(2)

        except KeyboardInterrupt:
            console.print("\nStopped watching")
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            break


@cli.command()
@click.argument("job_id")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def status(ctx, job_id: str, server: str):
    """Get job status."""
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_job_detail

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        try:
            job = client.get_job(job_id)
            print_job_detail(job)
        except Exception as e:
            console.print(f"[red]✗ Failed to get job: {e}[/red]")
            sys.exit(1)


@cli.command("list")
@click.option("--limit", "-n", default=20, help="Number of jobs to show")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def list_jobs(ctx, limit: int, server: str):
    """List all jobs."""
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_jobs_table, print_info

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        try:
            result = client.list_jobs(limit=limit)
            jobs = result.get("jobs", [])
            if jobs:
                print_jobs_table(jobs)
            else:
                print_info("No jobs found")
        except Exception as e:
            console.print(f"[red]✗ Failed to list jobs: {e}[/red]")
            sys.exit(1)


@cli.command()
@click.argument("job_id")
@click.option("--reject", "-r", is_flag=True, help="Reject instead of approve")
@click.option("--feedback", "-f", default=None, help="Feedback for rejection")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def approve(ctx, job_id: str, reject: bool, feedback: str, server: str):
    """Approve or reject a job checkpoint."""
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_success

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        try:
            result = client.approve_job(
                job_id=job_id,
                approved=not reject,
                feedback=feedback,
            )
            console.print(f"[green]✓ {result['message']}[/green]")
        except Exception as e:
            console.print(f"[red]✗ Failed to approve job: {e}[/red]")
            sys.exit(1)


@cli.command()
@click.argument("job_id")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def cancel(ctx, job_id: str, server: str):
    """Cancel a running job."""
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_success

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        try:
            client.cancel_job(job_id)
            console.print(f"[green]✓ Job {job_id} cancelled[/green]")
        except Exception as e:
            console.print(f"[red]✗ Failed to cancel job: {e}[/red]")
            sys.exit(1)


@cli.command()
@click.argument("job_id")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def delete(ctx, job_id: str, server: str):
    """Delete a job."""
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_success

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        try:
            client.delete_job(job_id)
            console.print(f"[green]✓ Job {job_id} deleted[/green]")
        except Exception as e:
            console.print(f"[red]✗ Failed to delete job: {e}[/red]")
            sys.exit(1)


@cli.command()
@click.argument("job_id")
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def download(ctx, job_id: str, output: str, server: str):
    """Download completed video."""
    from ohmymanim.cli.client import APIClient
    from ohmymanim.cli.ui import print_error, print_success, print_status

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        try:
            video_info = client.get_video(job_id)

            if output is None:
                output = f"{video_info['topic'][:30]}_{job_id}.mp4"

            print_status(f"Downloading to {output}...")
            client.download_video(job_id, output)
            console.print(f"[green]✓ Video downloaded: {output}[/green]")

        except Exception as e:
            console.print(f"[red]✗ Failed to download video: {e}[/red]")
            sys.exit(1)


@cli.command()
@click.argument("job_id")
@click.option("--server", "-s", default=None, help="Server URL")
@click.pass_context
def watch(ctx, job_id: str, server: str):
    """Watch job progress."""
    from ohmymanim.cli.client import APIClient

    server_url = server or "http://localhost:8000"

    with APIClient(server_url) as client:
        watch_job(client, job_id)


@cli.command()
def providers():
    """List available LLM providers and their status."""
    console.print(f"[bold cyan]{APP_NAME} - LLM Providers[/bold cyan]\n")
    
    availability = list_available_providers()
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Provider")
    table.add_column("Status")
    table.add_column("Default Model")
    
    provider_info = {
        "openai": ("OpenAI GPT", "gpt-4o"),
        "anthropic": ("Anthropic Claude", "claude-3-5-sonnet"),
        "ollama": ("Ollama (local)", "llama3.1"),
    }
    
    for provider, (name, model) in provider_info.items():
        status = "✓ Available" if availability.get(provider) else "✗ Not configured"
        status_color = "green" if availability.get(provider) else "red"
        table.add_row(
            f"{provider} ({name})",
            f"[{status_color}]{status}[/{status_color}]",
            model
        )
    
    console.print(table)
    console.print()


@cli.command()
def config():
    """Show current configuration."""
    cfg = get_config()
    
    console.print(f"[bold cyan]{APP_NAME} Configuration[/bold cyan]\n")
    
    # LLM config
    console.print("[bold]LLM Provider:[/bold]")
    console.print(f"  Provider: {cfg.llm.provider}")
    console.print(f"  Model: {cfg.llm.model or 'default'}")
    console.print()
    
    # TTS config
    console.print("[bold]TTS:[/bold]")
    console.print(f"  Provider: {cfg.tts.provider}")
    console.print(f"  Language: {cfg.tts.language}")
    console.print()
    
    # Video config
    console.print("[bold]Video:[/bold]")
    console.print(f"  Duration: {cfg.video.duration_seconds}s")
    console.print(f"  Resolution: {cfg.video.resolution}")
    console.print(f"  Quality: {cfg.video.codec}")
    console.print()
    
    # Output config
    console.print("[bold]Output:[/bold]")
    console.print(f"  Directory: {cfg.output.directory}")


@cli.command()
def info():
    """Show OhMyManim information."""
    console.print(f"[bold cyan]{APP_NAME}[/bold cyan]")
    console.print(f"Version: {VERSION}")
    console.print(f"{DESCRIPTION}")
    console.print()
    console.print("[bold]Available Commands:[/bold]")
    console.print("  create     - Create a new video")
    console.print("  batch      - Process multiple topics in batch")
    console.print("  status     - Get job status")
    console.print("  list       - List all jobs")
    console.print("  approve    - Approve/reject checkpoint")
    console.print("  cancel     - Cancel a job")
    console.print("  delete     - Delete a job")
    console.print("  download   - Download completed video")
    console.print("  watch      - Watch job progress")
    console.print("  providers  - List available LLM providers")
    console.print("  config     - Show current configuration")
    console.print("  info       - Show this information")
    console.print()
    console.print("[bold]Server Commands:[/bold]")
    console.print("  server     - Start the API server")
    console.print()
    console.print("[bold]Documentation:[/bold]")
    console.print("  Run 'ohmymanim create --help' for create options")


@cli.command()
@click.argument("input_file")
@click.option("--concurrent", "-c", default=3, help="Max concurrent jobs")
@click.option("--wait", "-w", is_flag=True, help="Wait for completion")
@click.option("--auto-approve", "-a", is_flag=True, help="Auto-approve all checkpoints")
@click.option("--server", "-s", default=None, help="Server URL")
def batch(input_file: str, concurrent: int, wait: bool, auto_approve: bool, server: str):
    """Process multiple topics from a file (JSON, CSV, or TXT).
    
    INPUT_FILE: Path to file with topics
    - JSON: [{"topic": "...", "duration": 60, "language": "en"}]
    - CSV: topic,duration,language
    - TXT: One topic per line
    """
    from pathlib import Path
    
    server_url = server or "http://localhost:8000"
    
    console.print(f"[bold cyan]{APP_NAME} - Batch Processing[/bold cyan]")
    console.print(f"Input: {input_file}")
    console.print(f"Concurrent: {concurrent}")
    console.print()
    
    if not Path(input_file).exists():
        console.print(f"[red]✗ File not found: {input_file}[/red]")
        sys.exit(1)
    
    try:
        from ohmymanim.batch import BatchProcessor
        import asyncio
        
        with BatchProcessor(server_url=server_url, max_concurrent=concurrent) as bp:
            ext = Path(input_file).suffix.lower()
            
            if ext == ".json":
                jobs = bp.load_topics_json(input_file)
            elif ext == ".csv":
                jobs = bp.load_topics_csv(input_file)
            elif ext == ".txt":
                jobs = bp.load_topics_text(input_file)
            else:
                console.print(f"[red]✗ Unsupported file format: {ext}[/red]")
                sys.exit(1)
            
            console.print(f"Loaded {len(jobs)} topics")
            
            for job in jobs:
                job.auto_approve = auto_approve
            
            async def run_batch():
                result = await bp.submit_batch(jobs)
                bp.print_summary(result)
                
                if wait:
                    console.print("\n[cyan]Waiting for completion...[/cyan]")
                    result = await bp.wait_for_completion(jobs)
                    bp.print_summary(result)
                
                return result
            
            asyncio.run(run_batch())
            
    except ImportError:
        console.print("[red]✗ BatchProcessor not available[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]✗ Batch error: {e}[/red]")
        sys.exit(1)


@click.argument("template_name", required=False)
@cli.command("templates")
def templates(template_name: str):
    """List or show template details.
    
    TEMPLATE_NAME: Optional template to show (educational, news, explainer, marketing)
    """
    from pathlib import Path
    import json
    
    template_dir = Path(__file__).parent.parent / "templates" / "topics"
    
    if not template_dir.exists():
        console.print("[yellow]No templates found[/yellow]")
        return
    
    templates_list = list(template_dir.glob("*.json"))
    
    if not templates_list:
        console.print("[yellow]No templates found[/yellow]")
        return
    
    if template_name:
        template_file = template_dir / f"{template_name}.json"
        if template_file.exists():
            with open(template_file) as f:
                data = json.load(f)
            console.print(f"[bold cyan]{data['name']}[/bold cyan]")
            console.print(f"  Description: {data['description']}")
            console.print(f"  Visual Style: {data['format']['visual_style']}")
            console.print(f"  Narration: {data['format']['narration_style']}")
            console.print("\n[bold]Structure:[/bold]")
            for section in data['format']['structure']:
                console.print(f"  - {section['section']}: {section['duration']}s - {section['description']}")
        else:
            console.print(f"[red]Template not found: {template_name}[/red]")
    else:
        console.print(f"[bold cyan]{APP_NAME} - Topic Templates[/bold cyan]\n")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Template")
        table.add_column("Description")
        
        for t in templates_list:
            with open(t) as f:
                data = json.load(f)
            table.add_row(data['name'], data['description'])
        
        console.print(table)
        console.print("\n[dim]Use 'ohmymanim templates <name>' for details[/dim]")


@cli.command()
@click.option("--host", "-h", default="0.0.0.0", help="Host to bind to")
@click.option("--port", "-p", default=8000, help="Port to bind to")
@click.option("--reload", "-r", is_flag=True, help="Enable auto-reload")
def server(host: str, port: int, reload: bool):
    """Start the OhMyManim API server."""
    import uvicorn

    console.print(f"[bold cyan]{APP_NAME} v{VERSION}[/bold cyan]")
    console.print(f"Starting server at http://{host}:{port}")
    console.print()

    uvicorn.run(
        "ohmymanim.server.app:app",
        host=host,
        port=port,
        reload=reload,
    )


def main():
    """Main entry point."""
    cli(obj={})


if __name__ == "__main__":
    main()
