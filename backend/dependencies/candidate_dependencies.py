from fastapi import Depends
from supabase import Client
from database.database import get_supabase
from repositories.candidate_repository import CandidateRepository
from services.candidate_services import CandidateService


def get_candidate_repository(db: Client = Depends(get_supabase)) -> CandidateRepository:
    return CandidateRepository(db)

def get_candidate_service(repository: CandidateRepository = Depends(get_candidate_repository)) -> CandidateService:
    return CandidateService(repository)