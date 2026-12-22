from pydantic import BaseModel, ConfigDict, Field, model_validator
from datetime import datetime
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
    
_NON_NULLABLE_UPDATE_FIELDS = (
    "full_name",
    "city_commune",
    "talent_category",
    "talent_description",
)


class CandidateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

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

    @model_validator(mode="after")
    def reject_explicit_null_on_required_fields(self) -> "CandidateUpdate":
        for field_name in _NON_NULLABLE_UPDATE_FIELDS:
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")
        return self
    