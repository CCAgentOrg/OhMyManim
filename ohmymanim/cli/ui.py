"""Rich console helpers for CLI."""

from typing import Any, Dict, Optional

try:
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


console = Console()


def print_status(message: str, style: str = "") -> None:
    """Print a status message."""
    if RICH_AVAILABLE:
        console.print(message, style=style)
    else:
        print(message)


def print_error(message: str) -> None:
    """Print an error message."""
    if RICH_AVAILABLE:
        console.print(f"[bold red]Error:[/bold red] {message}")
    else:
        print(f"Error: {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    if RICH_AVAILABLE:
        console.print(f"[bold green]Success:[/bold green] {message}")
    else:
        print(f"Success: {message}")


def print_info(message: str) -> None:
    """Print an info message."""
    if RICH_AVAILABLE:
        console.print(f"[bold blue]Info:[/bold blue] {message}")
    else:
        print(f"Info: {message}")


def print_job_detail(job: Dict[str, Any]) -> None:
    """Print job details."""
    if not RICH_AVAILABLE:
        _print_job_plain(job)
        return

    status_colors = {
        "pending": "yellow",
        "researching": "cyan",
        "scripting": "cyan",
        "awaiting_approval": "magenta",
        "rendering": "blue",
        "completed": "green",
        "failed": "red",
        "cancelled": "dim",
    }

    status = job.get("status", "unknown")
    color = status_colors.get(status, "white")

    panel = Panel(
        f"[bold]Topic:[/bold] {job.get('topic', 'N/A')}\n"
        f"[bold]Status:[/bold] [{color}]{status}[/{color}]\n"
        f"[bold]Progress:[/bold] {job.get('progress', 0)}%\n"
        f"[bold]Step:[/bold] {job.get('current_step', 'N/A')}\n"
        f"[bold]Duration:[/bold] {job.get('duration', 0)}s\n"
        f"[bold]Language:[/bold] {job.get('language', 'en')}\n"
        f"[bold]Created:[/bold] {job.get('created_at', 'N/A')}",
        title=f"Job {job.get('id', 'N/A')}",
        box=box.ROUNDED,
    )
    console.print(panel)

    if job.get("error"):
        console.print(f"[bold red]Error:[/bold red] {job['error']}")

    if job.get("checkpoint"):
        console.print("\n[bold yellow]Pending Checkpoint:[/bold yellow]")
        checkpoint = job["checkpoint"]
        cp_type = checkpoint.get("type", "unknown")
        console.print(f"  Type: {cp_type}")


def _print_job_plain(job: Dict[str, Any]) -> None:
    """Print job details without Rich."""
    print(f"\nJob: {job.get('id')}")
    print(f"  Topic: {job.get('topic')}")
    print(f"  Status: {job.get('status')}")
    print(f"  Progress: {job.get('progress')}%")
    print(f"  Step: {job.get('current_step')}")
    print(f"  Duration: {job.get('duration')}s")
    print(f"  Language: {job.get('language')}")
    print(f"  Created: {job.get('created_at')}")
    if job.get("error"):
        print(f"  Error: {job['error']}")


def print_jobs_table(jobs: list[Dict[str, Any]]) -> None:
    """Print jobs as a table."""
    if not RICH_AVAILABLE:
        _print_jobs_plain(jobs)
        return

    table = Table(title="Jobs", box=box.ROUNDED)
    table.add_column("ID", style="cyan")
    table.add_column("Topic", style="white")
    table.add_column("Status", style="yellow")
    table.add_column("Progress", justify="right")
    table.add_column("Duration", justify="right")

    for job in jobs:
        status = job.get("status", "unknown")
        table.add_row(
            job.get("id", ""),
            job.get("topic", "")[:40],
            status,
            f"{job.get('progress', 0)}%",
            f"{job.get('duration', 0)}s",
        )

    console.print(table)


def _print_jobs_plain(jobs: list[Dict[str, Any]]) -> None:
    """Print jobs without Rich."""
    print(f"\nTotal Jobs: {len(jobs)}")
    print("-" * 80)
    for job in jobs:
        print(f"{job.get('id')} | {job.get('topic')[:40]:40} | {job.get('status'):20} | {job.get('progress')}%")


def print_checkpoint_prompt(job: Dict[str, Any]) -> None:
    """Print checkpoint approval prompt."""
    if not RICH_AVAILABLE:
        _print_checkpoint_plain(job)
        return

    checkpoint = job.get("checkpoint", {})
    cp_type = checkpoint.get("type", "unknown")

    console.print(f"\n[bold yellow]⚠️  Checkpoint Required[/bold yellow]")
    console.print(f"Job: {job.get('id')}")
    console.print(f"Type: {cp_type}")
    console.print("\n[bold]Data:[/bold]")
    console.print(checkpoint.get("data", {}))
    console.print("\n[bold green]Approve?[/bold green] (y/n): ", end="")


def _print_checkpoint_plain(job: Dict[str, Any]) -> None:
    """Print checkpoint without Rich."""
    checkpoint = job.get("checkpoint", {})
    print(f"\nCheckpoint Required for Job {job.get('id')}")
    print(f"Type: {checkpoint.get('type')}")
    print(f"Data: {checkpoint.get('data')}")
    print("\nApprove? (y/n): ", end="")


class ProgressTracker:
    """Progress tracker with optional Rich support."""

    def __init__(self, description: str = "Processing"):
        self.description = description
        self.progress = None
        self.task_id = None

    def __enter__(self) -> "ProgressTracker":
        if RICH_AVAILABLE:
            self.progress = Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            )
            self.progress.__enter__()
            self.task_id = self.progress.add_task(self.description, total=100)
        return self

    def __exit__(self, *args: Any) -> None:
        if self.progress:
            self.progress.__exit__(*args)

    def update(self, progress: int, description: Optional[str] = None) -> None:
        """Update progress."""
        if self.progress and self.task_id is not None:
            self.progress.update(self.task_id, completed=progress)
        if description:
            self.description = description
            if self.progress and self.task_id is not None:
                self.progress.update(self.task_id, description=description)


def confirm(message: str = "Continue?") -> bool:
    """Ask for confirmation."""
    if RICH_AVAILABLE:
        return console.input(f"{message} [y/N]: ").lower().startswith("y")
    else:
        return input(f"{message} [y/N]: ").lower().startswith("y")


def prompt(message: str) -> str:
    """Prompt for input."""
    if RICH_AVAILABLE:
        return console.input(f"{message}: ").strip()
    else:
        return input(f"{message}: ").strip()
