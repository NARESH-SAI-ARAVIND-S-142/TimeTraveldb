"""
TimeTravel.db — Database Connection Module

Provides the SQLAlchemy engine, session factory, and a FastAPI dependency
for injecting database sessions into route handlers.

Design decisions:
  • Synchronous SQLAlchemy (not async) because:
    1. Simpler to debug and test
    2. psycopg2 is the most battle-tested PostgreSQL driver
    3. Our queries are fast (< 500ms) so async overhead isn't needed
  • Session factory uses expire_on_commit=False so returned objects
    stay accessible after the session closes (important for Pydantic
    serialization in FastAPI).
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ────────────────────────────────────────────────────────────
# DATABASE URL
# Format: postgresql://user:password@host:port/dbname
# ────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/timetraveldb"
)

# ────────────────────────────────────────────────────────────
# ENGINE
# pool_pre_ping=True: tests connections before using them
#   (prevents "connection closed" errors after idle periods)
# echo=False: set to True for SQL query debugging
# ────────────────────────────────────────────────────────────
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
    pool_size=10,           # max persistent connections
    max_overflow=20,        # extra connections under load
)

# ────────────────────────────────────────────────────────────
# SESSION FACTORY
# autocommit=False: explicit commit required (safer)
# autoflush=False: prevents unexpected SQL during reads
# expire_on_commit=False: objects usable after commit
# ────────────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db():
    """
    FastAPI dependency that provides a database session.
    
    Usage in routes:
        @router.get("/example")
        def example(db: Session = Depends(get_db)):
            ...
    
    The session is automatically closed after the request completes,
    even if an exception occurs (thanks to the finally block).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """
    Test the database connection.
    Returns True if connected, False otherwise.
    Used by the /health endpoint.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
