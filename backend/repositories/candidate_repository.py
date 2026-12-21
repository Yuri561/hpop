from uuid import UUID

from supabase import Client
from schemas.candidate_schema import CandidateCreate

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