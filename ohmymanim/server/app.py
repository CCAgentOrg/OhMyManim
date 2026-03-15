"""FastAPI application with lifespan events."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from ohmymanim.server import __version__


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for startup and shutdown."""
    # Startup
    print(f"Starting OhMyManim Server v{__version__}")
    
    # Create background task to clean up completed jobs periodically
    cleanup_task = asyncio.create_task(_cleanup_loop())
    app.state.cleanup_task = cleanup_task
    
    yield
    
    # Shutdown
    print("Shutting down OhMyManim Server")
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass


async def _cleanup_loop() -> None:
    """Periodic cleanup of old jobs."""
    while True:
        await asyncio.sleep(3600)  # Run every hour
        # Could add cleanup logic here


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="OhMyManim API",
        description="AI-powered video generation from topics using Manim",
        version=__version__,
        lifespan=lifespan,
    )

    # Import and include API routes
    from ohmymanim.server.api.v1 import router as v1_router
    
    app.include_router(v1_router, prefix="/api/v1")

    return app


# Create app instance
app = create_app()
