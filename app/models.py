from pydantic import BaseModel
from typing import List, Optional, Dict

class UserProfile(BaseModel):
    name: str
    age: int
    gender: str
    location: str
    height_cm: float
    weight_kg: float
    activity_level: str # "low", "moderate", "high"
    allergies: List[str] = []

class BiomarkerResult(BaseModel):
    name: str
    value: float
    units: str = ""
    status: str # "Low", "Optimal", "High", "Unsafe", "Normal"
    flagged: bool = False

class FoodItem(BaseModel):
    name: str
    formatted_text: str = ""
    category: str
    amount: str = ""
    avoid: bool = False
    reason: str = ""

class ResultsMetadata(BaseModel):
    calorie_range: str # "[2000-2100] kcal/day"
    protein_target: str # "100-120g protein/day"
    bmi: float
    bmr: int

class RecommendationResponse(BaseModel):
    foods_to_eat: List[FoodItem]
    foods_to_avoid: List[FoodItem]
    weekly_plan: List[str] # General summary lines
    meta: ResultsMetadata
    disclaimer: str
