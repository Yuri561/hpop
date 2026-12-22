from collections.abc import Generator
import importlib.util

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from config.config import settings

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL connection URLs for SQLAlchemy 2.0.

    - Converts legacy ``postgres://`` prefix to ``postgresql://``.
    - If no explicit driver is set, prefers ``psycopg`` (v3) when installed,
      otherwise leaves ``postgresql://`` (which defaults to ``psycopg2``).
    """
    normalized = url.strip()
    if normalized.startswith("postgres://"):
        normalized = "postgresql://" + normalized[len("postgres://"):]

    if normalized.startswith("postgresql://"):
        has_psycopg3 = importlib.util.find_spec("psycopg") is not None
        if has_psycopg3:
            normalized = "postgresql+psycopg://" + normalized[len("postgresql://"):]

    return normalized


def get_database_url() -> str:
    """Return the normalized DATABASE_URL or raise a clear configuration error."""
    if not settings.database_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set it in backend/.env to use SQLAlchemy or Alembic."
        )
    return normalize_database_url(settings.database_url)


def get_engine() -> Engine:
    """Lazily create and cache the SQLAlchemy Engine."""
    global _engine
    if _engine is None:
        db_url = get_database_url()
        connect_args: dict[str, object] = {}
        if db_url.startswith("postgresql"):
            # Scope direct SQL sessions to the configured schema (e.g. hpop).
            connect_args["options"] = f"-csearch_path={settings.database_schema}"
            connect_args["connect_timeout"] = 10

        _engine = create_engine(
            db_url,
            pool_pre_ping=True,
            connect_args=connect_args,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Lazily create and cache the SQLAlchemy sessionmaker."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a SQLAlchemy Session per request."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
