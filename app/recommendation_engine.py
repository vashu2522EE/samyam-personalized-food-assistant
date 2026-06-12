# filename: app/recommendation_engine.py
import os
import json
from google import genai
from app.data_manager import data_manager
from app.models import UserProfile, BiomarkerResult, RecommendationResponse, FoodItem, ResultsMetadata

class RecommendationEngine:
    def __init__(self):
        self.dm = data_manager

    def calculate_metrics(self, profile: UserProfile):
        h_m = profile.height_cm / 100.0
        bmi = round(profile.weight_kg / (h_m ** 2), 1)

        w = profile.weight_kg
        h = profile.height_cm
        a = profile.age

        # Mifflin–St Jeor
        if profile.gender.strip().lower().startswith("m"):
            bmr = (10 * w) + (6.25 * h) - (5 * a) + 5
        else:
            bmr = (10 * w) + (6.25 * h) - (5 * a) - 161

        act = profile.activity_level.strip().lower()
        if act == "low":
            factor_min, factor_max = 1.4, 1.6
            prot_min, prot_max = 1.0, 1.2
        elif act == "moderate":
            factor_min, factor_max = 1.7, 1.9
            prot_min, prot_max = 1.2, 1.6
        else:  # high
            factor_min, factor_max = 2.0, 2.4
            prot_min, prot_max = 1.6, 2.2

        tdee_min = bmr * factor_min
        tdee_max = bmr * factor_max
        tdee_avg = (tdee_min + tdee_max) / 2

        # Display: Target [TDEE-10%, TDEE+5%] (Athletes −5% to +5%)
        target_min = int(tdee_avg * (0.95 if act == "high" else 0.90))
        target_max = int(tdee_avg * 1.05)

        p_min = int(w * prot_min)
        p_max = int(w * prot_max)

        return {
            "bmi": bmi,
            "bmr": int(bmr),
            "calorie_text": f"Target: [{target_min}–{target_max}] kcal/day",
            "protein_text": f"Aim for {p_min}–{p_max}g protein/day",
        }

    def get_duration_info(self, biomarker_name: str):
        b = biomarker_name.lower()
        if any(x in b for x in ["hemoglobin", "ferritin", "iron", "tsat"]):
            return "↑Ferritin/Hb in 6–12 w"
        if any(x in b for x in ["glucose", "hba1c", "insulin", "homa"]):
            return "↓Glucose/HbA1c in 8–12 w"
        if any(x in b for x in ["cholesterol", "ldl", "apob", "triglycerides", "lipids"]):
            return "↓LDL/TG/ApoB in 8–16 w"
        if "omega-3" in b or "omega" in b:
            return "↑Omega-3 Index in 4–8 w"
        if "vitamin d" in b:
            return "↑Vit D in 8–12 w"
        if "homocysteine" in b:
            return "↓Homocysteine in 4–8 w"
        if "crp" in b:
            return "↓CRP in 8–12 w"
        if "alt" in b or "ast" in b or "ggt" in b:
            return "↓Liver enzymes in 8–12 w"
        return "Improvement in 8–12 weeks"

    def get_weekly_amount(self, category: str, food_name: str):
        cat = (category or "").lower()
        name = (food_name or "").lower()

        if "spinach" in name or "fenugreek" in name or "drumstick" in name:
            return "5–7 servings/week (~75–100g cooked)"
        if "vegetable" in cat:
            return "Daily (1–2 cups)"
        if "fruit" in cat:
            if "amla" in name or "guava" in name or "orange" in name or "citrus" in name:
                return "7 fruits/week (Daily)"
            return "5–7 fruits/week"
        if "dal" in cat or "legume" in cat or "beans" in cat:
            return "10–14 servings/week"
        if "fish" in cat:
            return "2–3 servings/week (~100–150g)"
        if "nut" in cat or "seed" in cat:
            if "walnut" in name or "flax" in name or "chia" in name or "perilla" in name:
                return "5–7 handfuls/week (~20–30g)"
            return "7 handfuls/week"
        if "grain" in cat or "millet" in cat:
            return "6–10 servings/week (replace refined most days)"
        if "dairy" in cat:
            return "Daily (if tolerated)"
        if "spice" in cat:
            if "turmeric" in name or "garlic" in name or "ginger" in name:
                return "Use daily in cooking"
            return "Use regularly"
        if "supplement" in cat:
            if "moringa" in name:
                return "3–7 servings/week (~10–15g)"
            if "cod liver oil" in name:
                return "1 tsp/day (if advised)"
            return "As directed"
        return "Regularly"

    def _region_tag(self, location: str, availability_region: str, availability_tier: str) -> tuple[str, int]:
        loc = (location or "").lower()
        region = (availability_region or "").lower()
        tier = (availability_tier or "").lower()

        is_regional = False
        # Simple cluster mapping
        if "northeast" in region and any(k in loc for k in ["sikkim", "assam", "manipur", "mizoram", "tripura", "meghalaya"]):
            is_regional = True
        if "south" in region and any(k in loc for k in ["chennai", "bangalore", "bengaluru", "kerala", "kochi", "hyderabad"]):
            is_regional = True
        if "east" in region and any(k in loc for k in ["kolkata", "howrah", "odisha", "bhubaneswar", "ranchi"]):
            is_regional = True
        if "west" in region and any(k in loc for k in ["mumbai", "pune", "gujarat", "surat", "rajkot"]):
            is_regional = True
        if "north" in region and any(k in loc for k in ["delhi", "punjab", "haryana"]):
            is_regional = True
        if "coastal" in region and any(k in loc for k in ["mumbai", "goa", "chennai", "kochi", "kolkata", "visakhapatnam"]):
            is_regional = True

        if is_regional:
            return "regional", 100
        if region == "all-india" or tier == "primary":
            return "all-india", 50
        return "fallback", 0

    def generate(self, profile: UserProfile, biomarkers: list[BiomarkerResult]) -> RecommendationResponse:
        foods = self.dm.get_all_foods().copy()

        # 1) Allergies exclusion (category-aware)
        exclude_idx = []
        allergens = [a.lower().strip() for a in (profile.allergies or [])]

        for idx, row in foods.iterrows():
            name = str(row["food_name"]).lower()
            group = str(row["food_group"]).lower()
            cat = str(row["category"]).lower()

            for alg in allergens:
                if alg in name:
                    exclude_idx.append(idx)
                    break
                if alg in ["milk/dairy", "dairy", "milk"] and group == "dairy":
                    exclude_idx.append(idx); break
                if alg == "egg" and "egg" in name:
                    exclude_idx.append(idx); break
                if alg in ["nut", "tree nuts", "tree nut"] and group == "nut":
                    exclude_idx.append(idx); break
                if alg == "soy" and ("soy" in name or "tofu" in name or "soya" in name):
                    exclude_idx.append(idx); break
                if alg == "sesame" and "sesame" in name:
                    exclude_idx.append(idx); break
                if alg == "mustard" and "mustard" in name:
                    exclude_idx.append(idx); break
                if alg in ["wheat", "gluten", "wheat/gluten"] and any(k in name for k in ["wheat", "semolina", "wheat flour"]):
                    exclude_idx.append(idx); break
                if alg == "fish" and group == "fish":
                    exclude_idx.append(idx); break
                if alg in ["garlic/onion", "allium"] and ("garlic" in name or "onion" in name):
                    exclude_idx.append(idx); break

        foods = foods.drop(exclude_idx)

        # 2) Needs derived from biomarkers (partial data allowed)
        increase_needs = [b.name for b in biomarkers if b.status == "Low"]
        decrease_needs = [b.name for b in biomarkers if b.status in ["High", "Unsafe"]]

        # If nothing provided, still recommend general wellness foods
        has_specific_needs = len(increase_needs) > 0 or len(decrease_needs) > 0

        # 3) Score foods: region-first + match strength + importance_score
        scored = []
        for idx, row in foods.iterrows():
            base = float(row.get("importance_score") or 0.0)

            region_tag, region_bonus = self._region_tag(profile.location, row.get("availability_region"), row.get("availability_tier"))
            score = base + region_bonus

            inc = str(row.get("helps_increase") or "").lower()
            dec = str(row.get("helps_decrease") or "").lower()

            reasons = []
            matched_bio = None

            # Increase goals
            for bio in increase_needs:
                bkey = bio.lower()
                terms = [bkey]
                if "hemoglobin" in bkey or "ferritin" in bkey or "iron" in bkey or "tsat" in bkey:
                    terms.extend(["iron", "b12", "folate", "hemoglobin"])
                if "vitamin d" in bkey:
                    terms.extend(["vitd", "omega3"])
                if "omega" in bkey:
                    terms.extend(["omega3"])
                for t in terms:
                    if t in inc:
                        score += 6
                        reasons.append(t)
                        matched_bio = bio
                        break

            # Decrease goals
            for bio in decrease_needs:
                bkey = bio.lower()
                terms = [bkey]
                if any(k in bkey for k in ["glucose", "hba1c", "insulin", "homa"]):
                    terms.extend(["blood_sugar", "fiber", "low_gi"])
                if any(k in bkey for k in ["cholesterol", "ldl", "apob", "triglycerides"]):
                    terms.extend(["ldl_control", "omega3", "fiber", "hdl", "heart_health"])
                if "crp" in bkey:
                    terms.extend(["anti_inflammatory", "antioxidants", "vitc"])
                if any(k in bkey for k in ["alt", "ast", "ggt"]):
                    terms.extend(["anti_inflammatory"])
                for t in terms:
                    if t in dec:
                        score += 6
                        reasons.append(t)
                        matched_bio = bio
                        break
                    if t in inc:
                        score += 3
                        reasons.append(t)
                        matched_bio = bio

            # General wellness bias if no biomarker needs
            if not has_specific_needs and ("general" in inc or "energy" in inc or "fiber" in inc):
                score += 1
                reasons.append("General Wellness")

            duration_text = self.get_duration_info(matched_bio or "")
            scored.append({
                "row": row,
                "score": score,
                "reasons": list(set(reasons))[:3],
                "duration": duration_text,
                "region": region_tag
            })

        scored.sort(key=lambda x: x["score"], reverse=True)

        # 4) Build consider list with formatted lines and amounts/week + duration
        consider: list[FoodItem] = []
        seen = set()
        for item in scored:
            name = str(item["row"]["food_name"])
            if name in seen:
                continue
            seen.add(name)

            amount = self.get_weekly_amount(str(item["row"]["category"]), name)
            reason_str = "; ".join(item["reasons"]) if item["reasons"] else "Wellness"
            fmt = f"{name} — {reason_str} — {amount} — {item['duration']} — {item['region']}"

            consider.append(FoodItem(
                name=name,
                formatted_text=fmt,
                category=str(item["row"]["category"]),
                avoid=False
            ))
            if len(consider) >= 15:
                break

        # 5) Avoid list based on needs_down
        avoid: list[FoodItem] = []
        needs_down_keys = [n.lower() for n in decrease_needs]
        if any(k in needs_down_keys for k in ["fasting glucose", "hba1c", "fasting insulin", "homa-ir"]):
            avoid.append(FoodItem(
                name="Refined white rice",
                formatted_text="Refined white rice — blood_sugar — ≤2 servings/week — ↓Glucose/HbA1c in 8–12 w",
                category="Grain",
                avoid=True
            ))
            avoid.append(FoodItem(
                name="Sugary snacks & sweetened drinks",
                formatted_text="Sugary snacks & sweetened drinks — blood_sugar — limit to rare occasions — ↓Glucose/HbA1c in 8–12 w",
                category="Sugar",
                avoid=True
            ))
        if any(k in needs_down_keys for k in ["ldl-c", "triglycerides", "apob", "total cholesterol"]):
            avoid.append(FoodItem(
                name="Deep-fried/trans-fat snacks",
                formatted_text="Deep-fried/trans-fat snacks — LDL — avoid most days — ↓LDL/ApoB in 8–16 w",
                category="Fat",
                avoid=True
            ))
            avoid.append(FoodItem(
                name="Excess ghee/butter",
                formatted_text="Excess ghee/butter — LDL — ≤2 tsp/day — ↓LDL/ApoB in 8–16 w",
                category="Fat",
                avoid=True
            ))

        # 6) Meta (calorie/protein)
        metrics = self.calculate_metrics(profile)

        weekly_summary = [
            "Leafy greens 5–7 servings/week",
            "Legumes/dal 10–14 servings/week",
            "Omega-3 fish 2–3 servings/week (if non-allergic)",
            "Nuts/seeds 7–14 handfuls/week",
            "Whole grains/millets replace refined most days",
            "Vitamin C fruits daily"
        ]

        system_prompt = "You are Sāmyam, an evidence-informed food guidance assistant. Your task is to finalize the user's wellness plan. Format the response strictly according to the provided JSON schema."
        
        user_prompt = f"""
PROFILE:
Name: {profile.name}, Age: {profile.age}, Gender: {profile.gender}, Location: {profile.location}
Allergies: {', '.join(profile.allergies)}

BIOMARKERS (Out of Range):
Increase Needs: {increase_needs}
Decrease Needs: {decrease_needs}

PRE-CALCULATED SUGGESTIONS (Use these as a strong baseline):
Consider Eating:
{[f.formatted_text for f in consider]}

Consider Avoiding:
{[f.formatted_text for f in avoid]}

METRICS TO INCLUDE IN 'meta':
calorie_range: {metrics['calorie_text']}
protein_target: {metrics['protein_text']}
bmi: {metrics['bmi']}
bmr: {metrics['bmr']}

Based on the profile and biomarker needs, refine the 'foods_to_eat' and 'foods_to_avoid' lists to make them highly personalized, actionable, and culturally relevant (specifically focusing on Indian dietary habits). 
For each FoodItem, please clearly specify:
- name
- category
- amount (Instead of measurements, give a highly practical, everyday tip! Example: "Toss a handful into your morning dal" or "Swap your evening snack for this")
- reason (A simple, human-readable reason why this helps their specific biomarker needs without sounding like a doctor)
- avoid (true or false)

Include 5-7 generalized points in 'weekly_plan'. The 'disclaimer' should be: "Guidance for wellness only; not a replacement for medical care."
"""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return RecommendationResponse(
                foods_to_eat=consider,
                foods_to_avoid=avoid,
                weekly_plan=weekly_summary,
                meta=ResultsMetadata(
                    calorie_range=metrics["calorie_text"],
                    protein_target=metrics["protein_text"],
                    bmi=metrics["bmi"],
                    bmr=metrics["bmr"]
                ),
                disclaimer="Guidance for wellness only; not a replacement for medical care."
            )
            
        try:
            client = genai.Client(api_key=api_key)
            from google.genai import types
            
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[
                    types.Content(role="user", parts=[types.Part.from_text(text=system_prompt + "\n\n" + user_prompt)])
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=RecommendationResponse,
                    temperature=0.3
                ),
            )
            data = json.loads(response.text)
            return RecommendationResponse(**data)
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return RecommendationResponse(
                foods_to_eat=consider,
                foods_to_avoid=avoid,
                weekly_plan=weekly_summary,
                meta=ResultsMetadata(
                    calorie_range=metrics["calorie_text"],
                    protein_target=metrics["protein_text"],
                    bmi=metrics["bmi"],
                    bmr=metrics["bmr"]
                ),
                disclaimer="Guidance for wellness only; not a replacement for medical care."
            )

engine = RecommendationEngine()
