from pydantic import BaseModel, Field
from typing import List, Optional, Literal

# --- Common Blocks ---

class Meta(BaseModel):
    product: str = "samyam"
    version: str = "1.1"
    intent: str = "nutrition_guidance_only"

class Location(BaseModel):
    city: str
    region: str
    country: str = "India"

class Range(BaseModel):
    min: float
    max: float

class OptimalRange(BaseModel):
    low: float
    high: float

# --- Schema 1: Input to LLM ---

class UserProfile(BaseModel):
    name: str
    age: int
    gender: Literal["Male", "Female"]
    height_cm: float
    weight_kg: float
    activity_level: Literal["low", "moderate", "high"]
    location: Location

class DailyTargets(BaseModel):
    calorie_range_kcal: Range
    water_range_liters: Range

class Biomarker(BaseModel):
    name: str
    value: float
    unit: str
    optimal_range: OptimalRange
    category: str = "food_responsive"

class Constraints(BaseModel):
    allergies: List[str]
    exclude_supplements: bool = True
    exclude_medical_advice: bool = True

class FoodCatalogItem(BaseModel):
    food_name: str
    region_tag: str
    nutrients: List[str]

class Schema1Request(BaseModel):
    meta: Meta
    user_profile: UserProfile
    daily_targets: DailyTargets
    biomarkers: List[Biomarker]
    constraints: Constraints
    food_catalog: List[FoodCatalogItem]

# --- Schema 2: Output from LLM ---

class ConsiderItem(BaseModel):
    food: str
    reason: str
    weekly_amount: str
    priority: Literal["primary", "secondary"]

class AvoidItem(BaseModel):
    food: str
    reason: str

class GuidanceNote(BaseModel):
    type: Literal["eating_pattern", "activity", "sunlight", "hydration", "medical_note"]
    text: str

class DailyTargetsOutput(BaseModel):
    calories_kcal_range: Range
    water_liters_range: Range

class Schema2Response(BaseModel):
    consider_eating: List[ConsiderItem]
    avoid_eating: List[AvoidItem]
    daily_targets: DailyTargetsOutput
    guidance_notes: List[GuidanceNote]
