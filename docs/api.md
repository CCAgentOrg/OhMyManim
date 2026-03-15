# OhMyManim API Reference

## REST API Endpoints

The OhMyManim server exposes a REST API for job management.

Base URL: `http://localhost:8000/api/v1`

### Jobs

#### Create Job

```http
POST /jobs
Content-Type: application/json

{
  "topic": "Photosynthesis",
  "duration_seconds": 120,
  "language": "en",
  "template": "explainer",
  "provider": "anthropic",
  "model": "claude-3-sonnet-20240229"
}
```

**Response**:
```json
{
  "job_id": "job_abc123",
  "status": "pending",
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### Get Job Status

```http
GET /jobs/{job_id}
```

**Response**:
```json
{
  "job_id": "job_abc123",
  "status": "running",
  "phase": "manim",
  "progress": {
    "phase": "manim",
    "completed": 2,
    "total": 5
  },
  "artifacts": [
    {"name": "research.md", "url": "/jobs/job_abc123/files/research.md"},
    {"name": "scenes.md", "url": "/jobs/job_abc123/files/scenes.md"}
  ]
}
```

#### List Jobs

```http
GET /jobs?limit=10&offset=0&status=completed
```

**Response**:
```json
{
  "jobs": [
    {"job_id": "job_abc123", "status": "completed", "topic": "Photosynthesis"},
    {"job_id": "job_def456", "status": "running", "topic": "Blockchain"}
  ],
  "total": 2
}
```

#### Download Artifact

```http
GET /jobs/{job_id}/files/{filename}
```

**Response**: File download

#### Cancel Job

```http
DELETE /jobs/{job_id}
```

**Response**:
```json
{
  "job_id": "job_abc123",
  "status": "cancelled"
}
```

### Checkpoints

When a checkpoint is reached, the job pauses and waits for approval.

#### Get Pending Checkpoints

```http
GET /jobs/{job_id}/checkpoints
```

**Response**:
```json
{
  "checkpoints": [
    {
      "id": "chk_001",
      "phase": "script",
      "status": "pending_approval",
      "data": {
        "scenes_count": 4,
        "preview": "Scene breakdown..."
      }
    }
  ]
}
```

#### Approve Checkpoint

```http
POST /jobs/{job_id}/checkpoints/{checkpoint_id}/approve
```

#### Reject/Revise Checkpoint

```http
POST /jobs/{job_id}/checkpoints/{checkpoint_id}/revise
Content-Type: application/json

{
  "feedback": "Make scenes shorter, 3 minutes is too long"
}
```

### Templates

#### List Templates

```http
GET /templates
```

**Response**:
```json
{
  "templates": [
    {"id": "educational", "name": "Educational Explainer"},
    {"id": "news", "name": "News Brief"},
    {"id": "marketing", "name": "Marketing Promo"},
    {"id": "deep_dive", "name": "Deep Dive Analysis"}
  ]
}
```

#### Get Template

```http
GET /templates/{template_id}
```

## Python SDK

### Initialize Client

```python
from ohmymanim.cli.client import APIClient

client = APIClient(base_url="http://localhost:8000")
```

### Create Job

```python
result = client.create_job(
    topic="Photosynthesis",
    duration_seconds=120,
    language="en",
    provider="anthropic"
)

job_id = result["job_id"]
print(f"Job created: {job_id}")
```

### Monitor Job

```python
import asyncio

async def watch_job(client, job_id):
    while True:
        status = client.get_job_status(job_id)
        print(f"Phase: {status['phase']}, Progress: {status['progress']}")
        
        if status["status"] in ["completed", "failed", "cancelled"]:
            break
        
        await asyncio.sleep(5)

asyncio.run(watch_job(client, job_id))
```

### Download Results

```python
client.download_artifacts(
    job_id=job_id,
    output_dir="./my-video/"
)
```

### Batch Jobs

```python
jobs = [
    {"topic": "Quantum Computing", "duration_seconds": 120},
    {"topic": "Blockchain", "duration_seconds": 90},
    {"topic": "AI Ethics", "duration_seconds": 180}
]

results = client.create_batch(jobs)
```

## WebSocket API (Real-time Updates)

Connect to WebSocket for real-time progress updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/jobs/job_abc123');

ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  console.log(`Phase: ${update.phase}, Progress: ${update.progress}%`);
};
```

## Error Codes

| Code | Description |
|------|-------------|
| `INVALID_TOPIC` | Topic is empty or too long |
| `INVALID_DURATION` | Duration must be 30-600 seconds |
| `UNSUPPORTED_LANGUAGE` | Language code not supported |
| `PROVIDER_ERROR` | LLM provider error |
| `MANIM_ERROR` | Manim compilation failed |
| `TIMEOUT` | Job exceeded maximum runtime |
| `CANCELLED` | Job was cancelled by user |

## Rate Limits

- **Create Job**: 10 requests/minute
- **Get Status**: 100 requests/minute
- **Download**: 20 requests/minute

## Authentication

Server mode supports bearer token authentication:

```http
GET /jobs
Authorization: Bearer your-token-here
```

Set token via environment variable:
```bash
export OHMYMANIM_API_TOKEN=your-secret-token
```
