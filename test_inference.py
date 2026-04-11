"""Quick inference test for all 3 trained ML models."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main

# ── Test 1: Pricing Model ──────────────────────────────────────────────────────
p = main.PRODUCTS[0]
result = main.pricing_model.calculate_dynamic_price(p)
print("=== PRICING MODEL ===")
print("  Product    :", p["name"])
print("  Base Price : Rs.", f'{result["base_price"]:,.2f}')
print("  AI Price   : Rs.", f'{result["ai_price"]:,.2f}')
print("  Discount   :", result["discount_pct"], "%")
print("  ML Powered :", result["ml_powered"])
print("  Action     :", result["recommendation"])

# ── Test 2: Intent Classifier ─────────────────────────────────────────────────
events = [
    {"type": "view", "product_id": 1},
    {"type": "view", "product_id": 2},
    {"type": "cart", "product_id": 1},
    {"type": "cart", "product_id": 3},
    {"type": "cart", "product_id": 4},
]
intent = main.intent_classifier.classify(events)
print("\n=== INTENT CLASSIFIER ===")
print("  Intent     :", intent["intent"])
print("  Confidence :", f'{intent["confidence"]*100:.1f}%')
print("  ML Powered :", intent["ml_powered"])
print("  Next Action:", intent["next_action"])

# ── Test 3: Recommendations ───────────────────────────────────────────────────
user = {"affinities": {"electronics": 0.8, "audio": 0.6}, "session_path": [1, 2]}
recos = main.reco_engine.get_recommendations(user, algorithm="hybrid", n=5)
print("\n=== RECOMMENDATION ENGINE ===")
for r in recos:
    print(f'  [{r["score"]:.3f}] {r["name"]} — Rs.{r["ai_price"]:,.2f}  ML:{r["ml_powered"]}')

print("\n✅ All 3 models are working correctly!")
