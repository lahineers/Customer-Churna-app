#!/usr/bin/env python3
"""
Customer Churn Prediction - Flask Backend
------------------------------------------
Serves the prediction UI and exposes a /predict API endpoint.
Loads the pre-trained model, label encoders, and scaler from .pkl files.
"""

import pickle
import os
import numpy as np
import pandas as pd
from flask import Flask, render_template, request, jsonify

app = Flask(__name__,
            template_folder="templates",
            static_folder="static")

# ---------------------------------------------------------------------------
# 1. Load all artifacts at startup (not per-request) for speed
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

try:
    with open(os.path.join(BASE_DIR, "best_model.pkl"), "rb") as f:
        model = pickle.load(f)

    # allow_pickle is needed for newer numpy versions
    with open(os.path.join(BASE_DIR, "encoder.pkl"), "rb") as f:
        encoders = pickle.load(f, encoding="bytes")

    with open(os.path.join(BASE_DIR, "scaler.pkl"), "rb") as f:
        scaler = pickle.load(f, encoding="bytes")

    print("[OK] Model, encoders, and scaler loaded successfully.")

except FileNotFoundError as e:
    print(f"[ERROR] Missing file: {e}")
    model, encoders, scaler = None, None, None
except Exception as e:
    print(f"[ERROR] Failed to load artifacts: {e}")
    model, encoders, scaler = None, None, None

# ---------------------------------------------------------------------------
# 2. Mapping of every categorical column to its exact training-time values.
#    Must match the LabelEncoder .classes_ used during training, otherwise
#    the encoded integer will be wrong.
# ---------------------------------------------------------------------------
CATEGORY_MAP = {
    "gender":            ["Female", "Male"],
    "Partner":           ["No", "Yes"],
    "Dependents":        ["No", "Yes"],
    "PhoneService":      ["No", "Yes"],
    "MultipleLines":     ["No", "No phone service", "Yes"],
    "InternetService":   ["DSL", "Fiber optic", "No"],
    "OnlineSecurity":    ["No", "No internet service", "Yes"],
    "OnlineBackup":      ["No", "No internet service", "Yes"],
    "DeviceProtection":  ["No", "No internet service", "Yes"],
    "TechSupport":       ["No", "No internet service", "Yes"],
    "StreamingTV":       ["No", "No internet service", "Yes"],
    "StreamingMovies":   ["No", "No internet service", "Yes"],
    "Contract":          ["Month-to-month", "One year", "Two year"],
    "PaperlessBilling":  ["No", "Yes"],
    "PaymentMethod":     ["Bank transfer (automatic)", "Credit card (automatic)",
                          "Electronic check", "Mailed check"],
}

# Columns the model was trained on (order MUST match training)
FEATURE_ORDER = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges",
]

NUMERIC_COLS = ["tenure", "MonthlyCharges", "TotalCharges"]


# ---------------------------------------------------------------------------
# 3. Core prediction function (mirrors the notebook exactly)
# ---------------------------------------------------------------------------
def make_prediction(input_dict):
    """
    Takes a dict of raw form values → encodes categorical columns with the
    saved LabelEncoders → scales numeric columns with the saved StandardScaler
    → returns (label, probability).
    """
    # Single-row DataFrame in the exact feature order
    df = pd.DataFrame(input_dict, index=[0])
    df = df[FEATURE_ORDER]  # enforce column order

    # --- Encode categorical columns ---
    for col, classes in CATEGORY_MAP.items():
        raw_value = str(df[col].iloc[0]).strip()
        if raw_value in classes:
            df[col] = classes.index(raw_value)
        else:
            # Fallback: use the encoder if available (belt-and-suspenders)
            if col in encoders:
                df[col] = encoders[col].transform([raw_value])[0]
            else:
                raise ValueError(f"Unknown value '{raw_value}' for {col}")

    # --- Coerce numerics (TotalCharges may come in as string "0") ---
    for c in NUMERIC_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)

    # --- Scale numeric columns ---
    df[NUMERIC_COLS] = scaler.transform(df[NUMERIC_COLS])

    # --- Predict ---
    prediction = int(model.predict(df)[0])
    probability = float(model.predict_proba(df)[0, 1])

    label = "Churn" if probability > 0.5 else "No Churn"
    return label, probability


# ---------------------------------------------------------------------------
# 4. Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    """Serve the main page."""
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():
    """
    Accepts JSON with all 19 feature values.
    Returns {"prediction": "Churn"|"No Churn", "probability": 0.xx}
    """
    if model is None:
        return jsonify({"error": "Model not loaded on server."}), 503

    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON."}), 400

    # --- Validate that every feature key is present ---
    missing = [f for f in FEATURE_ORDER if f not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        prediction, probability = make_prediction(data)
    except Exception as e:
        return jsonify({"error": f"Prediction failed: {str(e)}"}), 500

    return jsonify({
        "prediction": prediction,
        "probability": round(probability, 4),
    })


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
