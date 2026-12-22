from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.application import Application
from models.candidate import Candidate


class ApplicationRepository:
    """SQLAlchemy 2.0 repository for ``hpop.applications`` ownership lookups."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, application_id: UUID) -> Application | None:
        stmt = select(Application).where(Application.id == application_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def is_owned_by(self, application_id: UUID, owner_id: UUID) -> bool:
        stmt = select(Application.id).where(
            Application.id == application_id,
            Application.owner_id == owner_id,
        )
        return self.db.execute(stmt).scalar_one_or_none() is not None

    def get_candidate_age(self, application_id: UUID) -> int | None:
        stmt = (
            select(Candidate.age)
            .join(Application, Application.candidate_id == Candidate.id)
            .where(Application.id == application_id)
        )
        return self.db.execute(stmt).scalar_one_or_none()
