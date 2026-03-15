#!/usr/bin/env python3
"""
OhMyManim Python SDK Example

This example shows how to use OhMyManim programmatically
via the Python SDK instead of the CLI.
"""

import asyncio
from ohmymanim.cli.client import APIClient


async def create_single_video():
    """Create a single video using the SDK."""
    
    # Initialize client
    client = APIClient(base_url="http://localhost:8000")
    
    # Create job
    print("Creating job...")
    result = client.create_job(
        topic="What is Blockchain Technology?",
        duration_seconds=120,
        language="en",
        provider="anthropic",
        model="claude-3-sonnet-20240229",
        template="explainer"
    )
    
    job_id = result["job_id"]
    print(f"Job created: {job_id}")
    
    # Monitor progress
    print("\nMonitoring progress...")
    while True:
        status = client.get_job_status(job_id)
        phase = status.get("phase", "unknown")
        progress = status.get("progress", {})
        
        print(f"  Phase: {phase}, Status: {status['status']}")
        
        if status["status"] == "completed":
            print("\n✓ Job completed!")
            break
        elif status["status"] == "failed":
            print(f"\n✗ Job failed: {status.get('error', 'Unknown error')}")
            break
        
        await asyncio.sleep(5)
    
    # Download results
    print("\nDownloading artifacts...")
    client.download_artifacts(
        job_id=job_id,
        output_dir=f"./output/{job_id}/"
    )
    print(f"Artifacts saved to ./output/{job_id}/")


async def create_batch_videos():
    """Create multiple videos in batch."""
    
    client = APIClient(base_url="http://localhost:8000")
    
    topics = [
        {"topic": "Introduction to Python", "duration_seconds": 90},
        {"topic": "Machine Learning Basics", "duration_seconds": 120},
        {"topic": "Data Structures Explained", "duration_seconds": 150},
    ]
    
    print(f"Creating {len(topics)} videos...")
    results = client.create_batch(topics)
    
    for result in results:
        print(f"  Job {result['job_id']}: {result['status']}")
    
    # Monitor all jobs
    job_ids = [r["job_id"] for r in results]
    print("\nMonitoring all jobs...")
    
    while job_ids:
        for job_id in job_ids[:]:
            status = client.get_job_status(job_id)
            if status["status"] in ["completed", "failed"]:
                print(f"  {job_id}: {status['status']}")
                job_ids.remove(job_id)
        
        if job_ids:
            await asyncio.sleep(5)
    
    print("\nAll jobs finished!")


def list_jobs_example():
    """List recent jobs."""
    
    client = APIClient(base_url="http://localhost:8000")
    
    # List all jobs
    jobs = client.list_jobs(limit=10)
    
    print("Recent jobs:")
    for job in jobs["jobs"]:
        print(f"  {job['job_id']}: {job['topic']} ({job['status']})")


def cancel_job_example():
    """Cancel a running job."""
    
    client = APIClient(base_url="http://localhost:8000")
    
    # Get running jobs
    jobs = client.list_jobs(status="running")
    
    if not jobs["jobs"]:
        print("No running jobs to cancel")
        return
    
    # Cancel the first running job
    job_id = jobs["jobs"][0]["job_id"]
    print(f"Cancelling job {job_id}...")
    
    result = client.cancel_job(job_id)
    print(f"Status: {result['status']}")


if __name__ == "__main__":
    # Run examples
    print("=" * 50)
    print("OhMyManim Python SDK Examples")
    print("=" * 50)
    
    # Uncomment the example you want to run:
    
    # asyncio.run(create_single_video())
    # asyncio.run(create_batch_videos())
    # list_jobs_example()
    # cancel_job_example()
    
    print("\nEdit this file and uncomment the example you want to run.")
