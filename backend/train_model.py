"""
HealthAI — Model Training Script
Run this once to train and save a RandomForest model.

Usage:
    python train_model.py

Output:
    backend/model.pkl  (loaded automatically by app.py)
"""

import numpy as np
import pickle
import os
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, mean_absolute_error

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), 'model.pkl')


# ── GENERATE SYNTHETIC TRAINING DATA ──────────────────────
def generate_training_data(n=5000, seed=42):
    """
    Generates synthetic health data.
    Replace with real CSV data for production use:
        df = pd.read_csv('your_dataset.csv')
    """
    rng = np.random.default_rng(seed)

    age      = rng.integers(15, 90, n)
    weight   = rng.uniform(45, 140, n)
    height   = rng.uniform(145, 200, n)
    smoking  = rng.integers(0, 4, n)
    exercise = rng.integers(0, 4, n)
    medical  = rng.integers(0, 5, n)
    gender   = rng.integers(0, 2, n)  # 0 = female, 1 = male

    bmi = weight / ((height / 100) ** 2)

    # Rule-based score for synthetic labels
    score = np.zeros(n)
    score += np.where(age >= 65, 25, np.where(age >= 50, 18, np.where(age >= 35, 10, 3)))
    score += np.where(bmi >= 35, 22, np.where(bmi >= 30, 16, np.where(bmi >= 25, 9, np.where(bmi < 18.5, 7, 2))))
    score += smoking * 8
    score += (3 - exercise) * 6
    score += medical * 7
    score += np.where((gender == 1) & (age >= 45), 3, 0)
    score += np.where((gender == 0) & (age >= 55), 3, 0)
    score = np.clip(score.astype(int), 0, 100)

    # Add noise to simulate real-world variation
    score = np.clip(score + rng.integers(-8, 9, n), 0, 100)

    X = np.column_stack([age, weight, height, smoking, exercise, medical, gender])
    y = score

    return X, y


def score_to_level(score):
    if   score <= 35: return 0   # low
    elif score <= 65: return 1   # medium
    else:             return 2   # high


# ── TRAIN ──────────────────────────────────────────────────
def train():
    print('Generating training data...')
    X, y_score = generate_training_data(n=8000)
    y_level    = np.array([score_to_level(s) for s in y_score])

    X_train, X_test, y_train, y_test = train_test_split(X, y_score, test_size=0.2, random_state=42)

    print('Training GradientBoostingRegressor...')
    model = GradientBoostingRegressor(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.85,
        random_state=42,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test).clip(0, 100)
    mae    = mean_absolute_error(y_test, y_pred)
    print(f'MAE on test set: {mae:.2f} points')

    # Save
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, 'wb') as f:
        pickle.dump(model, f)

    print(f'✅ Model saved to {OUTPUT_PATH}')
    return model


if __name__ == '__main__':
    train()
