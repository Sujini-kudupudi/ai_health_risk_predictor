# HealthAI — AI Health Risk Predictor

> Early health risk detection powered by machine learning.

![Version](https://img.shields.io/badge/version-1.0.0-cyan)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Flask](https://img.shields.io/badge/flask-3.0-green)
![License](https://img.shields.io/badge/license-MIT-purple)

---

## Project Structure

```
healthai/
├── frontend/
│   ├── index.html          # Main HTML page (all 7 sections)
│   ├── css/
│   │   └── style.css       # Full responsive stylesheet
│   └── js/
│       └── main.js         # Frontend logic + API calls
│
├── backend/
│   ├── app.py              # Flask REST API
│   ├── model.py            # ML prediction engine
│   ├── train_model.py      # Model training script
│   ├── requirements.txt    # Python dependencies
│   └── database/           # SQLite DB (auto-created)
│
└── README.md
```

---

## Quick Start

### 1. Frontend Only (No Backend Needed)
The frontend works standalone with local JS prediction.

```bash
# Just open in browser:
open frontend/index.html
```

### 2. Full Stack (Frontend + Backend)

#### Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# (Optional) Train the ML model
python train_model.py

# Start the API server
python app.py
```

API runs at: `http://localhost:5000`

#### Open Frontend

```bash
# Open in browser (from project root)
open frontend/index.html
```

The frontend automatically connects to `http://localhost:5000/api`.
If the backend is offline, it falls back to local JS prediction silently.

---

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/` | API info |
| GET | `/api/health` | Health check |
| POST | `/api/predict` | Submit health data, get risk score |
| POST | `/api/contact` | Submit contact form |
| GET | `/api/stats` | Aggregate prediction stats |

### POST `/api/predict`

**Request Body:**
```json
{
  "age":      35,
  "gender":   "male",
  "weight":   80,
  "height":   175,
  "smoking":  0,
  "exercise": 2,
  "medical":  1
}
```

**Response:**
```json
{
  "score":       28,
  "level":       "low",
  "bmi":         26.1,
  "suggestions": [
    "Modest weight reduction of 5–10% can significantly lower cardiovascular risks.",
    "..."
  ]
}
```

### Field Reference

| Field | Type | Values |
|-------|------|--------|
| age | int | 10–110 |
| gender | string | "male" / "female" / "other" |
| weight | float | kg, 20–300 |
| height | float | cm, 80–250 |
| smoking | int | 0=none, 1=occasional, 2=regular, 3=heavy |
| exercise | int | 0=sedentary, 1=light, 2=moderate, 3=very active |
| medical | int | 0=none, 1=heart, 2=diabetes, 3=hypertension, 4=multiple |

---

## Risk Scoring

The ML model scores inputs on a 0–100 scale:

| Score | Level | Badge |
|-------|-------|-------|
| 0–35 | Low Risk | 🟢 |
| 36–65 | Medium Risk | 🟡 |
| 66–100 | High Risk | 🔴 |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, JavaScript (Vanilla) |
| Backend | Python 3.10+, Flask 3.0 |
| ML | Scikit-learn (GradientBoosting) |
| Database | SQLite |
| Fonts | Sora, JetBrains Mono (Google Fonts) |

---

## Deploy to Production

### Render / Railway

1. Push to GitHub
2. Create a new Web Service pointing to `/backend`
3. Set start command: `gunicorn app:app`
4. Update `API_BASE` in `frontend/js/main.js` to your deployed URL

### Vercel (Frontend)

```bash
cd frontend
npx vercel
```

---

## License

MIT © 2024 HealthAI

> **Disclaimer:** This tool is for informational purposes only. Always consult a qualified medical professional for health decisions.
