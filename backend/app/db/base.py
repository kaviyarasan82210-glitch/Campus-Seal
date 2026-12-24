"""SQLAlchemy declarative base model for all database tables."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class inherited by every SQLAlchemy ORM model in CampusSeal."""
