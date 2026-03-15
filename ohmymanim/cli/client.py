"""CLI API client with httpx."""

import os
from typing import Any, Dict, Optional

import httpx

DEFAULT_SERVER_URL = os.environ.get("OHMYMANIM_SERVER_URL", "http://localhost:8000")


class APIClient:
    """HTTP client for OhMyManim API."""

    def __init__(self, server_url: Optional[str] = None):
        self.server_url = server_url or DEFAULT_SERVER_URL
        self.client = httpx.Client(base_url=self.server_url, timeout=30.0)

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    def __enter__(self) -> "APIClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    # Health

    def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        response = self.client.get("/api/v1/health")
        response.raise_for_status()
        return response.json()

    # Jobs

    def create_job(
        self,
        topic: str,
        duration: int = 60,
        language: str = "en",
        provider: Optional[str] = None,
        auto_approve: bool = False,
    ) -> Dict[str, Any]:
        """Create a new video generation job."""
        response = self.client.post(
            "/api/v1/generate",
            json={
                "topic": topic,
                "duration": duration,
                "language": language,
                "provider": provider,
                "auto_approve": auto_approve,
            },
        )
        response.raise_for_status()
        return response.json()

    def get_job(self, job_id: str) -> Dict[str, Any]:
        """Get job details."""
        response = self.client.get(f"/api/v1/jobs/{job_id}")
        response.raise_for_status()
        return response.json()

    def list_jobs(self, limit: int = 50) -> Dict[str, Any]:
        """List all jobs."""
        response = self.client.get("/api/v1/jobs", params={"limit": limit})
        response.raise_for_status()
        return response.json()

    def approve_job(
        self,
        job_id: str,
        approved: bool,
        feedback: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Approve or reject a job checkpoint."""
        response = self.client.post(
            f"/api/v1/jobs/{job_id}/approve",
            json={"approved": approved, "feedback": feedback},
        )
        response.raise_for_status()
        return response.json()

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a job."""
        response = self.client.delete(f"/api/v1/jobs/{job_id}")
        response.raise_for_status()
        return response.json()

    def delete_job(self, job_id: str) -> Dict[str, Any]:
        """Delete a job."""
        response = self.client.delete(f"/api/v1/jobs/{job_id}")
        response.raise_for_status()
        return response.json()

    # Videos

    def get_video(self, job_id: str) -> Dict[str, Any]:
        """Get video information."""
        response = self.client.get(f"/api/v1/videos/{job_id}")
        response.raise_for_status()
        return response.json()

    def download_video(self, job_id: str, output_path: str) -> None:
        """Download video to file."""
        with self.client.stream("GET", f"/api/v1/videos/{job_id}/download") as response:
            response.raise_for_status()
            with open(output_path, "wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)

    # Polling helper

    def wait_for_completion(
        self,
        job_id: str,
        poll_interval: float = 2.0,
        timeout: float = 3600.0,
    ) -> Dict[str, Any]:
        """Poll job status until completion."""
        import time

        start_time = time.time()
        while True:
            job = self.get_job(job_id)
            status = job.get("status")

            if status in ("completed", "failed", "cancelled"):
                return job

            if time.time() - start_time > timeout:
                raise TimeoutError(f"Job {job_id} timed out")

            time.sleep(poll_interval)
