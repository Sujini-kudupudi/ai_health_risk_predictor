"""
HealthAI — ML Model Module
Handles risk prediction logic and suggestion generation.
Replace the rule-based engine below with a trained sklearn/tensorflow
model by following the instructions in docs/MODEL.md
"""

import math
import os
import pickle

# ── LOAD TRAINED MODEL (IF AVAILABLE) ──────────────────────
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model.pkl')

_trained_model = None
if os.path.exists(MODEL_PATH):
    try:
        with open(MODEL_PATH, 'rb') as f:
            _trained_model = pickle.load(f)
        print('✅ Trained ML model loaded from model.pkl')
    except Exception as e:
        print(f'⚠️  Could not load model.pkl: {e}. Using rule-based fallback.')


# ── RULE-BASED PREDICTION ENGINE (FALLBACK) ────────────────
def _rule_based_score(age, weight, height, smoking, exercise, medical, gender):
    """
    Weighted multi-factor risk scoring.
    Returns integer score 0–100.
    """
    score = 0
    bmi   = weight / ((height / 100) ** 2)

    # Age factor (max 25 pts)
    if   age >= 65: score += 25
    elif age >= 50: score += 18
    elif age >= 35: score += 10
    else:           score +=  3

    # BMI factor (max 22 pts)
    if   bmi >= 35:   score += 22
    elif bmi >= 30:   score += 16
    elif bmi >= 25:   score +=  9
    elif bmi < 18.5:  score +=  7
    else:             score +=  2

    # Smoking (0–3) × 8 (max 24 pts)
    score += smoking * 8

    # Exercise inverse (0–3 scale) (max 18 pts)
    score += (3 - exercise) * 6

    # Medical history (0–4) × 7 (max 28 pts)
    score += medical * 7

    # Gender slight adjustment
    if gender == 'male' and age >= 45:
        score += 3
    elif gender == 'female' and age >= 55:
        score += 3

    return min(int(score), 100)


def _score_to_level(score: int) -> str:
    if   score <= 35: return 'low'
    elif score <= 65: return 'medium'
    else:             return 'high'


# ── PUBLIC PREDICT FUNCTION ────────────────────────────────
def predict_risk(age, weight, height, smoking, exercise, medical, gender='other'):
    """
    Returns (score: int, level: str)
    level ∈ {'low', 'medium', 'high'}
    """
    if _trained_model is not None:
        try:
            features = [[age, weight, height, smoking, exercise, medical,
                         1 if gender == 'male' else 0]]
            score = int(_trained_model.predict(features)[0])
            score = max(0, min(score, 100))
        except Exception as e:
            print(f'⚠️  Model prediction failed: {e}. Using fallback.')
            score = _rule_based_score(age, weight, height, smoking, exercise, medical, gender)
    else:
        score = _rule_based_score(age, weight, height, smoking, exercise, medical, gender)

    level = _score_to_level(score)
    return score, level


# ── SUGGESTIONS ENGINE ──────────────────────────────────────
def get_suggestions(score, bmi, smoking, exercise, medical, age):
    """
    Returns a list of up to 5 personalised health recommendations.
    """
    tips = []

    # BMI tips
    if   bmi >= 30:
        tips.append('Work with a nutritionist to develop a sustainable weight-loss plan targeting a healthy BMI (18.5–24.9).')
    elif bmi >= 25:
        tips.append('Modest weight reduction of 5–10% can significantly lower cardiovascular and metabolic risks.')
    elif bmi < 18.5:
        tips.append('Consult a dietitian to address nutritional deficiencies and reach a healthy weight.')
    else:
        tips.append('Maintain your current healthy BMI through balanced nutrition and regular activity.')

    # Smoking tips
    if   smoking >= 2:
        tips.append('Quitting smoking is the single most impactful action you can take — it reduces heart disease risk by 50% within one year.')
    elif smoking == 1:
        tips.append('Even occasional smoking raises stroke and lung cancer risk. Consider a cessation program.')

    # Exercise tips
    if   exercise == 0:
        tips.append('Start with 30 minutes of brisk walking 5 days/week. Sedentary lifestyles are linked to 35% higher all-cause mortality.')
    elif exercise == 1:
        tips.append('Aim for at least 150 minutes of moderate-intensity activity per week as recommended by the WHO.')

    # Medical history tips
    if   medical >= 3:
        tips.append('With your history, schedule annual screenings for blood pressure, HbA1c, and lipid panels.')
    elif medical >= 1:
        tips.append('Discuss genetic risk factors with your doctor and consider a preventive care checkup.')

    # Age-specific tips
    if age >= 50:
        tips.append('Adults 50+ should consider colorectal cancer screening, bone density tests, and regular cardiovascular checkups.')

    # Summary tip
    if   score <= 35:
        tips.append('Great overall profile! Maintain healthy habits and schedule an annual wellness checkup.')
    elif score >= 66:
        tips.append('Please consult a healthcare professional soon to discuss a comprehensive prevention plan.')

    return tips[:5]
