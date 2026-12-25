from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from supabase import Client

from config.config import settings
from database.database import get_supabase
from database.session import get_db
from dependencies.media_dependencies import AuthPrincipal, get_current_principal
from dependencies.payment_dependencies import get_payment_repository
from repositories.job_repository import BackgroundJobRepository
from repositories.payment_proof_repository import PaymentProofRepository
from repositories.payment_repository import PaymentRepository
from services.media_storage import MediaStorageProtocol, SupabaseMediaStorage
from services.payment_proof_service import PaymentProofService


def require_staff(
    principal: AuthPrincipal = Depends(get_current_principal),
) -> AuthPrincipal:
    """Restrict financial receipt viewing and verification strictly to authorized staff."""
    if not principal.is_staff:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff role required to access payment receipts.",
        )
    return principal


def get_payment_proof_repository(db: Session = Depends(get_db)) -> PaymentProofRepository:
    return PaymentProofRepository(db)


def get_receipt_storage(
    supabase: Client = Depends(get_supabase),
) -> MediaStorageProtocol:
    return SupabaseMediaStorage(
        client=supabase,
        bucket_name=settings.payment_receipt_bucket_name,
    )


def get_receipt_job_repository(db: Session = Depends(get_db)) -> BackgroundJobRepository:
    return BackgroundJobRepository(db)


def get_payment_proof_service(
    proof_repository: PaymentProofRepository = Depends(get_payment_proof_repository),
    payment_repository: PaymentRepository = Depends(get_payment_repository),
    storage: MediaStorageProtocol = Depends(get_receipt_storage),
    job_repository: BackgroundJobRepository = Depends(get_receipt_job_repository),
) -> PaymentProofService:
    return PaymentProofService(
        proof_repository=proof_repository,
        payment_repository=payment_repository,
        storage=storage,
        max_receipt_bytes=settings.payment_receipt_max_bytes,
        signed_url_ttl_seconds=settings.payment_receipt_signed_url_ttl_seconds,
        job_repository=job_repository,
    )
