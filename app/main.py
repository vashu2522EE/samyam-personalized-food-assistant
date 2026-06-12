# filename: app/main.py
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.ocr_engine import extract_text_from_file
from app.biomarker_parser import parse_biomarkers
from app.recommendation_engine import engine
from app.models import UserProfile, RecommendationResponse
from typing import List
import json
import uvicorn

app = FastAPI()

# CORS for local development; tighten in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (index, results, css)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/analyze", response_model=RecommendationResponse)
async def analyze_report(
    name: str = Form(...),
    age: int = Form(...),
    gender: str = Form(...),                 # "Male" | "Female"
    location: str = Form(...),
    height_cm: float = Form(...),            # REQUIRED
    weight_kg: float = Form(...),            # REQUIRED
    activity: str = Form(...),               # "low" | "moderate" | "high"
    allergies: str = Form(""),               # Comma separated (from multi-select)
    file: UploadFile = File(...),
    agree: bool = Form(False)                # consent checkbox in form
):
    if not agree:
        raise HTTPException(status_code=400, detail="Consent required: wellness guidance only; not medical advice.")

    # 1) Read and OCR file via Tesseract
    content = await file.read()
    text = await extract_text_from_file(content, file.filename)

    # Allow processing even if OCR returns empty (graceful partial data rule)
    # But log the condition for debugging
    if not text:
        print("Warning: OCR returned empty text; proceeding with available profile-only recommendations.")

    # 2) Parse biomarkers (works with partial availability; do not force missing markers)
    try:
        biomarkers = parse_biomarkers(text, gender)
    except Exception as e:
        print(f"Biomarker parse error: {e}")
        biomarkers = []

    # 3) Normalize allergies from comma-separated string
    allergy_list: List[str] = []
    if allergies:
        allergy_list = [a.strip() for a in allergies.split(',') if a.strip()]

    # 4) Build UserProfile
    profile = UserProfile(
        name=name,
        age=age,
        gender=gender,
        location=location,
        height_cm=height_cm,
        weight_kg=weight_kg,
        activity_level=activity,
        allergies=allergy_list
    )

    # 5) Generate region-first, allergy-aware recommendations with amounts/week and 12-week expectations
    recommendation = engine.generate(profile, biomarkers)

    # 6) Return JSON matching RecommendationResponse (frontend reads localStorage and renders results.html)
    return recommendation

if __name__ == "__main__":
    # Run: uvicorn app.main:app --reload
    uvicorn.run(app, host="0.0.0.0", port=8000)
