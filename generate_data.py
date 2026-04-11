"""
FutureCart AI — Synthetic Training Data Generator
Run this ONCE to create training datasets for all 3 ML models.
"""

import numpy as np
import pandas as pd
import random
import os

# Make sure the data folder exists
os.makedirs(os.path.join(os.path.dirname(__file__), "data"), exist_ok=True)
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

# ─────────────────────────────────────────────
# 1. Pricing Training Data
# ─────────────────────────────────────────────
print("📦 Generating pricing training data...")
np.random.seed(42)
N = 5000

pricing_data = []
for _ in range(N):
    demand   = round(random.uniform(0.4, 1.0), 2)
    stock    = random.randint(1, 200)
    hour     = random.randint(0, 23)
    day      = random.randint(0, 6)
    base     = round(random.uniform(5000, 150000), 2)
    comp_avg = round(base * random.uniform(0.95, 1.15), 2)
    category = random.randint(0, 5)

    demand_mult = 1.0 + (demand - 0.5) * 0.3
    stock_mult  = 1.15 if stock < 10 else (1.08 if stock < 25 else (0.95 if stock > 150 else 1.0))
    time_mult   = 1.05 if 18 <= hour <= 22 else (0.97 if 2 <= hour <= 7 else 1.0)
    optimal     = round(base * demand_mult * stock_mult * time_mult, 2)
    optimal     = max(optimal, base * 0.7)
    optimal     = min(optimal, base * 1.35)
    optimal     = round(optimal * random.uniform(0.97, 1.03), 2)

    pricing_data.append({
        "demand_score":     demand,
        "stock_level":      stock,
        "hour_of_day":      hour,
        "day_of_week":      day,
        "base_price":       base,
        "competitor_avg":   comp_avg,
        "category_encoded": category,
        "optimal_price":    optimal,
    })

df_pricing = pd.DataFrame(pricing_data)
df_pricing.to_csv(os.path.join(DATA_DIR, "pricing_data.csv"), index=False)
print(f"  ✅ pricing_data.csv — {len(df_pricing)} rows")


# ─────────────────────────────────────────────
# 2. Recommendation Interaction Data
# ─────────────────────────────────────────────
print("📦 Generating recommendation training data...")
N_USERS = 200
N_PRODUCTS = 16
INTERACTIONS = 3000

users    = [f"usr_{i:04d}" for i in range(N_USERS)]
products = list(range(1, N_PRODUCTS + 1))

reco_data = []
for _ in range(INTERACTIONS):
    uid   = random.choice(users)
    pid   = random.choice(products)
    itype = random.choices(["view", "cart", "purchase"], weights=[0.6, 0.25, 0.15])[0]
    score = {"view": 1, "cart": 3, "purchase": 5}[itype]
    reco_data.append({"user_id": uid, "product_id": pid, "interaction": itype, "rating": score})

df_reco = pd.DataFrame(reco_data).drop_duplicates(subset=["user_id", "product_id"])
df_reco.to_csv(os.path.join(DATA_DIR, "recommendation_data.csv"), index=False)
print(f"  ✅ recommendation_data.csv — {len(df_reco)} rows")


# ─────────────────────────────────────────────
# 3. Intent Classification Data
# ─────────────────────────────────────────────
print("📦 Generating intent classification data...")
N = 4000
intent_data = []

for _ in range(N):
    cart_events  = random.randint(0, 8)
    view_events  = random.randint(0, 15)
    unique_prods = random.randint(1, 10)
    session_min  = random.randint(1, 30)
    has_searched = random.randint(0, 1)

    if cart_events >= 3:
        label = "high_intent"
    elif view_events >= 5 or unique_prods >= 4:
        label = "research"
    else:
        label = "browsing"

    intent_data.append({
        "cart_events":     cart_events,
        "view_events":     view_events,
        "unique_products": unique_prods,
        "session_minutes": session_min,
        "has_searched":    has_searched,
        "intent_label":    label,
    })

df_intent = pd.DataFrame(intent_data)
df_intent.to_csv(os.path.join(DATA_DIR, "intent_data.csv"), index=False)
print(f"  ✅ intent_data.csv — {len(df_intent)} rows")

print("\n🎉 All training datasets generated successfully!")
print(f"   Saved in: {DATA_DIR}")
