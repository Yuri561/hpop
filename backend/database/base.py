from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from config.config import settings

# Consistent constraint naming prevents drift and makes Alembic downgrades reliable.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(
    schema=settings.database_schema,
    naming_convention=NAMING_CONVENTION,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models in the hpop schema."""

    metadata = metadata
