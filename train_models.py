"""
FutureCart AI — ML Model Trainer
Run this after generate_data.py to train and save all 3 models.
"""

import pandas as pd
import numpy as np
import pickle
import os
from pathlib import Path

from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, accuracy_score, classification_report
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD

BASE_DIR  = Path(__file__).parent
DATA_DIR  = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(exist_ok=True)


# ═══════════════════════════════════════════════
# MODEL 1: Dynamic Pricing (Gradient Boosting Regressor)
# ═══════════════════════════════════════════════
print("\n" + "="*55)
print("🔵  Training Dynamic Pricing Model (Gradient Boosting)")
print("="*55)

df = pd.read_csv(DATA_DIR / "pricing_data.csv")

FEATURES = ["demand_score","stock_level","hour_of_day","day_of_week",
            "base_price","competitor_avg","category_encoded"]
TARGET   = "optimal_price"

X = df[FEATURES]
y = df[TARGET]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = GradientBoostingRegressor(
    n_estimators=200,
    learning_rate=0.08,
    max_depth=5,
    min_samples_split=10,
    random_state=42
)
model.fit(X_train, y_train)

y_pred   = model.predict(X_test)
mae      = mean_absolute_error(y_test, y_pred)
pct_err  = (mae / y_test.mean()) * 100

print(f"  Samples trained     : {len(X_train)}")
print(f"  Mean Absolute Error : ₹{mae:,.2f}")
print(f"  Avg % Price Error   : {pct_err:.2f}%")

artifact = {"model": model, "features": FEATURES}
with open(MODEL_DIR / "pricing_model.pkl", "wb") as f:
    pickle.dump(artifact, f)
print("  ✅ Saved → models/pricing_model.pkl")


# ═══════════════════════════════════════════════
# MODEL 2: Recommendations (SVD Matrix Factorization)
# ═══════════════════════════════════════════════
print("\n" + "="*55)
print("🟢  Training Recommendation Model (SVD)")
print("="*55)

df_reco = pd.read_csv(DATA_DIR / "recommendation_data.csv")

user_enc    = LabelEncoder()
product_enc = LabelEncoder()

df_reco["user_idx"]    = user_enc.fit_transform(df_reco["user_id"])
df_reco["product_idx"] = product_enc.fit_transform(df_reco["product_id"])

n_users    = df_reco["user_idx"].max() + 1
n_products = df_reco["product_idx"].max() + 1

interaction_matrix = csr_matrix(
    (df_reco["rating"], (df_reco["user_idx"], df_reco["product_idx"])),
    shape=(n_users, n_products)
)

# n_components must be < min(n_users, n_products)
n_components = min(15, min(n_users, n_products) - 1)
svd          = TruncatedSVD(n_components=n_components, random_state=42)
user_factors = svd.fit_transform(interaction_matrix)
item_factors = svd.components_.T

explained = svd.explained_variance_ratio_.sum() * 100
print(f"  Users               : {n_users}")
print(f"  Products            : {n_products}")
print(f"  Interactions        : {len(df_reco)}")
print(f"  Variance explained  : {explained:.1f}%")

artifact = {
    "svd":                svd,
    "user_factors":       user_factors,
    "item_factors":       item_factors,
    "user_encoder":       user_enc,
    "product_encoder":    product_enc,
    "interaction_matrix": interaction_matrix,
    "n_users":            n_users,
    "n_products":         n_products,
}
with open(MODEL_DIR / "recommendation_model.pkl", "wb") as f:
    pickle.dump(artifact, f)
print("  ✅ Saved → models/recommendation_model.pkl")


# ═══════════════════════════════════════════════
# MODEL 3: Intent Classifier (Random Forest)
# ═══════════════════════════════════════════════
print("\n" + "="*55)
print("🟡  Training Intent Classifier (Random Forest)")
print("="*55)

df_intent = pd.read_csv(DATA_DIR / "intent_data.csv")

FEATURES_I = ["cart_events","view_events","unique_products","session_minutes","has_searched"]
X_i = df_intent[FEATURES_I]
y_i = df_intent["intent_label"]

X_tr, X_te, y_tr, y_te = train_test_split(X_i, y_i, test_size=0.2, random_state=42)

intent_model = RandomForestClassifier(
    n_estimators=150,
    max_depth=8,
    random_state=42
)
intent_model.fit(X_tr, y_tr)

y_pred_i = intent_model.predict(X_te)
acc      = accuracy_score(y_te, y_pred_i)

print(f"  Training samples    : {len(X_tr)}")
print(f"  Test accuracy       : {acc*100:.2f}%")
print()
print(classification_report(y_te, y_pred_i))

artifact = {
    "model":    intent_model,
    "features": FEATURES_I,
    "classes":  list(intent_model.classes_),
}
with open(MODEL_DIR / "intent_model.pkl", "wb") as f:
    pickle.dump(artifact, f)
print("  ✅ Saved → models/intent_model.pkl")


print("\n" + "="*55)
print("🎉 ALL 3 MODELS TRAINED AND SAVED!")
print(f"   Location: {MODEL_DIR}")
print("="*55)
print("\n  Next Step: Restart your FastAPI server — the models")
print("  will be auto-loaded and replace rule-based logic!")
