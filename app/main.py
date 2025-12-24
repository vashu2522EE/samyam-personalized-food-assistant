from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
import uvicorn
from contextlib import asynccontextmanager
from dotenv import load_dotenv

from .models import (
    UserProfile, Biomarker, Schema1Request, Schema2Response, 
    DailyTargets, Range, Meta, Constraints, OptimalRange, Location
)

from .logic import load_data, calculate_metrics, get_optimal_ranges, filter_foods
from .llm import init_llm, process_wellness_plan

load_dotenv("api.env")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    load_data()
    init_llm()
    yield
    # Shutdown

app = FastAPI(lifespan=lifespan)

# Request Model for the API (Frontend sends this)
class FrontendAnalysisRequest(BaseModel):
    profile: UserProfile
    biomarkers: List[dict] # {name, value, unit} - simplified input from JS

@app.post("/analyze", response_model=Schema2Response)
async def analyze(request: FrontendAnalysisRequest):
    # 1. Deterministic Calculations
    metrics = calculate_metrics(
        gender=request.profile.gender,
        weight_kg=request.profile.weight_kg,
        height_cm=request.profile.height_cm,
        age=request.profile.age,
        activity=request.profile.activity_level
    )
    
    # 2. Enrich Biomarkers with Ranges
    enriched_biomarkers = []
    for b in request.biomarkers:
        b_name = b.get("name")
        b_val = float(b.get("value"))
        b_unit = b.get("unit")
        
        ranges = get_optimal_ranges(request.profile.gender, b_name)
        
        enriched_biomarkers.append(Biomarker(
            name=b_name,
            value=b_val,
            unit=b_unit,
            optimal_range=OptimalRange(low=ranges["low"], high=ranges["high"]),
            category="food_responsive"
        ))

    # 3. Filter Foods
    # Collect allergies from somewhere? The UserProfile defined in models has UserProfile (basic info).
    # Wait, the Schema1 'user_profile' Pydantic model doesn't have allergies strings directly?
    # Schema1 has "constraints" -> "allergies".
    # But UserProfile model in models.py (Step 130) has name, age, gender... location.
    # FrontendRequest needs to pass allergies too?
    # I should update FrontendAnalysisRequest to include allergies or use Constraints.
    # The Schema1 definition has "constraints": {"allergies": []}. 
    # Frontend logic should pass allergies.
    
    # Let's assume the frontend sends allergies inside constraints or separate logic.
    # I will modify FrontendAnalysisRequest loosely or expect them.
    pass 
    
# I need to redefine the Request model quickly to be practical for the frontend to send.
class AnalysisPayload(BaseModel):
    profile: UserProfile
    biomarkers: List[dict]
    allergies: List[str]

@app.post("/analyze_complete", response_model=Schema2Response)
async def analyze_complete(payload: AnalysisPayload):
    # 1. Math
    metrics = calculate_metrics(
        gender=payload.profile.gender,
        weight_kg=payload.profile.weight_kg,
        height_cm=payload.profile.height_cm,
        age=payload.profile.age,
        activity=payload.profile.activity_level
    )

    # 2. Biomarkers
    enriched_biomarkers = []
    for b in payload.biomarkers:
        # User input might ignore case, but logic expects cleaner handling.
        ranges = get_optimal_ranges(payload.profile.gender, b['name'])
        enriched_biomarkers.append(Biomarker(
            name=b['name'],
            value=float(b['value']),
            unit=b['unit'],
            optimal_range=OptimalRange(low=ranges['low'], high=ranges['high']),
            category=b.get('category', 'food_responsive')
        ))
        
    # 3. Food Catalog
    # Uses allergies + city -> region logic
    food_catalog = filter_foods(payload.allergies, payload.profile.location.city)
    
    # 4. Construct Schema 1
    daily_targets = DailyTargets(
        calorie_range_kcal=Range(min=metrics["calorie_range_kcal"]["min"], max=metrics["calorie_range_kcal"]["max"]),
        water_range_liters=Range(min=metrics["water_range_liters"]["min"], max=metrics["water_range_liters"]["max"])
    )
    
    constraints = Constraints(
        allergies=payload.allergies,
        exclude_supplements=True,
        exclude_medical_advice=True
    )
    
    schema1_req = Schema1Request(
        meta=Meta(),
        user_profile=payload.profile,
        daily_targets=daily_targets,
        biomarkers=enriched_biomarkers,
        constraints=constraints,
        food_catalog=food_catalog
    )
    
    # 5. Call LLM
    result_schema2 = process_wellness_plan(schema1_req)
    
    # --- CRITICAL GUARDRAIL ---
    # Inspect user-provided biomarkers
    has_food_responsive = any(b.category == "food_responsive" for b in enriched_biomarkers)
    
    if not has_food_responsive:
        # Force empty lists
        result_schema2.consider_eating = []
        result_schema2.avoid_eating = []
        print("GUARDRAIL ACTIVE: No food-responsive biomarkers found. Food lists cleared.")
        
    return result_schema2


app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_root():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
