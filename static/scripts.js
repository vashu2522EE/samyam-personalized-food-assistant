// Biomarker Configuration (Locked per Rules)
const BIOMARKERS_CONFIG = [
    // --- Food-Responsive ---
    { name: "Hemoglobin", unit: "g/dL", category: "food_responsive" },
    { name: "Ferritin", unit: "ng/mL", category: "food_responsive" },
    { name: "Fasting Glucose", unit: "mg/dL", category: "food_responsive" },
    { name: "HbA1c", unit: "%", category: "food_responsive" },
    { name: "Total Cholesterol", unit: "mg/dL", category: "food_responsive" },
    { name: "LDL Cholesterol", unit: "mg/dL", category: "food_responsive" },
    { name: "HDL Cholesterol", unit: "mg/dL", category: "food_responsive" },
    { name: "Triglycerides", unit: "mg/dL", category: "food_responsive" },
    { name: "Vitamin D (25-OH)", unit: "ng/mL", category: "food_responsive" },
    { name: "Vitamin B12", unit: "pg/mL", category: "food_responsive" },
    { name: "Calcium", unit: "mg/dL", category: "food_responsive" },
    { name: "Magnesium", unit: "mg/dL", category: "food_responsive" },
    { name: "Potassium", unit: "mmol/L", category: "food_responsive" },
    { name: "Sodium", unit: "mmol/L", category: "food_responsive" },
    { name: "Uric Acid", unit: "mg/dL", category: "food_responsive" },

    // --- Lifestyle-Responsive ---
    { name: "RBC Count", unit: "million/µL", category: "lifestyle_responsive" },
    { name: "WBC Count", unit: "cells/µL", category: "lifestyle_responsive" },
    { name: "Platelet Count", unit: "thousand/µL", category: "lifestyle_responsive" },
    { name: "Neutrophils", unit: "%", category: "lifestyle_responsive" },
    { name: "Lymphocytes", unit: "%", category: "lifestyle_responsive" },
    { name: "Monocytes", unit: "%", category: "lifestyle_responsive" },
    { name: "Eosinophils", unit: "%", category: "lifestyle_responsive" },
    { name: "Basophils", unit: "%", category: "lifestyle_responsive" },
    { name: "Creatinine", unit: "mg/dL", category: "lifestyle_responsive" },
    { name: "eGFR", unit: "mL/min/1.73m²", category: "lifestyle_responsive" },
    { name: "ALT (SGPT)", unit: "U/L", category: "lifestyle_responsive" },
    { name: "AST (SGOT)", unit: "U/L", category: "lifestyle_responsive" },
    { name: "TSH", unit: "µIU/mL", category: "lifestyle_responsive" },
    { name: "Free T4", unit: "ng/dL", category: "lifestyle_responsive" },
    { name: "Free T3", unit: "pg/mL", category: "lifestyle_responsive" }
];

document.addEventListener("DOMContentLoaded", () => {
    populateBiomarkers();
});

function openProfileModal() {
    document.getElementById('landing-page').style.display = 'none';
    document.getElementById('profile-modal').style.display = 'flex';
}

function openBiomarkerModal() {
    // Basic validation
    const name = document.getElementById('name').value;
    const age = document.getElementById('age').value;
    if (!name || !age) {
        alert("Please fill in basic details.");
        return;
    }

    document.getElementById('profile-modal').style.display = 'none';
    document.getElementById('biomarker-modal').style.display = 'flex';
}

function populateBiomarkers() {
    const container = document.getElementById('biomarker-container');
    container.innerHTML = '';

    BIOMARKERS_CONFIG.forEach(b => {
        const row = document.createElement('div');
        row.className = 'biomarker-row';
        // Styling matches "Locked" requirements: Readonly inputs, greyed out appearance for strictness
        row.innerHTML = `
            <input type="text" class="bm-name" value="${b.name}" readonly tabindex="-1" 
                   style="background: transparent; border: none; font-weight: 500; color: #444; width: 40%;">
            <input type="number" class="bm-value" placeholder="-" step="any">
            <input type="text" class="bm-unit" value="${b.unit}" readonly tabindex="-1" 
                   style="background: transparent; border: none; color: #888; width: 30%; font-size: 0.9em;">
            
            <!-- Hidden Fields for Logic -->
            <input type="hidden" class="bm-category" value="${b.category}">
        `;
        // Flex layout for the row handled by CSS usually, but ensuring structure here
        row.style.display = 'flex';
        row.style.alignItems = 'center';
        row.style.justifyContent = 'space-between';
        row.style.padding = '0.5rem 0';
        row.style.borderBottom = '1px solid #eee';

        container.appendChild(row);
    });
}

