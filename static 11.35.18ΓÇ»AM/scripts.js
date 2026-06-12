// State
let profileData = {};
let biomarkers = [];

// Navigation
function showInputModal() {
    document.getElementById('landing-page').style.display = 'none';
    document.getElementById('input-modal').style.display = 'flex';
}

async function processInput() {
    // Validate form
    const form = document.querySelector('#profile-form');
    if (!form.checkValidity()) {
        form.reportValidity();
        return;
    }

    // Capture Profile
    profileData = {
        name: document.getElementById('name').value,
        age: parseInt(document.getElementById('age').value),
        gender: document.getElementById('gender').value,
        height_cm: parseFloat(document.getElementById('height').value),
        weight_kg: parseFloat(document.getElementById('weight').value),
        activity: document.getElementById('activity').value,
        city_district: document.getElementById('city').value,
        allergies: document.getElementById('allergies').value.split(',').map(s => s.trim()).filter(Boolean)
    };

    // Handle File Upload
    const fileInput = document.getElementById('report-upload');
    if (fileInput.files.length > 0) {
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        
        try {
            const res = await fetch('/extract', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            // Merge extracted biomarkers (mock logic in backend)
            if (data.biomarkers) {
                biomarkers = data.biomarkers;
            }
        } catch (e) {
            console.error("Extraction failed", e);
            alert("Could not extract data from PDF. Please enter manually.");
        }
    }

    // Default biomarkers if empty for testing
    if (biomarkers.length === 0) {
        // Add one empty row or some defaults
        biomarkers.push({ name: "Hemoglobin", value: 0, unit: "gm%" });
    }

    renderBiomarkerTable();

    document.getElementById('input-modal').style.display = 'none';
    document.getElementById('recheck-screen').style.display = 'block';
}

function renderBiomarkerTable() {
    const tbody = document.getElementById('biomarker-list');
    tbody.innerHTML = '';
    
    biomarkers.forEach((b, index) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><input type="text" value="${b.name}" onchange="updateBiomarker(${index}, 'name', this.value)"></td>
            <td><input type="number" step="0.1" value="${b.value}" onchange="updateBiomarker(${index}, 'value', this.value)"></td>
            <td><input type="text" value="${b.unit}" onchange="updateBiomarker(${index}, 'unit', this.value)"></td>
            <td><button onclick="removeBiomarkerRow(${index})" style="background:none;border:none;color:red;cursor:pointer;">&times;</button></td>
        `;
        tbody.appendChild(tr);
    });
}

function updateBiomarker(index, field, value) {
    if (field === 'value') value = parseFloat(value);
    biomarkers[index][field] = value;
}

function addBiomarkerRow() {
    biomarkers.push({ name: "", value: 0, unit: "" });
    renderBiomarkerTable();
}

function removeBiomarkerRow(index) {
    biomarkers.splice(index, 1);
    renderBiomarkerTable();
}

async function submitAnalysis() {
    document.getElementById('recheck-screen').style.display = 'none';
    // Show loading state if desired
    
    const payload = {
        profile: profileData,
        biomarkers: biomarkers.filter(b => b.name && b.value > 0)
    };

    try {
        const res = await fetch('/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (!res.ok) throw new Error("Analysis failed");
        
        const result = await res.json();
        renderResults(result);
        
        document.getElementById('results-page').style.display = 'block';
    } catch (e) {
        console.error(e);
        alert("Something went wrong. Please try again.");
        document.getElementById('recheck-screen').style.display = 'block';
    }
}

function renderResults(data) {
    document.getElementById('calories-display').innerText = data.calorie_range_per_day;
    if (data.protein_target_text) {
        document.getElementById('protein-display').innerText = data.protein_target_text;
    }

    const eatList = document.getElementById('eat-list');
    eatList.innerHTML = data.eat.map(item => `
        <div class="eat-item">
            <strong>${item.food}</strong> <br>
            <span style="font-size:0.9em;">${item.amount_per_week}</span> <br>
            <span style="font-size:0.85em; color:green;">${item.duration_12w}</span>
            <div class="tags">${item.tags.join(', ')}</div>
        </div>
    `).join('');

    const avoidList = document.getElementById('avoid-list');
    avoidList.innerHTML = data.avoid.map(item => `
        <div class="avoid-item">
            <strong>${item.food}</strong> <br>
            <span style="font-size:0.9em;">Limit: ${item.amount_limit}</span> <br>
            <span style="font-size:0.85em; color:red;">${item.duration_12w}</span>
            <div class="tags">${item.tags.join(', ')}</div>
        </div>
    `).join('');

    const notesList = document.getElementById('notes-list');
    notesList.innerHTML = data.notes.map(n => `<li>${n}</li>`).join('');
    
    document.getElementById('duration-display').innerText = `Estimated Duration: ${data.estimated_duration_weeks} weeks`;
}

function exportResults() {
    const element = document.getElementById('results-page');
    html2canvas(element).then(canvas => {
        const link = document.createElement('a');
        link.download = `Samyam_Plan_${new Date().toISOString().slice(0,10)}.png`;
        link.href = canvas.toDataURL();
        link.click();
    });
}
