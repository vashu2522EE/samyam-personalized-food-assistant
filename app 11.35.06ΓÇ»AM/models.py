from pydantic import BaseModel, Field
from typing import List, Optional, Literal

# Input Models
class Profile(BaseModel):
    name: str = Field(..., description="User's full name")
    age: int = Field(..., ge=18, le=100)
    gender: Literal["Male", "Female"]
    height_cm: float = Field(..., gt=50, lt=300)
    weight_kg: float = Field(..., gt=20, lt=500)
    activity: Literal["low", "moderate", "high"]
    city_district: str = Field(..., description="User's location")
    allergies: List[str] = Field(default_factory=list)

class BiomarkerInput(BaseModel):
    name: str
    value: float
    unit: str

class AnalyzeRequest(BaseModel):
    profile: Profile
    biomarkers: List[BiomarkerInput]

# Output Models
class EatItem(BaseModel):
    food: str
    tags: List[str]
    amount_per_week: str
    duration_12w: str
    region_tier: str

class AvoidItem(BaseModel):
    food: str
    tags: List[str]
    amount_limit: str
    duration_12w: str
    region_tier: str

class AnalyzeResponse(BaseModel):
    calorie_range_per_day: str
    protein_target_text: Optional[str] = None # Internal/Debug use mostly, but good to have
    eat: List[EatItem]
    avoid: List[AvoidItem]
    estimated_duration_weeks: int
    notes: List[str]