async function submitAnalysis() {
    const btn = document.querySelector('#biomarker-modal .cta-button:last-child');
    const originalText = btn.innerText;
    btn.innerText = "Analyzing...";
    btn.disabled = true;

    // Collect Profile
    const profile = {
        name: document.getElementById('name').value,
        age: parseInt(document.getElementById('age').value),
        gender: document.getElementById('gender').value,
        height_cm: parseFloat(document.getElementById('height_cm').value),
        weight_kg: parseFloat(document.getElementById('weight_kg').value),
        activity_level: document.getElementById('activity').value,
        location: {
            city: document.getElementById('city').value,
            region: "India",
            country: "India"
        }
    };

    const allergies = document.getElementById('allergies').value.split(',').map(s => s.trim()).filter(Boolean);

    // Collect Biomarkers
    const rows = document.querySelectorAll('.biomarker-row');
    const biomarkers = [];
    rows.forEach(row => {
        const name = row.querySelector('.bm-name').value;
        const val = row.querySelector('.bm-value').value;
        const unit = row.querySelector('.bm-unit').value;
        const cat = row.querySelector('.bm-category').value;

        if (name && val && val.trim() !== "") {
            biomarkers.push({
                name: name,
                value: parseFloat(val),
                unit: unit,
                category: cat
            });
        }
    });

    const payload = {
        profile: profile,
        biomarkers: biomarkers, // Passes category too, but backend might re-validate
        allergies: allergies
    };

    try {
        const response = await fetch('/analyze_complete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) throw new Error("Analysis failed");

        const result = await response.json();

        displayResults(result);

        document.getElementById('biomarker-modal').style.display = 'none';
        document.getElementById('results-page').style.display = 'block';

    } catch (e) {
        console.error(e);
        // Explicit Visible Error State
        const resultsPage = document.getElementById('results-page');
        const biomarkerModal = document.getElementById('biomarker-modal');

        // Show error over the screen
        const errorOverlay = document.createElement('div');
        errorOverlay.id = 'error-overlay';
        errorOverlay.style.cssText = "position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.8); z-index:1000; display:flex; justify-content:center; align-items:center; color:white; font-family:var(--font-body);";
        errorOverlay.innerHTML = `
            <div style="background:#fff; color:#333; padding:2rem; border-radius:20px; text-align:center; max-width:400px;">
                <h2 style="color:red; font-family:var(--font-heading);">Generation Failed</h2>
                <p>We couldn't connect to Sāmyam's reasoning engine. Please check your connection and try again.</p>
                <button onclick="this.parentElement.parentElement.remove()" class="cta-button" style="margin-top:1rem; padding:0.5rem 2rem;">Retry</button>
            </div>
        `;
        document.body.appendChild(errorOverlay);

        btn.innerText = originalText;
        btn.disabled = false;
    }
}

function displayResults(data) {
    const eatList = document.getElementById('eat-list');
    const avoidList = document.getElementById('avoid-list');

    const hasFoodRecs = (data.consider_eating && data.consider_eating.length > 0) ||
        (data.avoid_eating && data.avoid_eating.length > 0);

    if (!hasFoodRecs) {
        // Guardrail Message
        const message = `
            <div style="grid-column: 1 / -1; text-align: center; color: #555; padding: 2rem; background: #fafafa; border-radius: 10px;">
                <em>"Based on the available data, no specific food recommendations are needed at this time. Supportive lifestyle habits may help maintain balance."</em>
            </div>
        `;
        eatList.parentElement.parentElement.innerHTML = message;
    } else {
        // Normal List Display
        eatList.innerHTML = data.consider_eating.map(item => `
            <div class="item">
                <span class="item-name">${item.food}</span>
                <span class="item-meta">${item.reason} • ${item.weekly_amount}</span>
            </div>
        `).join('');

        if (data.avoid_eating && data.avoid_eating.length > 0) {
            avoidList.innerHTML = data.avoid_eating.map(item => `
                <div class="item">
                    <span class="item-name">${item.food}</span>
                    <span class="item-meta">${item.reason}</span>
                </div>
            `).join('');
        } else {
            avoidList.innerHTML = '<div class="item"><span class="item-name">None</span></div>';
        }
    }

    // Guidance
    const guidanceDiv = document.getElementById('suggestion-content');
    guidanceDiv.innerHTML = data.guidance_notes.map((g, i) => `
        <p>${i + 1}. ${g.text}</p>
    `).join('');

    // Targets
    const cal = data.daily_targets.calories_kcal_range || data.daily_targets.calorie_range_kcal;
    const water = data.daily_targets.water_liters_range || data.daily_targets.water_range_liters;

    const targetDiv = document.getElementById('targets-display');
    if (cal && water) {
        targetDiv.innerHTML = `
            Target: ${cal.min}–${cal.max} kcal/day | Water: ${water.min}–${water.max} L/day
        `;
    }
}

function downloadResults() {
    if (!document.getElementById('consent-check').checked) {
        alert("Please agree to the wellness disclaimer.");
        return;
    }

    const buttons = document.querySelectorAll('button');
    buttons.forEach(b => b.style.display = 'none');

    html2canvas(document.getElementById('results-page')).then(canvas => {
        const link = document.createElement('a');
        link.download = 'Samyam_Wellness_Plan.png';
        link.href = canvas.toDataURL();
        link.click();

        buttons.forEach(b => b.style.display = 'block');
    });
}
