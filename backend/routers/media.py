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
    get_media_service,
    require_application_access,
)
from enums.media_enums import MediaKind
from schemas.media_schema import MediaListResponse, MediaRecordResponse
from services.media_service import (
    MediaNotFoundError,
    MediaPayloadTooLargeError,
    MediaPersistenceError,
    MediaService,
    MediaStorageError,
    MediaUnsupportedTypeError,
    MediaValidationError,
)

router = APIRouter(
    prefix="/api/v1/applications/{application_id}/media",
    tags=["Media"],
)


@router.post(
    "",
    response_model=MediaRecordResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
        413: {"description": "Uploaded file exceeds size limit for media kind"},
        415: {"description": "Unsupported or mismatched file format"},
        422: {"description": "Invalid upload request or empty file"},
        502: {"description": "Private media storage failure"},
        503: {"description": "Media metadata persistence failure"},
    },
)
async def upload_application_media(
    application_id: UUID,
    kind: MediaKind = Form(...),
    file: UploadFile = File(...),
    _principal: AuthPrincipal = Depends(require_application_access),
    service: MediaService = Depends(get_media_service),
) -> MediaRecordResponse:
    try:
        return await service.upload_media(application_id, kind, file)
    except MediaPayloadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except MediaUnsupportedTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except MediaValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except MediaStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except MediaPersistenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=MediaListResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
        502: {"description": "Unable to sign media URLs"},
    },
)
def list_application_media(
    application_id: UUID,
    response: Response,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _principal: AuthPrincipal = Depends(require_application_access),
    service: MediaService = Depends(get_media_service),
) -> MediaListResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        return service.list_media(application_id, limit=limit, offset=offset)
    except MediaStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{media_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"description": "Authentication required or invalid token"},
        403: {"description": "Forbidden — caller does not own this application"},
        404: {"description": "Media record not found"},
    },
)
def delete_application_media(
    application_id: UUID,
    media_id: UUID,
    _principal: AuthPrincipal = Depends(require_application_access),
    service: MediaService = Depends(get_media_service),
) -> Response:
    try:
        service.delete_media(application_id, media_id)
    except MediaNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
