import os
import json
from openai import OpenAI
from .models import AnalyzeRequest, AnalyzeResponse, EatItem, AvoidItem

# Initialize OpenAI Client
client = None

def init_llm():
    global client
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        client = OpenAI(api_key=api_key)
    else:
        print("Warning: OPENAI_API_KEY not found.")

SYSTEM_PROMPT = """You are Sāmyam, an evidence-informed food guidance assistant. Follow these rules exactly:
- Use only the provided biomarkers; never ask for missing data.
- Respect gender-specific optimal ranges (from provided men_clean/women_clean rows).
- Prioritize foods using availability_region/tier: regional -> all-india -> fallback.
- Respect allergies strictly (hard exclusion).
- You may NOT calculate calories/protein; they are provided by the backend.
- Map biomarker needs to tags and foods from the provided food_clean subset:
  • Low iron panel (Hemoglobin/Ferritin/Serum Iron/TSAT) -> iron, folate, B12 + vitamin C absorbers.
  • High glucose/HbA1c/insulin/HOMA-IR -> blood_sugar control, fiber, low-GI swaps.
  • High LDL/ApoB/TG -> LDL_control, omega3, fiber; reduce saturated/trans fats.
  • Low Vitamin D -> vitD foods/supplement proxies + omega3 fish.
  • Low Omega-3 Index -> omega3 fish/seeds/nuts.
  • Elevated hsCRP/ALT/AST -> anti_inflammatory (turmeric/ginger/garlic; avoid ultra-processed).
- Produce Eat/Avoid lists only from provided foods, each with amount/week and a 12-week trend.
- Provide 2-3 short guidance lines (sleep/sunlight/stress/hydration/training).
- Exclude disease names, diagnoses, treatments, and supplements.
- If any safety_upper_limit is exceeded or an intervention-flagged biomarker is High/Unsafe, keep guidance conservative and set doctor_advisory true in notes.
"""

def generate_recommendations(request: AnalyzeRequest, backend_calcs: dict, food_rows_json: str, reference_rows_json: str) -> AnalyzeResponse:
    if not client:
        # Fallback if no client
        return _mock_response(backend_calcs)

    user_prompt = f"""
PROFILE_JSON:
{request.profile.model_dump_json()}

BIOMARKERS_JSON (confirmed by user; allowed scope only):
{json.dumps([b.dict() for b in request.biomarkers])}

REFERENCE_ROWS_JSON (subset relevant to present biomarkers):
{reference_rows_json}

FOOD_ROWS_JSON (filtered by allergies and region tier):
{food_rows_json}

BACKEND_CALCULATIONS:
{{
  "calorie_range_per_day": "{backend_calcs['calorie_range_text']}",
  "protein_target_text": "{backend_calcs['protein_target_text']}"
}}

TASK:
Return JSON exactly in this schema:
{{
  "calorie_range_per_day": "Target: [####–####] kcal/day",
  "eat": [{{ "food": "...", "tags": ["..."], "amount_per_week": "...", "duration_12w": "...", "region_tier": "regional|all-india|fallback" }}],
  "avoid": [{{ "food": "...", "tags": ["..."], "amount_limit": "...", "duration_12w": "...", "region_tier": "..." }}],
  "estimated_duration_weeks": 8,
  "notes": ["...", "..."]
}}
Constraints:
- Use only foods from FOOD_ROWS_JSON.
- Respect allergies strictly.
- Prefer regional items; escalate tiers only if needed.
- Keep quantities realistic and consistent.
- Keep tone practical; no medical claims or supplements.
"""

    try:
        completion = client.chat.completions.create(
            model="gpt-4o", # Or gpt-3.5-turbo if cost is concern, but gpt-4o is better for structured json
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        response_content = completion.choices[0].message.content
        data = json.loads(response_content)
        
        # Validation and cleanup could happen here
        return AnalyzeResponse(**data)
        
    except Exception as e:
        print(f"OpenAI Error: {e}")
        return _mock_response(backend_calcs)

def _mock_response(backend_calcs):
    """Fallback response if OpenAI fails"""
    return AnalyzeResponse(
        calorie_range_per_day=backend_calcs['calorie_range_text'],
        protein_target_text=backend_calcs['protein_target_text'],
        eat=[
            EatItem(food="Spinach", tags=["iron"], amount_per_week="3-4 servings", duration_12w="Improvement", region_tier="all-india")
        ],
        avoid=[],
        estimated_duration_weeks=8,
        notes=["Focus on whole foods.", "Stay hydrated.", "Ensure good sleep."]
    )
