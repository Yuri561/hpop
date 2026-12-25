from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)

from dependencies.media_dependencies import (
    AuthPrincipal,
    require_application_access,
)
from dependencies.payment_proof_dependencies import (
    get_payment_proof_service,
    require_staff,
)
from enums.payment_enums import PaymentProofStatus
from schemas.payment_proof_schema import (
    PaymentProofCandidateResponse,
    PaymentProofReviewQueueResponse,
    PaymentProofStaffResponse,
    PaymentProofVerifyRequest,
)
from services.media_service import (
    MediaPayloadTooLargeError,
    MediaPersistenceError,
    MediaStorageError,
    MediaUnsupportedTypeError,
    MediaValidationError,
)
from services.payment_proof_service import (
    PaymentProofConflictError,
    PaymentProofNotFoundError,
    PaymentProofService,
)

router = APIRouter(prefix="/api/v1", tags=["Payment Proofs"])


@router.post(
    "/applications/{application_id}/payments/{payment_id}/proof",
    response_model=PaymentProofCandidateResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
        404: {"description": "Payment not found for this application"},
        409: {"description": "Payment already settled or duplicate transaction reference"},
        413: {"description": "Receipt file exceeds maximum allowed size"},
        415: {"description": "Unsupported or spoofed receipt image format"},
        422: {"description": "Invalid transaction reference or empty file"},
        502: {"description": "Receipt storage failure"},
        503: {"description": "Receipt metadata persistence failure"},
    },
)
async def submit_payment_proof(
    application_id: UUID,
    payment_id: UUID,
    transaction_reference: str = Form(..., min_length=4, max_length=128),
    file: UploadFile = File(...),
    principal: AuthPrincipal = Depends(require_application_access),
    service: PaymentProofService = Depends(get_payment_proof_service),
) -> PaymentProofCandidateResponse:
    try:
        return await service.submit_proof(
            application_id=application_id,
            payment_id=payment_id,
            submitted_by=principal.user_id,
            transaction_reference=transaction_reference,
            upload=file,
        )
    except PaymentProofNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PaymentProofConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except MediaPayloadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(exc)
        ) from exc
    except MediaUnsupportedTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)
        ) from exc
    except MediaValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except MediaStorageError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except MediaPersistenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.get(
    "/applications/{application_id}/payments/{payment_id}/proof",
    response_model=PaymentProofCandidateResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
        404: {"description": "No receipt proof found for this payment"},
    },
)
def get_payment_proof_status(
    application_id: UUID,
    payment_id: UUID,
    response: Response,
    _principal: AuthPrincipal = Depends(require_application_access),
    service: PaymentProofService = Depends(get_payment_proof_service),
) -> PaymentProofCandidateResponse:
    """Masked, status-only receipt card for the owning candidate (no signed URL)."""
    response.headers["Cache-Control"] = "no-store"
    try:
        return service.get_candidate_proof_status(application_id, payment_id)
    except PaymentProofNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/payments/proofs/review-queue",
    response_model=PaymentProofReviewQueueResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Staff role required"},
        502: {"description": "Unable to generate signed receipt URLs"},
    },
)
def list_payment_proof_review_queue(
    response: Response,
    status_filter: PaymentProofStatus | None = Query(
        default=PaymentProofStatus.PENDING_REVIEW, alias="status"
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _staff: AuthPrincipal = Depends(require_staff),
    service: PaymentProofService = Depends(get_payment_proof_service),
) -> PaymentProofReviewQueueResponse:
    """Staff-only review queue returning short-lived signed URLs for receipt images."""
    response.headers["Cache-Control"] = "no-store"
    try:
        return service.list_staff_review_queue(
            status_filter=status_filter,
            limit=limit,
            offset=offset,
        )
    except MediaStorageError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/payments/{payment_id}/proof/{proof_id}/verify",
    response_model=PaymentProofStaffResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Staff role required"},
        404: {"description": "Payment or receipt proof not found"},
        409: {"description": "Duplicate reference or invalid state transition"},
    },
)
def verify_payment_proof(
    payment_id: UUID,
    proof_id: UUID,
    payload: PaymentProofVerifyRequest,
    staff: AuthPrincipal = Depends(require_staff),
    service: PaymentProofService = Depends(get_payment_proof_service),
) -> PaymentProofStaffResponse:
    try:
        return service.verify_proof(
            payment_id=payment_id,
            proof_id=proof_id,
            reviewed_by=staff.user_id,
            decision=payload.decision,
            rejection_reason=payload.rejection_reason,
        )
    except PaymentProofNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PaymentProofConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
