"""
TimeTravel.db — FastAPI Application Entry Point

Sets up the FastAPI app with:
  • CORS middleware (allowing frontend dev server)
  • Router registration
  • Startup logging
  • Root endpoint with project info
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.db.connection import check_db_connection

# ────────────────────────────────────────────────────────────
# LOGGING CONFIGURATION
# ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-30s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("timetraveldb")


# ────────────────────────────────────────────────────────────
# LIFESPAN — runs on startup and shutdown
# ────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("=" * 60)
    logger.info("  TimeTravel.db — Starting up")
    logger.info("=" * 60)

    db_ok = check_db_connection()
    if db_ok:
        logger.info("✅ Database connection: OK")
    else:
        logger.warning("⚠️  Database connection: FAILED — check DATABASE_URL")

    logger.info("🚀 Server ready at http://localhost:8000")
    logger.info("📖 API docs at http://localhost:8000/docs")

    yield  # App is running

    # Shutdown
    logger.info("TimeTravel.db — Shutting down")


# ────────────────────────────────────────────────────────────
# APP INITIALIZATION
# ────────────────────────────────────────────────────────────
app = FastAPI(
    title="TimeTravel.db",
    description=(
        "A temporal database query engine that records every change to "
        "PostgreSQL as an immutable event log, and lets you query the "
        "database as it was at any point in the past."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ────────────────────────────────────────────────────────────
# CORS MIDDLEWARE
# Allows the React frontend (Vite dev server on port 5173)
# to make API requests to this backend.
# ────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",     # Vite dev server
        "http://localhost:3000",     # Alternative dev port
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ────────────────────────────────────────────────────────────
# REGISTER ROUTES
# ────────────────────────────────────────────────────────────
app.include_router(router)


# ────────────────────────────────────────────────────────────
# ROOT ENDPOINT
# ────────────────────────────────────────────────────────────
@app.get("/")
def root():
    """Root endpoint — project info and links."""
    return {
        "project": "TimeTravel.db",
        "version": "1.0.0",
        "description": "Temporal database query engine with event sourcing",
        "docs": "/docs",
        "health": "/health",
        "endpoints": [
            "GET  /tables",
            "POST /parse-time",
            "POST /query-past",
            "POST /diff",
            "GET  /history/{table}/{row_id}",
            "GET  /health",
        ],
    }
