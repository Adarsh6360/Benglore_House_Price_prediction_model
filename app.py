"""
Bengaluru House Price Prediction - Flask backend.

Loads the trained Ridge regression pipeline (RidgeModel.pkl) and serves:
  - GET  /                -> the front-end page
  - GET  /api/locations   -> list of locations the model knows, for the dropdown
  - GET  /api/ranges      -> sane min/max/typical values for the numeric inputs
  - POST /api/predict     -> { location, total_sqft, bath, balcony, bhk } -> predicted price
"""

import json
import os
import warnings
from collections import UserList

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "RidgeModel.pkl")
DATA_PATH = os.path.join(BASE_DIR, "model", "Cleaned_house_pricing_beng_data.csv")


# ---------------------------------------------------------------------------
# Compatibility shim.
#
# The model was trained/pickled with an older scikit-learn version
# (1.6.x) that stores the ColumnTransformer's "remainder" columns in a
# private helper class, sklearn.compose._column_transformer._RemainderColsList.
# That class no longer exists under the same name in newer scikit-learn
# versions installed here, so unpickling fails with an AttributeError
# unless we register a drop-in replacement before loading the file.
# It behaves like a plain list (it only ever held the passthrough
# column indices), so subclassing UserList reproduces it exactly.
# ---------------------------------------------------------------------------
import sklearn.compose._column_transformer as _ct


class _RemainderColsList(UserList):
    pass


_ct._RemainderColsList = _RemainderColsList


app = Flask(__name__)

print("Loading model from", MODEL_PATH)
model = joblib.load(MODEL_PATH)

# Pull the list of locations the OneHotEncoder was actually trained on,
# so the dropdown only ever offers values the model can handle.
_onehot = model.named_steps["columntransformer"].named_transformers_["onehotencoder"]
LOCATIONS = sorted(c for c in _onehot.categories_[0].tolist() if c != "other")

# Compute sensible min/max/median for the numeric fields from the training
# data, so the front-end can show helpful placeholders/ranges.
_df = pd.read_csv(DATA_PATH)
RANGES = {
    "total_sqft": {
        "min": float(_df["total_sqft"].min()),
        "max": float(_df["total_sqft"].max()),
        "default": float(_df["total_sqft"].median()),
    },
    "bath": {
        "min": int(_df["bath"].min()),
        "max": int(_df["bath"].max()),
        "default": int(_df["bath"].median()),
    },
    "balcony": {
        "min": int(_df["balcony"].min()),
        "max": int(_df["balcony"].max()),
        "default": int(_df["balcony"].median()),
    },
    "BHK": {
        "min": int(_df["BHK"].min()),
        "max": int(_df["BHK"].max()),
        "default": int(_df["BHK"].median()),
    },
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/locations")
def get_locations():
    return jsonify({"locations": LOCATIONS})


@app.route("/api/ranges")
def get_ranges():
    return jsonify(RANGES)


@app.route("/api/predict", methods=["POST"])
def predict():
    payload = request.get_json(silent=True) or {}

    required = ["location", "total_sqft", "bath", "balcony", "bhk"]
    missing = [f for f in required if payload.get(f) in (None, "")]
    if missing:
        return jsonify({"error": f"Missing field(s): {', '.join(missing)}"}), 400

    try:
        location = str(payload["location"])
        total_sqft = float(payload["total_sqft"])
        bath = float(payload["bath"])
        balcony = float(payload["balcony"])
        bhk = float(payload["bhk"])
    except (TypeError, ValueError):
        return jsonify({"error": "total_sqft, bath, balcony and bhk must be numbers"}), 400

    if total_sqft <= 0:
        return jsonify({"error": "total_sqft must be greater than 0"}), 400
    if bath < 0 or balcony < 0 or bhk <= 0:
        return jsonify({"error": "bath, balcony and BHK must not be negative, and BHK must be at least 1"}), 400

    # Column order must match what the pipeline was trained on.
    row = pd.DataFrame(
        [{
            "location": location,
            "total_sqft": total_sqft,
            "bath": bath,
            "balcony": balcony,
            "BHK": bhk,
        }]
    )

    try:
        prediction = model.predict(row)[0]
    except Exception as exc:  # pragma: no cover - defensive
        return jsonify({"error": f"Prediction failed: {exc}"}), 500

    prediction = max(0.0, float(prediction))

    return jsonify({
        "price_lakhs": round(prediction, 2),
        "price_rupees": round(prediction * 100000, 0),
        "location_recognized": location in LOCATIONS,
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
