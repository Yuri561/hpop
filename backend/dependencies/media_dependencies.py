from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from supabase import Client

from config.config import settings
from database.database import get_supabase
from database.session import get_db
from repositories.application_repository import ApplicationRepository
from repositories.job_repository import BackgroundJobRepository
from repositories.media_repository import MediaRepository
from services.media_service import MediaService
from services.media_storage import MediaStorageProtocol, SupabaseMediaStorage

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthPrincipal:
    """Authenticated caller identity resolved from a verified JWT."""

    user_id: UUID
    role: str
    application_ids: frozenset[UUID] = frozenset()

    @property
    def is_staff(self) -> bool:
        return self.role in {"staff", "admin", "reviewer"}


def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    supabase: Client = Depends(get_supabase),
) -> AuthPrincipal:
    """Verify the Bearer JWT via Supabase Auth and return the caller principal.

    Fails closed (401) if the token is missing or invalid.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_response = supabase.auth.get_user(credentials.credentials)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = getattr(user_response, "user", None)
    if user is None or not getattr(user, "id", None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    app_metadata = getattr(user, "app_metadata", None) or {}
    role = str(app_metadata.get("role", "candidate"))
    raw_app_ids = app_metadata.get("application_ids") or []
    application_ids: set[UUID] = set()
    for raw_id in raw_app_ids:
        try:
            application_ids.add(UUID(str(raw_id)))
        except ValueError:
            continue

    return AuthPrincipal(
        user_id=UUID(str(user.id)),
        role=role,
        application_ids=frozenset(application_ids),
    )


def get_application_repository(db: Session = Depends(get_db)) -> ApplicationRepository:
    return ApplicationRepository(db)


def require_application_access(
    application_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    application_repository: ApplicationRepository = Depends(get_application_repository),
) -> AuthPrincipal:
    """Enforce ownership or staff role on application-scoped media routes.

    Checks staff role first; otherwise verifies ownership in ``hpop.applications``
    so callers cannot bypass authorization even when the backend uses a privileged
    Supabase key.
    """
    if principal.is_staff:
        return principal
    if application_repository.is_owned_by(application_id, principal.user_id):
        return principal
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have access to this application's media.",
    )


def get_media_repository(db: Session = Depends(get_db)) -> MediaRepository:
    return MediaRepository(db)


def get_media_storage(
    supabase: Client = Depends(get_supabase),
) -> MediaStorageProtocol:
    return SupabaseMediaStorage(
        client=supabase,
        bucket_name=settings.media_bucket_name,
    )


def get_media_job_repository(db: Session = Depends(get_db)) -> BackgroundJobRepository:
    return BackgroundJobRepository(db)


def get_media_service(
    repository: MediaRepository = Depends(get_media_repository),
    storage: MediaStorageProtocol = Depends(get_media_storage),
    job_repository: BackgroundJobRepository = Depends(get_media_job_repository),
) -> MediaService:
    return MediaService(
        repository=repository,
        storage=storage,
        max_photo_bytes=settings.media_max_photo_bytes,
        max_video_bytes=settings.media_max_video_bytes,
        signed_url_ttl_seconds=settings.media_signed_url_ttl_seconds,
        job_repository=job_repository,
    )
