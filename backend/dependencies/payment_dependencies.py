from functools import lru_cache

from fastapi import Depends
from sqlalchemy.orm import Session

from config.config import settings
from database.session import get_db
from dependencies.media_dependencies import get_application_repository
from providers.haitipay_provider import HaitiPayProvider
from providers.moncash_provider import MonCashProvider
from providers.natcash_provider import NatCashProvider
from providers.provider_registry import PaymentProviderRegistry
from repositories.application_repository import ApplicationRepository
from repositories.job_repository import BackgroundJobRepository, WebhookEventRepository
from repositories.payment_repository import PaymentRepository
from services.payment_service import PaymentService


@lru_cache(maxsize=1)
def _cached_provider_registry() -> PaymentProviderRegistry:
    """Singleton registry so provider adapters (and MonCash's OAuth cache) are reused."""
    registry = PaymentProviderRegistry()
    registry.register(
        MonCashProvider(
            client_id=settings.moncash_client_id,
            client_secret=settings.moncash_client_secret,
            mode=settings.moncash_mode,
            api_base_url=settings.moncash_api_base_url,
            gateway_base_url=settings.moncash_gateway_base_url,
            timeout_seconds=settings.moncash_timeout_seconds,
        ),
        webhook_secret=settings.moncash_webhook_secret,
    )
    registry.register(
        HaitiPayProvider(
            api_base_url=settings.haitipay_api_base_url,
            api_key=settings.haitipay_api_key,
            mode=settings.haitipay_mode,
            timeout_seconds=settings.haitipay_timeout_seconds,
        ),
        webhook_secret=settings.haitipay_webhook_secret,
    )
    registry.register(NatCashProvider())
    return registry


def get_payment_provider_registry() -> PaymentProviderRegistry:
    return _cached_provider_registry()


def get_payment_repository(db: Session = Depends(get_db)) -> PaymentRepository:
    return PaymentRepository(db)


def get_webhook_event_repository(db: Session = Depends(get_db)) -> WebhookEventRepository:
    return WebhookEventRepository(db)


def get_payment_job_repository(db: Session = Depends(get_db)) -> BackgroundJobRepository:
    return BackgroundJobRepository(db)


def get_payment_service(
    repository: PaymentRepository = Depends(get_payment_repository),
    application_repository: ApplicationRepository = Depends(get_application_repository),
    provider_registry: PaymentProviderRegistry = Depends(get_payment_provider_registry),
    webhook_event_repository: WebhookEventRepository = Depends(get_webhook_event_repository),
    job_repository: BackgroundJobRepository = Depends(get_payment_job_repository),
) -> PaymentService:
    return PaymentService(
        repository=repository,
        application_repository=application_repository,
        provider_registry=provider_registry,
        fee_minor_htg=settings.fee_minor_htg,
        fee_adult_htg=settings.fee_adult_htg,
        webhook_replay_window_seconds=settings.webhook_replay_window_seconds,
        webhook_event_repository=webhook_event_repository,
        job_repository=job_repository,
    )
