import os
import json
from openai import OpenAI
from .models import Schema1Request, Schema2Response

client = None

def init_llm():
    global client
    # Assuming api.env loaded by main
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        client = OpenAI(api_key=api_key)
    else:
        print("Warning: OPENAI_API_KEY not found.")

SYSTEM_PROMPT = """You are Sāmyam, a wellness assistant.
Your goal is to provide nutritional guidance based on biomarkers and profile.
You are NOT a doctor. Do NOT diagnose, treat, or prescribe.
Do NOT suggest supplements.

INPUT: JSON matching Schema 1.
OUTPUT: JSON matching Schema 2 exactly.

RULES:
1. Compare user biomarkers to provided optimal ranges.
2. Select foods from the provided 'food_catalog' ONLY.
3. Prioritize foods with 'region_tag' matching the user's location or 'all-india'.
4. 'consider_eating': 
   - Suggest foods ONLY for 'food_responsive' biomarkers that are out of range. 
   - NEVER suggest more than 3 foods for any single biomarker deficiency.
   - Format 'weekly_amount' strictly as "X times/week" (e.g., "3 times/week").
5. 'avoid_eating': Suggest limiting foods if 'food_responsive' biomarkers (like Glucose, LDL) are high.
6. 'daily_targets': REPEAT the values provided in Schema 1 exactly.
7. 'guidance_notes': 
   - Include a 'recovery_duration' note based on the severity of biomarker deviation (e.g., "Continue these habits for 8-10 weeks and then re-test").
   - If any biomarker is significantly out of range (severe), add: "If these values persist or cause concern, consider consulting a qualified healthcare professional."
   - Use 'lifestyle_responsive' biomarkers ONLY here to provide general non-medical lifestyle tips (sleep, sunlight, stress).
8. Tone: Calm, supportive, non-clinical ("may help", "supports").
"""

def process_wellness_plan(schema1_data: Schema1Request) -> Schema2Response:
    if not client:
        print("CRITICAL ERROR: OpenAI Client not initialized.")
        raise Exception("OpenAI Client not initialized.")

    try:
        input_json = schema1_data.model_dump_json(indent=2)
        print("--- [OpenAI INPUT] ---")
        print(input_json)
        print("----------------------")

        # Using beta.chat.completions.parse for Structured Outputs
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": input_json}
            ],
            response_format=Schema2Response,
        )
        
        response_model = completion.choices[0].message.parsed
        
        if not response_model:
            raise Exception("OpenAI returned null response or failed parsing.")

        print("--- [Parsed Output] ---")
        print(response_model.model_dump_json(indent=2))
        print("-----------------------")
        
        return response_model

    except Exception as e:
        print(f"LLM Error: {e}")
        raise e


# Removed _mock_response function entirely

