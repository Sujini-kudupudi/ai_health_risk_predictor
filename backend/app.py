"""
HealthAI — Flask Backend
API Server for AI Health Risk Predictor
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
import math
from datetime import datetime
from model import predict_risk, get_suggestions

app = Flask(__name__)
CORS(app)  # Allow frontend requests

DB_PATH = os.path.join(os.path.dirname(__file__), 'database', 'healthai.db')


# ── DATABASE INIT ──────────────────────────────────────────
def init_db():
    """Create tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            age        INTEGER,
            gender     TEXT,
            weight     REAL,
            height     REAL,
            bmi        REAL,
            smoking    INTEGER,
            exercise   INTEGER,
            medical    INTEGER,
            risk_score INTEGER,
            risk_level TEXT,
            created_at TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS contacts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT,
            email      TEXT,
            message    TEXT,
            created_at TEXT
        )
    ''')

    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# Make sure the database exists at import time (also for gunicorn / test clients).
init_db()


# ── ROUTES ─────────────────────────────────────────────────

@app.route('/')
def index():
    return jsonify({
        'name':    'HealthAI API',
        'version': '1.0.0',
        'status':  'running',
        'docs':    '/api/docs'
    })


@app.route('/api/docs')
def docs():
    return jsonify({
        'endpoints': {
            'POST /api/predict':   'Submit health data and get a risk prediction',
            'POST /api/contact':   'Submit a contact message',
            'GET  /api/stats':     'Get aggregate prediction statistics',
            'GET  /api/health':    'Server health check',
        }
    })


@app.route('/api/health')
def health_check():
    return jsonify({'status': 'ok', 'timestamp': datetime.utcnow().isoformat()})


@app.route('/api/predict', methods=['POST'])
def predict():
    """
    Accepts JSON with: age, gender, weight, height, smoking, exercise, medical
    Returns: score (0–100), level (low/medium/high), bmi, suggestions[]
    """
    data = request.get_json(force=True)

    # ── VALIDATE ──
    required = ['age', 'gender', 'weight', 'height', 'smoking', 'exercise', 'medical']
    missing  = [f for f in required if f not in data]
    if missing:
        return jsonify({'error': f'Missing fields: {", ".join(missing)}'}), 400

    try:
        age      = int(data['age'])
        weight   = float(data['weight'])
        height   = float(data['height'])
        smoking  = int(data['smoking'])
        exercise = int(data['exercise'])
        medical  = int(data['medical'])
        gender   = str(data['gender'])
    except (ValueError, TypeError) as e:
        return jsonify({'error': f'Invalid data types: {e}'}), 400

    # ── RANGE CHECKS ──
    if not (10 <= age <= 110):
        return jsonify({'error': 'Age must be between 10 and 110'}), 400
    if not (20 <= weight <= 300):
        return jsonify({'error': 'Weight must be between 20 and 300 kg'}), 400
    if not (80 <= height <= 250):
        return jsonify({'error': 'Height must be between 80 and 250 cm'}), 400
    if smoking not in [0, 1, 2, 3]:
        return jsonify({'error': 'Smoking must be 0–3'}), 400
    if exercise not in [0, 1, 2, 3]:
        return jsonify({'error': 'Exercise must be 0–3'}), 400
    if medical not in [0, 1, 2, 3, 4]:
        return jsonify({'error': 'Medical must be 0–4'}), 400

    # ── PREDICT ──
    bmi        = round(weight / ((height / 100) ** 2), 1)
    score, level = predict_risk(age, weight, height, smoking, exercise, medical, gender)
    suggestions  = get_suggestions(score, bmi, smoking, exercise, medical, age)

    # ── SAVE TO DB ──
    try:
        conn = get_db()
        conn.execute(
            '''INSERT INTO predictions
               (age, gender, weight, height, bmi, smoking, exercise, medical,
                risk_score, risk_level, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (age, gender, weight, height, bmi, smoking, exercise, medical,
             score, level, datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception as db_err:
        app.logger.warning(f'DB write failed: {db_err}')

    return jsonify({
        'score':       score,
        'level':       level,
        'bmi':         bmi,
        'suggestions': suggestions,
    })


@app.route('/api/contact', methods=['POST'])
def contact():
    """Save a contact form submission."""
    data = request.get_json(force=True)

    name    = str(data.get('name', '')).strip()
    email   = str(data.get('email', '')).strip()
    message = str(data.get('message', '')).strip()

    if not all([name, email, message]):
        return jsonify({'error': 'Name, email, and message are required'}), 400

    if '@' not in email:
        return jsonify({'error': 'Invalid email address'}), 400

    try:
        conn = get_db()
        conn.execute(
            'INSERT INTO contacts (name, email, message, created_at) VALUES (?,?,?,?)',
            (name, email, message, datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception as db_err:
        app.logger.error(f'Contact DB error: {db_err}')
        return jsonify({'error': 'Database error'}), 500

    return jsonify({'success': True, 'message': 'Contact saved successfully'})


@app.route('/api/stats')
def stats():
    """Return aggregate prediction statistics."""
    try:
        conn = get_db()
        total = conn.execute('SELECT COUNT(*) FROM predictions').fetchone()[0]
        low   = conn.execute("SELECT COUNT(*) FROM predictions WHERE risk_level='low'").fetchone()[0]
        med   = conn.execute("SELECT COUNT(*) FROM predictions WHERE risk_level='medium'").fetchone()[0]
        high  = conn.execute("SELECT COUNT(*) FROM predictions WHERE risk_level='high'").fetchone()[0]
        avg   = conn.execute('SELECT AVG(risk_score) FROM predictions').fetchone()[0]
        conn.close()
        return jsonify({
            'total_predictions': total,
            'low_risk':    low,
            'medium_risk': med,
            'high_risk':   high,
            'average_score': round(avg, 1) if avg else 0,
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ── ENTRY POINT ────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print('✅ HealthAI API running at http://localhost:5000')
    app.run(debug=True, host='0.0.0.0', port=5000)
