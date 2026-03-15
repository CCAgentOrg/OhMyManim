"""Batch processing for OhMyManim video generation."""

import asyncio
import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class BatchJob:
    """A single job in a batch."""
    topic: str
    duration: int = 60
    language: str = "en"
    provider: Optional[str] = None
    auto_approve: bool = False
    job_id: Optional[str] = None
    status: str = "pending"
    error: Optional[str] = None


@dataclass
class BatchResult:
    """Result of batch processing."""
    total: int
    succeeded: int = 0
    failed: int = 0
    pending: int = 0
    jobs: List[BatchJob] = field(default_factory=list)


class BatchProcessor:
    """Process multiple video generation jobs in batch.
    
    Supports:
    - Loading topics from JSON/CSV
    - Parallel job submission with rate limiting
    - Progress tracking and status reporting
    """
    
    def __init__(
        self,
        server_url: str = "http://localhost:8000",
        max_concurrent: int = 3,
        rate_limit: float = 1.0
    ):
        """Initialize batch processor.
        
        Args:
            server_url: API server URL
            max_concurrent: Maximum concurrent jobs
            rate_limit: Seconds between job submissions
        """
        self.server_url = server_url
        self.max_concurrent = max_concurrent
        self.rate_limit = rate_limit
        import cli.client as cli_client
        self.client = cli_client.APIClient(server_url)
        self._results: Dict[str, BatchJob] = {}
    
    def load_topics_json(self, path: str) -> List[BatchJob]:
        """Load topics from JSON file.
        
        Args:
            path: Path to JSON file
            
        Returns:
            List of BatchJob
        """
        with open(path, 'r') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            topics = data
        elif isinstance(data, dict) and "topics" in data:
            topics = data["topics"]
        else:
            topics = [data]
        
        jobs = []
        for item in topics:
            job = BatchJob(
                topic=item.get("topic", item.get("title", "")),
                duration=item.get("duration", 60),
                language=item.get("language", "en"),
                provider=item.get("provider"),
                auto_approve=item.get("auto_approve", False)
            )
            jobs.append(job)
        
        return jobs
    
    def load_topics_csv(self, path: str) -> List[BatchJob]:
        """Load topics from CSV file.
        
        Args:
            path: Path to CSV file
            
        Returns:
            List of BatchJob
        """
        jobs = []
        with open(path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                job = BatchJob(
                    topic=row.get("topic", row.get("title", "")),
                    duration=int(row.get("duration", 60)),
                    language=row.get("language", "en"),
                    provider=row.get("provider") or None,
                    auto_approve=row.get("auto_approve", "false").lower() == "true"
                )
                jobs.append(job)
        
        return jobs
    
    def load_topics_text(self, path: str) -> List[BatchJob]:
        """Load topics from plain text file (one per line).
        
        Args:
            path: Path to text file
            
        Returns:
            List of BatchJob
        """
        jobs = []
        with open(path, 'r') as f:
            for line in f:
                topic = line.strip()
                if topic and not topic.startswith("#"):
                    jobs.append(BatchJob(topic=topic))
        return jobs
    
    async def submit_batch(
        self,
        jobs: List[BatchJob],
        progress_callback: Optional[callable] = None
    ) -> BatchResult:
        """Submit all jobs to the server.
        
        Args:
            jobs: List of jobs to submit
            progress_callback: Optional callback for progress
            
        Returns:
            BatchResult
        """
        result = BatchResult(total=len(jobs), jobs=jobs)
        
        semaphore = asyncio.Semaphore(self.max_concurrent)
        
        async def submit_with_limit(job: BatchJob, index: int):
            async with semaphore:
                try:
                    response = self.client.create_job(
                        topic=job.topic,
                        duration=job.duration,
                        language=job.language,
                        provider=job.provider,
                        auto_approve=job.auto_approve
                    )
                    job.job_id = response.get("job_id")
                    job.status = "submitted"
                    self._results[job.topic] = job
                    
                    if progress_callback:
                        progress_callback(index + 1, len(jobs), job.topic)
                    
                    await asyncio.sleep(self.rate_limit)
                    
                except Exception as e:
                    job.status = "failed"
                    job.error = str(e)
                    self._results[job.topic] = job
        
        tasks = [
            submit_with_limit(job, i) 
            for i, job in enumerate(jobs)
        ]
        
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count results
        result.succeeded = sum(1 for j in jobs if j.status == "submitted")
        result.failed = sum(1 for j in jobs if j.status == "failed")
        result.pending = sum(1 for j in jobs if j.status == "pending")
        
        return result
    
    async def wait_for_completion(
        self,
        jobs: List[BatchJob],
        poll_interval: float = 5.0,
        progress_callback: Optional[callable] = None
    ) -> BatchResult:
        """Wait for all jobs to complete.
        
        Args:
            jobs: List of jobs to wait for
            poll_interval: Seconds between status checks
            progress_callback: Optional callback for progress
            
        Returns:
            BatchResult
        """
        result = BatchResult(total=len(jobs), jobs=jobs)
        
        while True:
            completed = 0
            for job in jobs:
                if job.job_id and job.status == "submitted":
                    try:
                        status = self.client.get_job(job.job_id)
                        job.status = status.get("status", "unknown")
                        
                        if job.status in ("completed", "failed", "cancelled"):
                            completed += 1
                            if job.status == "failed":
                                job.error = status.get("error")
                    except Exception:
                        pass
                elif job.status in ("completed", "failed", "cancelled"):
                    completed += 1
            
            if progress_callback:
                progress_callback(completed, len(jobs))
            
            if completed == len(jobs):
                break
            
            await asyncio.sleep(poll_interval)
        
        result.succeeded = sum(1 for j in jobs if j.status == "completed")
        result.failed = sum(1 for j in jobs if j.status == "failed")
        result.pending = sum(1 for j in jobs if j.status == "pending")
        
        return result
    
    def get_status(self, topic: str) -> Optional[BatchJob]:
        """Get status of a job by topic.
        
        Args:
            topic: Job topic
            
        Returns:
            BatchJob or None
        """
        return self._results.get(topic)
    
    def print_summary(self, result: BatchResult) -> None:
        """Print batch processing summary.
        
        Args:
            result: Batch result
        """
        print(f"\n{'='*50}")
        print(f"Batch Processing Summary")
        print(f"{'='*50}")
        print(f"Total Jobs:     {result.total}")
        print(f"Succeeded:      {result.succeeded}")
        print(f"Failed:         {result.failed}")
        print(f"Pending:        {result.pending}")
        print(f"{'='*50}")
        
        if result.failed > 0:
            print("\nFailed Jobs:")
            for job in result.jobs:
                if job.status == "failed":
                    print(f"  - {job.topic}: {job.error}")
    
    def close(self) -> None:
        """Close the client."""
        self.client.close()
    
    def __enter__(self) -> "BatchProcessor":
        return self
    
    def __exit__(self, *args) -> None:
        self.close()
