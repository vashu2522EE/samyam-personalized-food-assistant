import pandas as pd
import math
import os

# Paths to CSVs - assumes running from project root
MEN_CSV_PATH = "men_clean.csv"
WOMEN_CSV_PATH = "women_clean.csv"
FOOD_CSV_PATH = "food_clean.csv"

# Global Dataframes
df_men = None
df_women = None
df_food = None

def load_data():
    global df_men, df_women, df_food
    try:
        df_men = pd.read_csv(MEN_CSV_PATH)
        df_women = pd.read_csv(WOMEN_CSV_PATH)
        df_food = pd.read_csv(FOOD_CSV_PATH)
        print("Data loaded successfully.")
    except Exception as e:
        print(f"Error loading CSV data: {e}")
        # Initialize empty if fail
        df_men = pd.DataFrame()
        df_women = pd.DataFrame()
        df_food = pd.DataFrame()

def calculate_metrics(gender: str, weight_kg: float, height_cm: float, age: int, activity: str):
    """
    Deterministic calculations for BMI, BMR, TDEE, Water.
    """
    # BMR (Mifflin-St Jeor)
    # Male: 10w + 6.25h − 5a + 5
    # Female: 10w + 6.25h − 5a − 161
    bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age)
    if gender == "Male":
        bmr += 5
    else:
        bmr -= 161
    
    # Activity Multipliers
    multipliers = {
        "low": 1.5,
        "moderate": 1.8,
        "high": 2.2
    }
    activity_factor = multipliers.get(activity, 1.5)
    tdee = bmr * activity_factor
    
    # Daily Target Range
    # General: [TDEE-10%, TDEE+5%]
    kcal_min = int(tdee * 0.90)
    kcal_max = int(tdee * 1.05)
    
    # Water: ~35ml per kg
    water_liters_min = round((weight_kg * 0.033), 1)
    water_liters_max = round((weight_kg * 0.040), 1)

    return {
        "calorie_range_kcal": {"min": kcal_min, "max": kcal_max},
        "water_range_liters": {"min": water_liters_min, "max": water_liters_max}
    }

def get_optimal_ranges(gender: str, biomarker_name: str) -> dict:
    """
    Lookup optimal range from gender-specific CSV.
    """
    df = df_men if gender == "Male" else df_women
    if df is None or df.empty:
        return {"low": 0, "high": 0}
    
    # Biomarker matching (case insensitive partial match usually safer, but prompt implies exact)
    # We will try exact match first
    row = df[df['biomarker'].str.lower() == biomarker_name.lower()]
    if not row.empty:
        return {
            "low": float(row.iloc[0]['optimal_low']),
            "high": float(row.iloc[0]['optimal_high'])
        }
    return {"low": 0, "high": 0}

def filter_foods(allergies: list, city: str):
    """
    Returns filtered food rows list (dicts).
    Logic:
    1. Filter out allergies (fuzzy match).
    2. Prioritize Region (map city to region logic needed? Or just pass all and let LLM pick logic, BUT prompt says 'Build regional food filter').
    The Prompt says: "Regional foods must be prioritized". "Selection order: regional -> primary all-india -> fallback".
    We should probably return a list of foods that are SAFE (no allergies) and tagged with their region, so the LLM can select.
    """
    if df_food is None or df_food.empty:
        return []

    df = df_food.copy()
    
    # 1. Allergy Exclusion
    normalized_allergies = [a.lower().strip() for a in allergies]
    for allergy in normalized_allergies:
        if not allergy: continue
        # Mask excludes rows where food_name, group, or category contains the allergy string
        mask = (
            df['food_name'].str.contains(allergy, case=False, na=False) | 
            df['category'].str.contains(allergy, case=False, na=False) |
            df['food_group'].str.contains(allergy, case=False, na=False)
        )
        df = df[~mask]

    # Convert to list of dicts for the Schema1 "food_catalog"
    # Schema1 expects: { "food_name": str, "region_tag": str, "nutrients": [str] }
    
    catalog = []
    for _, row in df.iterrows():
        # Construct nutrients list from columns that have values
        # e.g. if protein_g > 5 -> add "protein"
        # Using columns: helps_increase (has tags strings like "iron;folate")
        nutrients = []
        if isinstance(row['helps_increase'], str):
            nutrients = [n.strip() for n in row['helps_increase'].split(';') if n.strip()]
        
        catalog.append({
            "food_name": row['food_name'],
            "region_tag": f"{row['availability_region']} ({row['availability_tier']})",
            "nutrients": nutrients
        })
        
    return catalog
