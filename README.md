# Bengaluru House Price Predictor

A small full-stack web app around your trained Ridge regression model
(`RidgeModel.pkl`). It serves a form asking for every column the model was
trained on — **location**, **total square footage**, **bathrooms**,
**balconies**, and **BHK** — and returns a predicted price.

## Project structure

```
bengaluru-house-price-app/
├── app.py                  # Flask backend + prediction API
├── requirements.txt
├── model/
│   ├── RidgeModel.pkl                       # your trained pipeline
│   └── Cleaned_house_pricing_beng_data.csv  # used only to populate the
│                                             # location dropdown & input ranges
├── templates/
│   └── index.html          # page markup
└── static/
    ├── style.css            # front-end styling
    └── script.js            # form handling + calls to the API
```

## How it works

- `app.py` loads `model/RidgeModel.pkl` once at startup. The pipeline is:
  `ColumnTransformer(OneHotEncoder(location) + passthrough(total_sqft, bath,
  balcony, BHK))` → `StandardScaler` → `Ridge`.
- **Important compatibility note:** this model was pickled with an older
  scikit-learn version. Newer scikit-learn renamed an internal helper class
  it depends on (`_RemainderColsList`), so `app.py` registers a small
  compatibility shim before loading the file. If you see an
  `AttributeError: Can't get attribute '_RemainderColsList'` on another
  machine, it means that shim is missing or scikit-learn changed again —
  either keep the shim, or re-save the model with
  `joblib.dump(model, ...)` under the scikit-learn version installed on the
  server.
- `/api/locations` returns the exact list of locations the `OneHotEncoder`
  was trained on, so the dropdown never offers a value the model wasn't fit
  on.
- `/api/ranges` returns min/median/max for the numeric fields (computed
  from the CSV) just to show helpful placeholder hints — the model itself
  will accept any positive numbers.
- `/api/predict` takes `{ location, total_sqft, bath, balcony, bhk }`,
  builds a one-row DataFrame in the exact column order the pipeline
  expects, and returns the predicted price in lakhs and rupees.

## Running it locally

```bash
cd bengaluru-house-price-app
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5000** in your browser.

## Notes / things you may want to tune

- The model predicts in **lakhs of rupees** (matching the `price` column
  in your training CSV). The front end converts that to a rupee amount for
  display.
- Locations not seen during training fall back to the encoder's `handle_unknown="ignore"`
  behavior (treated as all-zero location features); the UI flags this in
  the result if it ever happens, though the dropdown is restricted to
  known locations so it shouldn't occur through normal use.
- If you retrain the model, just drop the new `RidgeModel.pkl` into
  `model/` (keep the same column names/order: `location, total_sqft, bath,
  balcony, BHK`) and restart the server — everything else keeps working.
