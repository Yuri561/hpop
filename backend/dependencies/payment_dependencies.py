from functools import lru_cache

from fastapi import Depends
from sqlalchemy.orm import Session

from config.config import settings
from database.session import get_db
from dependencies.media_dependencies import get_application_repository
from providers.moncash_provider import MonCashProvider
from providers.payment_provider import PaymentProviderProtocol
from repositories.application_repository import ApplicationRepository
from repositories.payment_repository import PaymentRepository
from services.payment_service import PaymentService


@lru_cache(maxsize=1)
def _cached_moncash_provider() -> MonCashProvider:
    # Singleton so the OAuth token cache is shared across requests (O(1) cache hit).
    return MonCashProvider(
        client_id=settings.moncash_client_id,
        client_secret=settings.moncash_client_secret,
        mode=settings.moncash_mode,
        api_base_url=settings.moncash_api_base_url,
        gateway_base_url=settings.moncash_gateway_base_url,
        timeout_seconds=settings.moncash_timeout_seconds,
    )


def get_payment_provider() -> PaymentProviderProtocol:
    return _cached_moncash_provider()


def get_payment_repository(db: Session = Depends(get_db)) -> PaymentRepository:
    return PaymentRepository(db)


def get_payment_service(
    repository: PaymentRepository = Depends(get_payment_repository),
    application_repository: ApplicationRepository = Depends(get_application_repository),
    provider: PaymentProviderProtocol = Depends(get_payment_provider),
) -> PaymentService:
    return PaymentService(
        repository=repository,
        application_repository=application_repository,
        provider=provider,
        fee_minor_htg=settings.fee_minor_htg,
        fee_adult_htg=settings.fee_adult_htg,
        webhook_secret=settings.moncash_webhook_secret,
    )
