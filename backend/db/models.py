"""
TimeTravel.db — Database Models

SQLAlchemy ORM model for the event_log table.

We only need an ORM model for event_log because the tracked tables
(users, orders) are managed directly via SQL. The application code
never writes to tracked tables — it only reads from event_log to
reconstruct past states.

Design decision: We use the ORM for event_log (not raw SQL) because:
  1. Type safety when reading JSONB columns
  2. Query builder is cleaner than string concatenation
  3. Easy to add computed properties later (e.g., event.summary)
"""

from sqlalchemy import Column, BigInteger, Text, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base

# Base class for all ORM models
Base = declarative_base()


class EventLog(Base):
    """
    Maps to the event_log table.
    
    Each row represents a single change (INSERT/UPDATE/DELETE) to a
    tracked table. The old_data and new_data columns store the full
    row content as JSONB.
    
    Attributes:
        id          - Auto-incrementing primary key
        table_name  - Name of the tracked table ('users', 'orders', etc.)
        operation   - Type of change: 'INSERT', 'UPDATE', or 'DELETE'
        old_data    - Full row data BEFORE the change (NULL for INSERT)
        new_data    - Full row data AFTER the change (NULL for DELETE)
        changed_at  - When the change occurred (timezone-aware)
        changed_by  - Database user who made the change
    """
    __tablename__ = "event_log"

    id          = Column(BigInteger, primary_key=True, autoincrement=True)
    table_name  = Column(Text, nullable=False, index=True)
    operation   = Column(Text, nullable=False)
    old_data    = Column(JSONB, nullable=True)
    new_data    = Column(JSONB, nullable=True)
    changed_at  = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    changed_by  = Column(Text, default="system")

    def __repr__(self):
        return (
            f"<EventLog(id={self.id}, table={self.table_name}, "
            f"op={self.operation}, at={self.changed_at})>"
        )

    def to_dict(self) -> dict:
        """Convert to a plain dictionary for API responses."""
        return {
            "id": self.id,
            "table_name": self.table_name,
            "operation": self.operation,
            "old_data": self.old_data,
            "new_data": self.new_data,
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
            "changed_by": self.changed_by,
        }
