
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime
)

from database import Base


# Existing user table
class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(String, nullable=False)


# New table for imported repositories
class Project(Base):

    __tablename__ = "projects"

    id = Column(String(36), primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    name = Column(String(255), nullable=False)

    source_type = Column(String(20), nullable=False)

    source_url = Column(String(500), nullable=True)

    local_path = Column(String(1000), nullable=False)

    status = Column(String(30), default="extracted")

    total_files = Column(Integer, default=0)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
