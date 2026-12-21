from uuid import UUID

from supabase import Client
import supabase
from schemas.candidate_schema import CandidateCreate, CandidateUpdate

class CandidateRepository:
    def __init__(self, db: Client):
        self.db = db
        self.table_name = "candidates"
        
    #receive the object >>> convert it to a dict >> insert it to the db >> return the candidate
    def create_candidate(self,  candidate:CandidateCreate) -> dict:
        payload = candidate.model_dump(mode="json")
        response = (
            self.db.table(self.table_name)
            .insert(payload)
            .execute()
        )
        if not response.data:
            raise RuntimeError("Failed to retrieve created candidate")
        return response.data[0]
        
    def get_candidate_by_id(self, candidate_id: UUID) -> dict | None:
        response = (
            self.db.table(self.table_name)
            .select("*")
            .eq("id", str(candidate_id))
            .execute()
        )
        result = response.data
        if not result:
            return None
        return result[0]
    
    def get_all_candidates(self) -> list[dict]:
        response = (
            self.db.table(self.table_name)
            .select("*")
            .execute()
        )
        
        return response.data
    
    
    def update_candidate(self, candidate_id: UUID, candidate_update: CandidateUpdate) -> dict | None:
        update_data = candidate_update.model_dump(mode="json", exclude_unset=True
)
        response = (
            self.db.table(self.table_name)
            .update(update_data)
            .eq("id", str(candidate_id))
            .execute()
            
        )
        results = response.data
        if not results:
            return None
        return results[0]
    
    def delete_candidate(self, candidate_id: UUID) -> bool:
        response = (
            self.db.table(self.table_name)
            .delete().eq("id", str(candidate_id))
            .execute()
        )
        return bool(response.data)
    