from pydantic import BaseModel, ConfigDict 
from datetime import datetime
from pydantic import Field
from uuid import UUID
from enums.enums import TalentCategory

class CandidateCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150, str_strip_whitespace=True)
    age: int = Field(ge=12, le=25)
    gender : str | None = None
    city_commune : str
    talent_category : TalentCategory
    height_cm: int | None = None
    weight_kg: float | None = None
    talent_description : str
    
class CandidateResponse(CandidateCreate):
    id : UUID
    created_at : datetime
    model_config = ConfigDict(from_attributes=True)
    
class CandidateUpdate(BaseModel):

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )
    gender: str | None = None
    city_commune: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )
    talent_category: TalentCategory | None = None
    height_cm: int | None = None
    weight_kg: float | None = None
    talent_description: str | None = None
    