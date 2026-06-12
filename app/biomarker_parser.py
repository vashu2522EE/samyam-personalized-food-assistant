# filename: app/biomarker_parser.py
import re
from app.data_manager import data_manager
from app.models import BiomarkerResult

# Synonyms → canonical CSV keys
SYNONYMS = {
    "hba1c": "HbA1c",
    "hemoglobin a1c": "HbA1c",
    "glucose fasting": "Fasting Glucose",
    "fasting blood sugar": "Fasting Glucose",
    "fbs": "Fasting Glucose",
    "random blood sugar": "Fasting Glucose",   # treat random as glucose signal
    "blood sugar (random)": "Fasting Glucose",
    "rbs": "Fasting Glucose",
    "total cholesterol": "Total Cholesterol",
    "cholesterol total": "Total Cholesterol",
    "hdl cholesterol": "HDL-C",
    "ldl cholesterol": "LDL-C",
    "triglycerides": "Triglycerides",
    "thyroid stimulating hormone": "TSH",
    "tsh": "TSH",
    "vitamin d": "Vitamin D (25-OH)",
    "25-oh vitamin d": "Vitamin D (25-OH)",
    "vitamin b12": "Vitamin B12",
    "ferritin": "Ferritin",
    "serum iron": "Serum Iron",
    "iron": "Serum Iron",
    "hemoglobin": "Hemoglobin",
    "haemoglobin": "Hemoglobin",
    "r.b.c. count": "RBC Count",
    "rbc": "RBC Count",
    "packed cell volume": "Hematocrit",
    "pcv": "Hematocrit",
    "total wbc count": "WBC Count",
    "wbc": "WBC Count",
    "platelet count": "Platelets",
    "transferrin saturation": "Transferrin Saturation (TSAT)",
    "tsat": "Transferrin Saturation (TSAT)",
    "folate": "Folate",
    "folic acid": "Folate",
    "vitamin a": "Vitamin A",
    "retinol": "Vitamin A",
    "vitamin e": "Vitamin E",
    "alpha-tocopherol": "Vitamin E",
    "vitamin k": "Vitamin K",
    "fasting insulin": "Fasting Insulin",
    "homa-ir": "HOMA-IR",
    "apob": "ApoB",
    "apolipoprotein b": "ApoB",
    "hscrp": "hsCRP",
    "c-reactive protein": "hsCRP",
    "c - reactive protein": "hsCRP",
    "crp": "hsCRP",
    "uric acid": "Uric Acid",
    "alt": "ALT",
    "sgpt (alt)": "ALT",
    "sgpt": "ALT",
    "ast": "AST",
    "sgot": "AST",
    "ggt": "GGT",
    "omega-3 index": "Omega-3 Index",
    "homocysteine": "Homocysteine",
    "creatinine": "Creatinine",
    "egfr": "eGFR",
    "testosterone total": "Testosterone Total",
    "testosterone free": "Testosterone Free",
    "estradiol": "Estradiol (E2)",
    "shbg": "SHBG",
    "dhea-s": "DHEA-S",
    "cortisol am": "Cortisol AM",
    "free t3": "Free T3",
    "free t4": "Free T4",
    "reverse t3": "Reverse T3",
    "lp(a)": "Lp(a)",
    "lipoprotein(a)": "Lp(a)",
}

def clean_text(text: str) -> str:
    return text or ""

def parse_value(line: str) -> float | None:
    # Find first numeric token (supports decimals)
    matches = re.findall(r"[-+]?\d*\.\d+|\d+", line)
    for m in matches:
        try:
            return float(m)
        except:
            continue
    return None

def analyze_value(value: float, ref: dict) -> str:
    # Status: Low / Optimal / High / Unsafe / Normal
    try:
        safety = ref.get('safety_upper_limit')
        if safety not in (None, "", "NaN"):
            s = float(safety)
            if s > 0 and value > s:
                return "Unsafe"
    except:
        pass

    # Lab range
    try:
        lab_low = float(ref['lab_normal_low']) if ref.get('lab_normal_low') not in (None, "", "NaN") else None
        lab_high = float(ref['lab_normal_high']) if ref.get('lab_normal_high') not in (None, "", "NaN") else None
    except:
        lab_low, lab_high = None, None

    # Optimal range
    try:
        opt_low = float(ref['optimal_low']) if ref.get('optimal_low') not in (None, "", "NaN") else lab_low
        opt_high = float(ref['optimal_high']) if ref.get('optimal_high') not in (None, "", "NaN") else lab_high
    except:
        opt_low, opt_high = lab_low, lab_high

    if lab_low is not None and value < lab_low:
        return "Low"
    if lab_high is not None and value > lab_high:
        return "High"
    if opt_low is not None and opt_high is not None and opt_low <= value <= opt_high:
        return "Optimal"
    return "Normal"

def _canonical_from_line(line_lower: str) -> str | None:
    # Try synonyms
    for syn, canonical in SYNONYMS.items():
        if syn in line_lower:
            return canonical
    # Try direct match to dataset keys
    for key in data_manager.men_df['biomarker'].tolist():
        if key.lower() in line_lower:
            return key
    for key in data_manager.women_df['biomarker'].tolist():
        if key.lower() in line_lower:
            return key
    return None

def parse_biomarkers(text: str, gender: str) -> list[BiomarkerResult]:
    if not text:
        return []

    lines = clean_text(text).splitlines()
    results: list[BiomarkerResult] = []
    seen: set[str] = set()

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        ll = line.lower()

        canonical = _canonical_from_line(ll)
        if not canonical:
            continue
        if canonical in seen:
            # Already captured; skip duplicates
            continue

        # Remove name hints to avoid number confusion, then parse value
        line_for_value = ll.replace(canonical.lower(), "")
        # Also remove common label tokens like "result", "units", "reference range", ":" etc.
        line_for_value = re.sub(r"(tests?|results?|units?|reference range|ref\. range|:|\%|mg/dl|u/l|iu/l|pg|fl|cumm|/cmm|/cumm)", " ", line_for_value, flags=re.IGNORECASE)

        val = parse_value(line_for_value)
        # If still None, try original line
        if val is None:
            val = parse_value(ll)
        if val is None:
            continue

        ref = data_manager.get_reference_range(gender, canonical)
        status = "Unknown"
        flagged = False
        if ref:
            status = analyze_value(val, ref)
            # Medical intervention flag
            try:
                med_flag = str(ref.get("medical_intervention_flag", "")).strip().lower() == "yes"
            except:
                med_flag = False
            if status == "Unsafe" or (med_flag and status in ["Low", "High"]):
                flagged = True

        results.append(BiomarkerResult(
            name=canonical,
            value=val,
            units="",  # units parsing is non-trivial; keep empty for now
            status=status,
            flagged=flagged
        ))
        seen.add(canonical)

    return results
