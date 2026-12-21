from uuid import UUID

from schemas.candidate_schema import CandidateCreate, CandidateUpdate
from repositories.candidate_repository import CandidateRepository


class CandidateService:

    def __init__(self, repository: CandidateRepository):
        self.repository = repository
        
    def register_candidate(self, candidate: CandidateCreate) -> dict:
         return self.repository.create_candidate(candidate)
     
    def get_candidate(self, candidate_id: UUID) -> dict | None:
        return self.repository.get_candidate_by_id(candidate_id)
    
    def list_candidates(self) -> list[dict]:
        return self.repository.get_all_candidates()
    
    def update_candidate(self, candidate_id: UUID, candidate_update : CandidateUpdate) -> dict | None:
        return self.repository.update_candidate(candidate_id, candidate_update)
    
    def delete_candidate(self, candidate_id: UUID) -> bool:
        return self.repository.delete_candidate(candidate_id)
        
     