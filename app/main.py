"""
Travel Policy Assistant - FastAPI application entry point.

Configures the FastAPI application with CORS, lifespan events for database
connections, and registers all API routers.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langfuse import Langfuse

from app.api.airport_routes import router as airport_router
from app.api.routes import router
from app.auth.routes import router as auth_router
from app.config import Config
from app.db.mongodb import close_db, connect_db
from app.db.seed import seed_database

logging.basicConfig(level=Config.LOG_LEVEL)
logger = logging.getLogger(__name__)

_langfuse: Langfuse | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    global _langfuse

    # Startup
    logger.info("Connecting to MongoDB...")
    await connect_db()
    logger.info("Seeding database...")
    await seed_database()

    # Initialise Langfuse (if keys are configured)
    if Config.LANGFUSE_SECRET_KEY:
        _langfuse = Langfuse(
            public_key=Config.LANGFUSE_PUBLIC_KEY,
            secret_key=Config.LANGFUSE_SECRET_KEY,
            host=Config.LANGFUSE_HOST,
        )
        logger.info("Langfuse initialised (%s)", Config.LANGFUSE_HOST)
    else:
        logger.info("Langfuse keys not set — tracing disabled")

    logger.info("Application startup complete.")
    yield

    # Shutdown
    if _langfuse:
        _langfuse.flush()
        logger.info("Langfuse flushed and shut down.")
    logger.info("Closing MongoDB connection...")
    await close_db()


app = FastAPI(
    title="AI Travel Policy Assistant",
    description="AI-powered travel compliance engine using LangGraph + Ollama",
    version=Config.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(router, prefix="/api")
app.include_router(airport_router, prefix="/api")
