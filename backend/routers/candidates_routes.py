from fastapi import APIRouter, Depends, HTTPException, Response, status
from uuid import UUID

from schemas.candidate_schema import (
    CandidateCreate,
    CandidateUpdate,
    CandidateResponse
)

from services.candidate_services import CandidateService
from dependencies.candidate_dependencies import get_candidate_service

router = APIRouter(
    prefix="/api/v1/candidates",
    tags=["Candidates"]
)

@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def register_candidate(
    candidate: CandidateCreate,
    service: CandidateService = Depends(get_candidate_service)
):
    return service.register_candidate(candidate)


@router.get("/{candidate_id}", response_model=CandidateResponse, status_code=status.HTTP_200_OK)
def get_candidate(candidate_id: UUID, service: CandidateService = Depends(get_candidate_service)):
    result = service.get_candidate(candidate_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="candidate not found")
    return result 


@router.get("", response_model=list[CandidateResponse], status_code=status.HTTP_200_OK)
def get_all_candidates( service: CandidateService = Depends(get_candidate_service)):
    result = service.list_candidates()
    return result


@router.patch("/{candidate_id}", response_model=CandidateResponse, status_code=status.HTTP_200_OK)
def update_candidate(candidate_id: UUID, candidate_update: CandidateUpdate, service: CandidateService = Depends(get_candidate_service)):

    if not candidate_update.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided"
        )

    result = service.update_candidate(candidate_id, candidate_update)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found"
        )

    return result

@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: UUID, service: CandidateService = Depends(get_candidate_service)) -> Response:
    deleted = service.delete_candidate(candidate_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)