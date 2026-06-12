# Sāmyam (साम्यम्) 🌿

**Sāmyam** is a high-performance wellness navigation system that translates clinical medical reports into personalized, actionable nutritional guidance. By combining deterministic physiological calculations with advanced AI reasoning, Sāmyam bridge the gap between lab results and the dinner table.

---

## ✨ Features

- **Clinical-to-Culinary Logic**: Automatically maps biomarkers (Hemoglobin, Glucose, LDL, etc.) to specific food recommendations.
- **Deterministic Accuracy**: BMI, BMR, TDEE, and hydration targets are calculated using the gold-standard **Mifflin-St Jeor equation**, ensuring the AI only handles reasoning, not math.
- **OpenAI Structured Outputs**: Uses specialized strict schema enforcement to guarantee the reliability of AI suggestions.
- **Regional Prioritization**: Suggests foods based on the user's city and region, prioritizing local availability.
- **Premium Compact UI**: A sleek, beige-themed interface designed for speed and clarity, featuring custom typography (*Britney* & *Bonny*).
- **Safety First**: Implements strict guardrails to prevent medical advice and prioritize "food-responsive" biomarkers for nutritional changes.

---

## 🛠️ Tech Stack

### **Backend**
- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python 3.13)
- **Validation**: [Pydantic v2](https://docs.pydantic.dev/)
- **Data Engine**: [Pandas](https://pandas.pydata.org/)
- **API Environment**: Dotenv via `api.env`

### **AI Reasoning**
- **Engine**: OpenAI `gpt-4o-mini`
- **Protocol**: OpenAI Structured Outputs (Strict JSON Mode)

### **Frontend**
- **Logic**: Vanilla JavaScript (ES6)
- **Styling**: Modern CSS3 (Custom Design System)
- **Export**: `html2canvas` for PNG report generation

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10+ installed on your system.
- An OpenAI API Key.

### 2. Installation
Clone the repository and install the dependencies:
```bash
pip install -r requirements.txt
```

### 3. Configuration
Create a file named `api.env` in the root directory and add your OpenAI key:
```env
OPENAI_API_KEY=your_key_here
```

### 4. Running the Application
Use the following command to start the server:
```bash
# Clear any existing processes and start the FastAPI server
lsof -t -i:8000 | xargs kill -9 && python3 -m app.main
```
The application will be available at **[http://localhost:8000](http://localhost:8000)**.

---

## 📂 Project Structure

- `app/`: FastAPI application logic, Pydantic models, and AI processing.
- `static/`: Frontend assets (HTML, CSS, JS).
- `food_clean.csv`: The knowledge base for food-biomarker mapping.
- `men_clean.csv` / `women_clean.csv`: Gender-specific biomarker reference ranges.
- `schema1.json` / `schema2.json`: Formal definitions for data exchange with AI.

---

## ⚖️ Disclaimer
Sāmyam is intended for **wellness guidance only**. It does not provide medical diagnoses, treatments, or prescriptions. Always consult with a qualified healthcare professional for medical advice.

---
*Created with care for holistic recovery and mindful nourishment.*
