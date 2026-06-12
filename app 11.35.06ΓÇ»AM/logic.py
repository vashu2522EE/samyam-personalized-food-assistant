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
        # Initialize empty if fail, though app should probably crash
        df_men = pd.DataFrame()
        df_women = pd.DataFrame()
        df_food = pd.DataFrame()

def calculate_metrics(profile):
    """
    Deterministic calculations for BMI, BMR, TDEE, Protein Target.
    """
    weight = profile.weight_kg
    height = profile.height_cm
    age = profile.age
    gender = profile.gender
    activity = profile.activity

    # BMI
    height_m = height / 100.0
    bmi = round(weight / (height_m ** 2), 1)

    # BMR (Mifflin-St Jeor)
    # Male: 10w + 6.25h − 5a + 5
    # Female: 10w + 6.25h − 5a − 161
    bmr = (10 * weight) + (6.25 * height) - (5 * age)
    if gender == "Male":
        bmr += 5
    else:
        bmr -= 161
    
    # Activity Multipliers
    # Low: 1.4–1.6 (Average 1.5)
    # Moderate: 1.7–1.9 (Average 1.8)
    # High: 2.0–2.4 (Average 2.2)
    multipliers = {
        "low": 1.5,
        "moderate": 1.8,
        "high": 2.2
    }
    
    activity_factor = multipliers.get(activity, 1.5)
    tdee = bmr * activity_factor
    
    # Daily Target Range
    # General: [TDEE-10%, TDEE+5%]
    target_low = int(tdee * 0.90)
    target_high = int(tdee * 1.05)
    
    # Protein Target
    # Low: 1.0-1.2, Moderate: 1.2-1.6, High: 1.6-2.2
    # We take the midpoint for calculation display
    protein_factors = {
        "low": (1.0, 1.2),
        "moderate": (1.2, 1.6),
        "high": (1.6, 2.2)
    }
    p_min_f, p_max_f = protein_factors.get(activity, (1.0, 1.2))
    p_min = int(weight * p_min_f)
    p_max = int(weight * p_max_f)
    
    return {
        "bmi": bmi,
        "bmr": int(bmr),
        "tdee": int(tdee),
        "calorie_range_text": f"Target: [{target_low}–{target_high}] kcal/day",
        "protein_target_text": f"Protein: {p_min}–{p_max}g/day"
    }

def get_allowed_biomarkers(gender):
    if gender == "Male":
        return df_men if df_men is not None else pd.DataFrame()
    else:
        return df_women if df_women is not None else pd.DataFrame()

def filter_foods(allergies, region_tier="all-india"):
    """
    Returns filtered food rows based on allergies and preferences.
    Allergies are hard exclusions.
    """
    if df_food is None or df_food.empty:
        return pd.DataFrame()
    
    filtered = df_food.copy()
    
    # Normalize allergies for matching
    normalized_allergies = [a.lower().strip() for a in allergies]
    
    # Hard Exclusions logic
    # We assume the 'category' or 'food_name' might match the allergy
    # Common categories: dairy, egg, fish, nuts, seeds, wheat, soy, etc.
    # Note: The CSV structure needs to be checked for 'category' values.
    # If the user selects "Wheat/Gluten", we filter out things with gluten.
    
    for allergy in normalized_allergies:
        # Simple exclusion: if allergy string is in food_name or category or food_group
        # This is a basic implementation. Ideally, we have a 'allergens' column.
        # Given the CSV columns: food_name, food_group, category.
        
        # Example mapping (expand as needed based on actual content):
        mask = (
            filtered['food_name'].str.contains(allergy, case=False, na=False) | 
            filtered['category'].str.contains(allergy, case=False, na=False) |
            filtered['food_group'].str.contains(allergy, case=False, na=False)
        )
        filtered = filtered[~mask]
        
    return filtered
