from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)

from dependencies.media_dependencies import (
    AuthPrincipal,
    require_application_access,
)
from dependencies.payment_dependencies import get_payment_service
from providers.payment_provider import PaymentProviderError
from schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentListResponse,
    PaymentResponse,
    PaymentWebhookRequest,
)
from services.payment_service import (
    PaymentConflictError,
    PaymentNotFoundError,
    PaymentService,
    PaymentSignatureError,
    PaymentValidationError,
)

router = APIRouter(prefix="/api/v1", tags=["Payments"])


@router.post(
    "/applications/{application_id}/payments",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
        404: {"description": "Application or linked candidate not found"},
        409: {"description": "Idempotency key conflict"},
        422: {"description": "Invalid payload or ineligible candidate age"},
        502: {"description": "Payment provider unavailable or rejected request"},
    },
)
def initialize_application_payment(
    application_id: UUID,
    payload: PaymentCreateRequest,
    _principal: AuthPrincipal = Depends(require_application_access),
    service: PaymentService = Depends(get_payment_service),
) -> PaymentResponse:
    try:
        return service.initialize_payment(application_id, payload)
    except PaymentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PaymentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except PaymentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except PaymentProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get(
    "/applications/{application_id}/payments",
    response_model=PaymentListResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
    },
)
def list_application_payments(
    application_id: UUID,
    response: Response,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _principal: AuthPrincipal = Depends(require_application_access),
    service: PaymentService = Depends(get_payment_service),
) -> PaymentListResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.list_payments(application_id, limit=limit, offset=offset)


@router.post(
    "/payments/webhook",
    response_model=PaymentResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Invalid webhook signature"},
        404: {"description": "Payment record not found"},
        409: {"description": "Amount/currency mismatch or invalid state transition"},
        422: {"description": "Invalid webhook payload"},
        502: {"description": "Payment provider verification failed"},
    },
)
async def payment_webhook(
    request: Request,
    payload: PaymentWebhookRequest,
    x_webhook_signature: str | None = Header(default=None, alias="X-Webhook-Signature"),
    x_webhook_timestamp: str | None = Header(default=None, alias="X-Webhook-Timestamp"),
    service: PaymentService = Depends(get_payment_service),
) -> PaymentResponse:
    """Separate from user JWT auth: verifies signature/timestamp (if configured) and re-queries provider."""
    raw_body = await request.body()
    try:
        return service.verify_and_record_webhook(
            payload,
            raw_body=raw_body,
            signature_header=x_webhook_signature,
            timestamp_header=x_webhook_timestamp,
        )
    except PaymentSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except PaymentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PaymentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except PaymentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except PaymentProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
