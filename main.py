"""
FutureCart AI — FastAPI Backend
Real-time Dynamic Pricing & Personalization Engine
INR Currency | Admin Panel | Product Images | Cart Fix
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio, json, random, time, math, os, hashlib, secrets as py_secrets, shutil
from datetime import datetime, timedelta
import numpy as np
import pickle
from pathlib import Path
from jose import JWTError, jwt

# ── ML Model Loading (runs once at startup) ───────────────────────────────────
_ML_DIR = Path(__file__).parent / "ml" / "models"
_pricing_pkl       = None
_reco_pkl          = None
_intent_pkl        = None

def _load_ml_models():
    global _pricing_pkl, _reco_pkl, _intent_pkl
    loaded = []
    try:
        with open(_ML_DIR / "pricing_model.pkl",        "rb") as f: _pricing_pkl = pickle.load(f);  loaded.append("pricing")
        with open(_ML_DIR / "recommendation_model.pkl", "rb") as f: _reco_pkl    = pickle.load(f);  loaded.append("recommendation")
        with open(_ML_DIR / "intent_model.pkl",         "rb") as f: _intent_pkl  = pickle.load(f);  loaded.append("intent")
        print(f"[SUCCESS] ML models loaded: {', '.join(loaded)}")
    except FileNotFoundError as e:
        print(f"[WARNING] Some ML models not found — rule-based fallback active")
    except Exception as e:
        print(f"[ERROR] ML model load error: {e} — rule-based fallback active")

_load_ml_models()

# ── App Init ──────────────────────────────────────────────────────────────────
app = FastAPI(title="FutureCart AI", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Currency Config ────────────────────────────────────────────────────────────
USD_TO_INR = 83.5   # 1 USD = 83.5 INR
CURRENCY_SYMBOL = "₹"

def to_inr(usd: float) -> float:
    return round(usd * USD_TO_INR, 2)

# ── Auth Config ────────────────────────────────────────────────────────────────
SECRET_KEY = "futurecart-super-secret-key-2025-prama-innovations"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

# ── Password Hashing ───────────────────────────────────────────────────────────
def hash_password(password: str) -> str:
    salt = py_secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"pbkdf2$sha256$100000${salt}${key.hex()}"

def verify_password(plain: str, stored: str) -> bool:
    try:
        _, algo, iters, salt, key_hex = stored.split('$')
        key = hashlib.pbkdf2_hmac(algo, plain.encode(), salt.encode(), int(iters))
        return key.hex() == key_hex
    except:
        return False

def create_token(email: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    return jwt.encode({"sub": email, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        return USERS_DB.get(email)
    except:
        return None

def require_user(current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Authentication required")
    return current_user

def require_admin(current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Authentication required")
    if not current_user.get("is_admin"):
        raise HTTPException(403, "Admin access required")
    return current_user

# ── In-Memory DB ───────────────────────────────────────────────────────────────
USERS_DB: Dict[str, dict] = {}
EVENTS_LOG: List[dict] = []
live_state = {
    "active_users": 42,
    "revenue_today": 1537070.0,   # in INR
    "orders_today": 124,
    "conversion_rate": 4.8,
    "total_events": 0,
    "price_updates": 0,
}

# ── Products (prices in INR) ───────────────────────────────────────────────────
PRODUCTS = [
    {
        "id": 1, "name": "iPhone 15 Pro", "emoji": "📱", "category": "electronics",
        "base_price": to_inr(1199), "cost": to_inr(820), "price": to_inr(1199),
        "stock": 45, "demand": 88, "rating": 4.8, "reviews": 2841,
        "tags": ["apple", "smartphone", "5g"],
        "description": "Experience the pinnacle of mobile engineering with the iPhone 15 Pro. Powered by the A17 Pro chip and housed in space-grade titanium, it features a pro-level 48MP camera system and the versatile Action Button for a seamless advanced workflow.",
        "image": "/uploads/iphone15.png",
        "brand": "Apple",
        "competitor_prices": {"Amazon": to_inr(1229), "Flipkart": to_inr(1249), "Croma": to_inr(1199)},
    },
    {
        "id": 2, "name": "MacBook Air M3", "emoji": "💻", "category": "electronics",
        "base_price": to_inr(1299), "cost": to_inr(900), "price": to_inr(1299),
        "stock": 32, "demand": 76, "rating": 4.9, "reviews": 1892,
        "tags": ["apple", "laptop", "m3"],
        "description": "Unleash extreme efficiency with the MacBook Air M3. The world's most popular laptop now features the groundbreaking M3 chip, offering up to 18 hours of battery life in a breathtakingly thin, fanless design.",
        "image": "/uploads/macbook.png",
        "brand": "Apple",
        "competitor_prices": {"Amazon": to_inr(1319), "Flipkart": to_inr(1289), "Croma": to_inr(1279)},
    },
    {
        "id": 3, "name": "Samsung Galaxy S25", "emoji": "📲", "category": "electronics",
        "base_price": to_inr(999), "cost": to_inr(680), "price": to_inr(999),
        "stock": 12, "demand": 92, "rating": 4.7, "reviews": 3102,
        "tags": ["samsung", "android", "5g"],
        "description": "The Samsung Galaxy S25 redefines the premium Android experience. Featuring the Snapdragon 8 Elite processor and a stunning Dynamic AMOLED display, it delivers unparalleled AI-driven photography and performance.",
        "image": "/uploads/s25.png",
        "brand": "Samsung",
        "competitor_prices": {"Amazon": to_inr(1019), "Flipkart": to_inr(989), "Reliance Digital": to_inr(1009)},
    },
    {
        "id": 4, "name": "Sony WH-1000XM5", "emoji": "🎧", "category": "audio",
        "base_price": to_inr(349), "cost": to_inr(180), "price": to_inr(349),
        "stock": 78, "demand": 71, "rating": 4.8, "reviews": 4201,
        "tags": ["sony", "headphones", "anc"],
        "description": "Industry-leading noise cancellation meets audiophile-grade sound. The Sony WH-1000XM5 features precision-engineered dual processors and eight microphones for a pure, immersive listening experience in any environment.",
        "image": "/uploads/sony_xm5.png",
        "brand": "Sony",
        "competitor_prices": {"Amazon": to_inr(359), "Flipkart": to_inr(339), "Croma": to_inr(349)},
    },
    {
        "id": 5, "name": "Apple Watch Series 9", "emoji": "⌚", "category": "electronics",
        "base_price": to_inr(399), "cost": to_inr(220), "price": to_inr(399),
        "stock": 56, "demand": 84, "rating": 4.7, "reviews": 2180,
        "tags": ["apple", "smartwatch", "fitness"],
        "description": "The most powerful Apple Watch yet. Series 9 introduces the S9 SiP for a brighter display and the magical new Double Tap gesture, alongside advanced health monitoring and carbon-neutral combinations.",
        "image": "/uploads/watch9.png",
        "brand": "Apple",
        "competitor_prices": {"Amazon": to_inr(409), "Flipkart": to_inr(419), "Croma": to_inr(399)},
    },
    {
        "id": 6, "name": "Nike Air Max 2025", "emoji": "👟", "category": "fashion",
        "base_price": to_inr(189), "cost": to_inr(80), "price": to_inr(189),
        "stock": 120, "demand": 65, "rating": 4.5, "reviews": 892,
        "tags": ["nike", "shoes", "running"],
        "description": "Step into the future of athletic performance. The 2025 Air Max series features a revolutionary full-length Air unit for maximum cushioning and a precision-engineered mesh upper for elite breathability and support.",
        "image": "/uploads/nike_air_max.avif",
        "brand": "Nike",
        "competitor_prices": {"Amazon": to_inr(199), "Myntra": to_inr(179), "Nike.com": to_inr(189)},
    },
    {
        "id": 7, "name": "Levi's 501 Jeans", "emoji": "👖", "category": "fashion",
        "base_price": to_inr(89), "cost": to_inr(35), "price": to_inr(89),
        "stock": 200, "demand": 58, "rating": 4.4, "reviews": 1240,
        "tags": ["levis", "jeans", "denim"],
        "description": "The original blueprint for all jeans. Levi's 501 Original Fit offers the iconic straight leg and button fly that started it all, crafted from premium denim that matures with character over time.",
        "image": "https://lsco.scene7.com/is/image/lscohk/005010193-front-pdp?$grid_lpdp_2x$&fmt=jpg",
        "brand": "Levi's",
        "competitor_prices": {"Amazon": to_inr(95), "Myntra": to_inr(85), "Flipkart": to_inr(92)},
    },
    {
        "id": 8, "name": "Dyson V15 Detect", "emoji": "🌀", "category": "home",
        "base_price": to_inr(649), "cost": to_inr(380), "price": to_inr(649),
        "stock": 34, "demand": 69, "rating": 4.6, "reviews": 782,
        "tags": ["dyson", "vacuum", "cordless"],
        "description": "Intelligence you can see. The Dyson V15 Detect uses laser illumination to reveal invisible dust, while the Piezo sensor automatically adjusts suction power based on real-time acoustic dust detection.",
        "image": "https://dyson-h.assetsadobe2.com/is/image/content/dam/dyson/images/products/primary/394223-01.png?$responsive$&cropPathE=desktop&fit=stretch,1&wid=1920",
        "brand": "Dyson",
        "competitor_prices": {"Amazon": to_inr(679), "Flipkart": to_inr(659), "Croma": to_inr(649)},
    },
    {
        "id": 9, "name": "AirPods Pro 2", "emoji": "🎵", "category": "audio",
        "base_price": to_inr(249), "cost": to_inr(130), "price": to_inr(249),
        "stock": 89, "demand": 91, "rating": 4.9, "reviews": 5821,
        "tags": ["apple", "earbuds", "anc"],
        "description": "Re-engineered for richer audio. AirPods Pro 2 feature twice the Active Noise Cancellation of their predecessor, with Adaptive Audio and Transparency mode to intelligently tailor your listening experience.",
        "image": "https://store.storeimages.cdn-apple.com/4982/as-images.apple.com/is/MTJV3?wid=1144&hei=1144&fmt=jpeg&qlt=90&.v=1694014871985",
        "brand": "Apple",
        "competitor_prices": {"Amazon": to_inr(259), "Flipkart": to_inr(269), "Croma": to_inr(249)},
    },
    {
        "id": 10, "name": "PS5 Console", "emoji": "🎮", "category": "gaming",
        "base_price": to_inr(499), "cost": to_inr(380), "price": to_inr(499),
        "stock": 8, "demand": 96, "rating": 4.8, "reviews": 8920,
        "tags": ["sony", "console", "gaming"],
        "description": "Experience lightning-fast loading with an ultra-high-speed SSD and deeper immersion with support for haptic feedback, adaptive triggers, and 3D Audio. A new generation of incredible PlayStation games awaits.",
        "image": "https://gmedia.playstation.com/is/image/SIEPDC/ps5-product-thumbnail-01-en-14sep21",
        "brand": "Sony",
        "competitor_prices": {"Amazon": to_inr(519), "Flipkart": to_inr(509), "Croma": to_inr(499)},
    },
    {
        "id": 11, "name": "iPad Pro M4", "emoji": "📓", "category": "electronics",
        "base_price": to_inr(1099), "cost": to_inr(720), "price": to_inr(1099),
        "stock": 41, "demand": 79, "rating": 4.8, "reviews": 1540,
        "tags": ["apple", "tablet", "m4"],
        "description": "Thin-possible power. The new iPad Pro M4 features a world-first Ultra Retina XDR display and the outrageous performance of the M4 chip, enabling desktop-class workflows in our thinnest design ever.",
        "image": "https://store.storeimages.cdn-apple.com/4982/as-images.apple.com/is/ipad-pro-finish-select-202405-13inch-spaceblack-wifi_AV1?wid=5120&hei=2880&fmt=p-jpg",
        "brand": "Apple",
        "competitor_prices": {"Amazon": to_inr(1129), "Flipkart": to_inr(1119), "Croma": to_inr(1099)},
    },
    {
        "id": 12, "name": "Kindle Paperwhite", "emoji": "📚", "category": "electronics",
        "base_price": to_inr(139), "cost": to_inr(70), "price": to_inr(139),
        "stock": 150, "demand": 62, "rating": 4.7, "reviews": 9210,
        "tags": ["amazon", "ereader", "books"],
        "description": "Read anywhere, anytime. The Kindle Paperwhite features a 6.8-inch glare-free display, adjustable warm light, and up to 10 weeks of battery life in a sleek, waterproof design optimized for book lovers.",
        "image": "https://m.media-amazon.com/images/I/71XmGvS9F-L._AC_SL1500_.jpg",
        "brand": "Amazon",
        "competitor_prices": {"Flipkart": to_inr(149), "Croma": to_inr(145), "Amazon.in": to_inr(139)},
    },
    {
        "id": 13, "name": "Adidas Ultraboost 23", "emoji": "🏃", "category": "sports",
        "base_price": to_inr(179), "cost": to_inr(75), "price": to_inr(179),
        "stock": 95, "demand": 73, "rating": 4.6, "reviews": 2140,
        "tags": ["adidas", "running", "boost"],
        "description": "The ultimate energy return. Featuring hundreds of BOOST capsules fused together, the Adidas Ultraboost 23 delivers incredible energy return and comfort that lasts as long as your run does.",
        "image": "https://assets.adidas.com/images/h_840,f_auto,q_auto,fl_lossy,c_fill,g_auto/096956795f9c4912953ba67e0b57e793_9366/Ultraboost_1.0_Shoes_Black_HQ4199_01_standard.jpg",
        "brand": "Adidas",
        "competitor_prices": {"Amazon": to_inr(189), "Myntra": to_inr(175), "Adidas.in": to_inr(179)},
    },
    {
        "id": 14, "name": "Instant Pot Pro", "emoji": "🍲", "category": "home",
        "base_price": to_inr(129), "cost": to_inr(60), "price": to_inr(129),
        "stock": 68, "demand": 67, "rating": 4.5, "reviews": 3980,
        "tags": ["cooking", "kitchen", "smart"],
        "description": "Professional-grade cooking made simple. The Instant Pot Pro is a 10-in-1 multi-cooker optimized for speed and versatility, featuring a premium inner pot with stay-cool handles and intuitive digital controls.",
        "image": "https://m.media-amazon.com/images/I/71kTMaGhFCL._AC_SL1500_.jpg",
        "brand": "Instant Pot",
        "competitor_prices": {"Amazon": to_inr(139), "Flipkart": to_inr(125), "BigBasket": to_inr(132)},
    },
    {
        "id": 15, "name": "Nintendo Switch OLED", "emoji": "🕹️", "category": "gaming",
        "base_price": to_inr(349), "cost": to_inr(240), "price": to_inr(349),
        "stock": 23, "demand": 85, "rating": 4.7, "reviews": 6120,
        "tags": ["nintendo", "gaming", "portable"],
        "description": "Vivid gaming on the go. The Nintendo Switch OLED Model features a vibrant 7-inch OLED screen, a wide adjustable stand, a new dock with a wired LAN port, and 64 GB of internal storage for your favorite titles.",
        "image": "https://assets.nintendo.com/image/upload/f_auto/q_auto/ncom/software/switch/70010000046146/a3a6a5ef7a3b55f28a7c7e44df6cf9cdd40f0e00bdd9e3c3e1e6b9e44c1a8c45",
        "brand": "Nintendo",
        "competitor_prices": {"Amazon": to_inr(369), "Flipkart": to_inr(359), "Games The Shop": to_inr(349)},
    },
    {
        "id": 16, "name": "Bose QuietComfort 45", "emoji": "🎼", "category": "audio",
        "base_price": to_inr(279), "cost": to_inr(150), "price": to_inr(279),
        "stock": 61, "demand": 70, "rating": 4.6, "reviews": 3450,
        "tags": ["bose", "headphones", "wireless"],
        "description": "The icon, remastered. Bose QuietComfort 45 headphones offer the world-class noise cancellation, all-day comfort, and high-fidelity audio that Bose is famous for, now with enhanced battery life and Quiet/Aware modes.",
        "image": "https://store.boseindia.com/at-images/products/quietcomfort_45-black-front.png",
        "brand": "Bose",
        "competitor_prices": {"Amazon": to_inr(289), "Flipkart": to_inr(275), "Croma": to_inr(279)},
    },
    {
        "id": 17, "name": "FutureCart VR Pro", "emoji": "🥽", "category": "electronics",
        "base_price": to_inr(999), "cost": to_inr(600), "price": to_inr(999),
        "stock": 15, "demand": 82, "rating": 4.9, "reviews": 120,
        "tags": ["vr", "headset", "metaverse"],
        "description": "Enter a new dimension of computing. The FutureCart VR Pro features dual 8K micro-OLED displays and advanced eye-tracking technology, delivering a spatial computing experience that blurs the line between digital and reality.",
        "image": "/uploads/vr_pro.png",
        "brand": "FutureCart",
        "competitor_prices": {"Meta": to_inr(1099), "Apple": to_inr(3499)},
    },
    {
        "id": 18, "name": "Titanium Desk Lamp", "emoji": "💡", "category": "home",
        "base_price": to_inr(149), "cost": to_inr(60), "price": to_inr(149),
        "stock": 40, "demand": 55, "rating": 4.6, "reviews": 880,
        "tags": ["lamp", "smart-home", "minimalist"],
        "description": "Sustainable illumination with a futuristic soul. Crafted from aerospace-grade titanium, this smart lamp features adaptive color sensing to match your circadian rhythm, controlled via the FutureCart mobile ecosystem.",
        "image": "/uploads/lamp_titanium.png",
        "brand": "LuxIntell",
        "competitor_prices": {"Amazon": to_inr(159), "IKEA": to_inr(129)},
    },
]

# Upload directory for product images
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ── ML Models (Real Trained Models with Rule-Based Fallback) ──────────────────
_CAT_MAP = {"electronics": 0, "audio": 1, "gaming": 2, "fashion": 3, "sports": 4, "home": 5}

class DemandPricingModel:
    """Dynamic pricing using a trained Gradient Boosting Regressor."""

    def _rule_based_price(self, base, demand_score, stock, hour):
        """Original rule-based fallback logic."""
        demand_mult = 1.0 + (demand_score - 0.5) * 0.3
        stock_mult  = 1.15 if stock < 10 else (1.08 if stock < 25 else (0.95 if stock > 150 else 1.0))
        time_mult   = 1.05 if 18 <= hour <= 22 else (0.97 if 2 <= hour <= 7 else 1.0)
        return base * demand_mult * stock_mult * time_mult, demand_mult, stock_mult, time_mult

    def calculate_dynamic_price(self, product: dict, context: dict = {}) -> dict:
        base         = float(product["base_price"])
        demand_score = float(product.get("demand", 70)) / 100
        stock        = int(product.get("stock", 50))
        hour         = datetime.now().hour
        day          = datetime.now().weekday()
        comp_prices  = product.get("competitor_prices", {})
        comp_avg     = sum(comp_prices.values()) / len(comp_prices) if comp_prices else base
        category     = _CAT_MAP.get(product.get("category", "electronics"), 0)

        if _pricing_pkl is not None:
            # ✅ Real ML inference
            features = [[demand_score, stock, hour, day, base, comp_avg, category]]
            ai_price = float(_pricing_pkl["model"].predict(features)[0])
            demand_mult = stock_mult = time_mult = 1.0   # N/A when using ML
        else:
            # 🔄 Rule-based fallback
            ai_price, demand_mult, stock_mult, time_mult = self._rule_based_price(
                base, demand_score, stock, hour
            )

        cost     = float(product.get("cost", base * 0.6))
        ai_price = max(ai_price, cost * 1.15)
        ai_price = min(ai_price, base * 1.35)
        ai_price = round(ai_price, 2)

        discount = round(((base - ai_price) / base * 100), 1) if ai_price < base else 0
        savings  = round(base - ai_price, 2) if ai_price < base else 0

        return {
            "product_id":      product["id"],
            "base_price":      base,
            "ai_price":        ai_price,
            "currency":        "INR",
            "currency_symbol": "₹",
            "discount_pct":    discount,
            "savings":         savings,
            "ml_powered":      _pricing_pkl is not None,
            "factors": {
                "demand_score":      round(float(demand_score), 2),
                "demand_multiplier": round(float(demand_mult), 3),
                "stock_multiplier":  round(float(stock_mult), 3),
                "time_multiplier":   round(float(time_mult), 3),
                "stock_level":       stock,
            },
            "competitor_prices": comp_prices,
            "recommendation": "BUY NOW" if demand_score > 0.85 else ("GOOD DEAL" if ai_price < base else "FAIR PRICE"),
        }


class RecommendationEngine:
    """Product recommendations using SVD Matrix Factorization or hybrid scoring fallback."""

    def _svd_scores(self, viewed: set) -> Dict[int, float]:
        """Compute SVD-based recommendation scores for all products."""
        item_factors = _reco_pkl["item_factors"]   # shape (n_products, n_components)
        product_enc  = _reco_pkl["product_encoder"]
        # Build a pseudo-user vector as mean of viewed item factors (cold start)
        try:
            viewed_ids   = [pid for pid in viewed if pid is not None]
            viewed_enc   = []
            for pid in viewed_ids:
                if str(pid) in product_enc.classes_ or pid in product_enc.classes_:
                    idx = product_enc.transform([pid])[0]
                    viewed_enc.append(idx)
            if viewed_enc:
                user_vec = item_factors[viewed_enc].mean(axis=0)
            else:
                user_vec = item_factors.mean(axis=0)
            scores = item_factors @ user_vec   # dot product → affinity score for each product
            product_ids = product_enc.classes_
            return {int(product_ids[i]): float(scores[i]) for i in range(len(product_ids))}
        except Exception:
            return {}

    def get_recommendations(self, user: dict, algorithm: str = "hybrid", n: int = 8) -> List[dict]:
        affinities = user.get("affinities", {})
        viewed     = set(user.get("session_path", []))

        # Try SVD-based scoring for collaborative/hybrid algorithms
        svd_scores: Dict[int, float] = {}
        if _reco_pkl is not None and algorithm in ("collaborative", "hybrid"):
            svd_scores = self._svd_scores(viewed)

        scored = []
        for p in PRODUCTS:
            cat_score    = affinities.get(p["category"], 0.1)
            demand_score = p["demand"] / 100
            viewed_bonus = 0.2 if p["id"] in viewed else 0
            svd_score    = svd_scores.get(p["id"], 0.0)

            if algorithm == "collaborative" and svd_scores:
                # ✅ Real ML: pure SVD collaborative filtering
                score = svd_score * 0.8 + demand_score * 0.2
            elif algorithm == "content":
                score = cat_score * 0.9 + random.uniform(0, 0.1)
            elif algorithm == "popularity":
                score = demand_score * 0.8 + (p["reviews"] / 10000) * 0.2
            elif svd_scores:
                # ✅ Real ML: hybrid — SVD + affinity + demand
                score = svd_score * 0.4 + cat_score * 0.35 + demand_score * 0.2 + (p["reviews"] / 10000) * 0.05
            else:
                # 🔄 Rule-based fallback
                score = cat_score * 0.5 + demand_score * 0.3 + (p["reviews"] / 10000) * 0.2

            score += viewed_bonus + random.uniform(0, 0.05)
            pricing  = pricing_model.calculate_dynamic_price(p)

            scored.append({
                **p,
                "score":          float(score),
                "ai_price":       pricing["ai_price"],
                "discount_pct":   pricing["discount_pct"],
                "recommendation": pricing["recommendation"],
                "ml_powered":     _reco_pkl is not None,
                "reason":         f"{'Trending in ' + p['category'] if demand_score > 0.8 else 'Based on your preferences'}",
            })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:n]


class IntentClassifier:
    """User purchase intent classification using trained Random Forest."""

    def classify(self, events: List[dict]) -> dict:
        if not events:
            return {"intent": "browsing", "confidence": 0.5, "next_action": "Show popular products"}

        event_types  = [e.get("type", e.get("event_type", "")) for e in events[-15:]]
        cart_events  = sum(1 for t in event_types if "cart"   in t)
        view_events  = sum(1 for t in event_types if "view"   in t)
        unique_prods = len(set(e.get("product_id") for e in events if e.get("product_id")))
        session_min  = max(1, len(events) // 2)
        has_searched = int(any("search" in str(e).lower() for e in events))

        if _intent_pkl is not None:
            # ✅ Real ML inference
            model    = _intent_pkl["model"]
            features = [[cart_events, view_events, unique_prods, session_min, has_searched]]
            intent   = str(model.predict(features)[0])
            proba    = model.predict_proba(features)[0]
            conf     = float(max(proba))
        else:
            # 🔄 Rule-based fallback
            if cart_events > 2:   intent, conf = "high_intent", min(0.95, 0.6 + cart_events * 0.1)
            elif view_events > 3: intent, conf = "research",    min(0.90, 0.5 + view_events * 0.08)
            else:                 intent, conf = "browsing",    0.65

        next_actions = {
            "high_intent": "Show discount popup to close the sale",
            "research":    "Display comparison table and reviews",
            "browsing":    "Recommend trending products in viewed categories",
        }
        return {
            "intent":     intent,
            "confidence": round(conf, 3),
            "ml_powered": _intent_pkl is not None,
            "signals":    {"cart_events": int(cart_events), "view_events": int(view_events),
                           "unique_products": unique_prods},
            "next_action": next_actions.get(intent, "Show popular products"),
        }

pricing_model     = DemandPricingModel()
reco_engine       = RecommendationEngine()
intent_classifier = IntentClassifier()

# ── Pydantic Models ────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class PricingRequest(BaseModel):
    product_id: Optional[int] = None
    user_segment: Optional[str] = "regular"
    demand_override: Optional[float] = None
    context: Optional[dict] = {}

class BehaviorEvent(BaseModel):
    type: Optional[str] = None
    event_type: Optional[str] = None
    product_id: Optional[int] = None
    category: Optional[str] = None
    user_id: Optional[str] = None
    metadata: Optional[dict] = {}

class AdminPriceUpdate(BaseModel):
    price: float

class AdminProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    stock: Optional[int] = None
    price: Optional[float] = None
    base_price: Optional[float] = None

# ── WebSocket Manager ──────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []
    
    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
    
    def disconnect(self, ws: WebSocket):
        self.active.discard(ws) if hasattr(self.active, 'discard') else None
        if ws in self.active:
            self.active.remove(ws)
    
    async def broadcast(self, data: dict):
        msg = json.dumps(data)
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(msg)
            except:
                dead.append(ws)
        for ws in dead:
            if ws in self.active:
                self.active.remove(ws)

manager = ConnectionManager()

# ── Auth Routes ────────────────────────────────────────────────────────────────
@app.post("/api/auth/register")
def register(req: RegisterRequest):
    if req.email in USERS_DB:
        raise HTTPException(400, "Email already registered")
    user = {
        "id": f"usr_{py_secrets.token_hex(6)}",
        "name": req.name,
        "email": req.email,
        "password_hash": hash_password(req.password),
        "segment": "regular",
        "is_admin": False,
        "created_at": datetime.now().isoformat(),
        "cart": [],
        "wishlist": [],
        "affinities": {"electronics": 0.3, "audio": 0.3, "gaming": 0.3, "fashion": 0.2, "sports": 0.2, "home": 0.2},
        "session_path": [],
        "session_events": [],
        "total_purchases": 0,
        "total_spent": 0.0,
    }
    USERS_DB[req.email] = user
    token = create_token(req.email)
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"access_token": token, "token_type": "bearer", "user": safe_user}

@app.post("/api/auth/login")
def login(req: LoginRequest):
    user = USERS_DB.get(req.email)
    if not user or not verify_password(req.password, user.get("password_hash", "")):
        raise HTTPException(401, "Invalid email or password")
    token = create_token(req.email)
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"access_token": token, "token_type": "bearer", "user": safe_user}

@app.get("/api/auth/me")
def get_me(current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Not authenticated")
    return {k: v for k, v in current_user.items() if k != "password_hash"}

# ── Products Routes ────────────────────────────────────────────────────────────
@app.get("/api/products")
def get_products(category: Optional[str] = None, search: Optional[str] = None, sort: Optional[str] = None):
    prods = list(PRODUCTS)
    if category and category != "all":
        prods = [p for p in prods if p["category"] == category]
    if search:
        s = search.lower()
        prods = [p for p in prods if s in p["name"].lower() or s in p.get("description","").lower() or any(s in t for t in p.get("tags",[]))]
    if sort == "price_asc":
        prods.sort(key=lambda x: x["price"])
    elif sort == "price_desc":
        prods.sort(key=lambda x: x["price"], reverse=True)
    elif sort == "rating":
        prods.sort(key=lambda x: x["rating"], reverse=True)
    elif sort == "demand":
        prods.sort(key=lambda x: x["demand"], reverse=True)
    return {"products": prods, "total": len(prods), "currency": "INR", "currency_symbol": "₹"}

@app.get("/api/products/{product_id}")
def get_product(product_id: int):
    p = next((x for x in PRODUCTS if x["id"] == product_id), None)
    if not p:
        raise HTTPException(404, "Product not found")
    return p

@app.post("/api/products/{product_id}/price")
def get_dynamic_price(product_id: int, req: Optional[PricingRequest] = None):
    p = next((x for x in PRODUCTS if x["id"] == product_id), None)
    if not p:
        raise HTTPException(404, "Product not found")
    result = pricing_model.calculate_dynamic_price(p, (req.context if req else {}))
    live_state["price_updates"] += 1
    return result

# ── Admin Routes ───────────────────────────────────────────────────────────────
@app.get("/api/admin/products")
def admin_get_products(admin=Depends(require_admin)):
    return {"products": PRODUCTS, "total": len(PRODUCTS)}

@app.put("/api/admin/products/{product_id}/price")
def admin_update_price(product_id: int, req: AdminPriceUpdate, admin=Depends(require_admin)):
    p = next((x for x in PRODUCTS if x["id"] == product_id), None)
    if not p:
        raise HTTPException(404, "Product not found")
    old_price = p["price"]
    p["price"] = round(float(req.price), 2)
    p["base_price"] = round(float(req.price), 2)
    live_state["price_updates"] += 1
    return {"success": True, "product_id": product_id, "old_price": old_price, "new_price": p["price"], "currency": "INR"}

@app.put("/api/admin/products/{product_id}")
def admin_update_product(product_id: int, req: AdminProductUpdate, admin=Depends(require_admin)):
    p = next((x for x in PRODUCTS if x["id"] == product_id), None)
    if not p:
        raise HTTPException(404, "Product not found")
    if req.name is not None:
        p["name"] = req.name
    if req.description is not None:
        p["description"] = req.description
    if req.stock is not None:
        p["stock"] = req.stock
    if req.price is not None:
        p["price"] = round(float(req.price), 2)
        p["base_price"] = round(float(req.price), 2)
    return {"success": True, "product": p}

@app.post("/api/admin/products/{product_id}/image")
async def admin_upload_image(product_id: int, file: UploadFile = File(...), admin=Depends(require_admin)):
    p = next((x for x in PRODUCTS if x["id"] == product_id), None)
    if not p:
        raise HTTPException(404, "Product not found")
    
    # Validate file type
    allowed = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed:
        raise HTTPException(400, f"File type {file.content_type} not allowed. Use JPEG, PNG, or WebP.")
    
    # Save file
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"product_{product_id}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    # Update product image URL
    image_url = f"/uploads/{filename}"
    p["image"] = image_url
    
    return {"success": True, "product_id": product_id, "image_url": image_url}

@app.get("/api/admin/users")
def admin_get_users(admin=Depends(require_admin)):
    users = [{k: v for k, v in u.items() if k != "password_hash"} for u in USERS_DB.values()]
    return {"users": users, "total": len(users)}

@app.put("/api/admin/users/{email}/promote")
def admin_promote_user(email: str, admin=Depends(require_admin)):
    user = USERS_DB.get(email)
    if not user:
        raise HTTPException(404, "User not found")
    user["is_admin"] = True
    return {"success": True, "message": f"{email} promoted to admin"}

# ── Admin: Add Product ─────────────────────────────────────────────────────
@app.post("/api/admin/products")
def admin_add_product(data: dict, admin=Depends(require_admin)):
    new_id = max(p["id"] for p in PRODUCTS) + 1
    usd_to_inr = 83.5
    price_inr = float(data.get("price", 0))
    cost_inr = round(price_inr * 0.55, 2)
    new_product = {
        "id": new_id,
        "name": data.get("name", "New Product"),
        "emoji": data.get("emoji", "📦"),
        "category": data.get("category", "other"),
        "base_price": price_inr,
        "cost": cost_inr,
        "price": price_inr,
        "stock": int(data.get("stock", 50)),
        "demand": float(data.get("demand", 0.5)),
        "rating": float(data.get("rating", 4.0)),
        "reviews": int(data.get("reviews", 0)),
        "tags": data.get("tags", []),
        "description": data.get("description", ""),
        "image": data.get("image", ""),
        "brand": data.get("brand", ""),
        "competitor_prices": {
            "Amazon": round(price_inr * 1.08, 2),
            "Flipkart": round(price_inr * 1.06, 2),
            "Croma": round(price_inr * 1.04, 2),
        },
    }
    PRODUCTS.append(new_product)
    return {"success": True, "product": new_product, "message": f"Product '{new_product['name']}' added successfully"}

# ── Admin: Delete Product ──────────────────────────────────────────────────
@app.delete("/api/admin/products/{product_id}")
def admin_delete_product(product_id: int, admin=Depends(require_admin)):
    global PRODUCTS
    original_len = len(PRODUCTS)
    PRODUCTS = [p for p in PRODUCTS if p["id"] != product_id]
    if len(PRODUCTS) == original_len:
        raise HTTPException(404, "Product not found")
    return {"success": True, "message": f"Product {product_id} deleted successfully", "total_products": len(PRODUCTS)}

# ── Admin: Update Product Stock ────────────────────────────────────────────
@app.put("/api/admin/products/{product_id}/stock")
def admin_update_stock(product_id: int, data: dict, admin=Depends(require_admin)):
    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if not product:
        raise HTTPException(404, "Product not found")
    old_stock = product["stock"]
    product["stock"] = int(data.get("stock", old_stock))
    return {"success": True, "product_id": product_id, "old_stock": old_stock, "new_stock": product["stock"]}

# ── Admin: Full Product Update ─────────────────────────────────────────────
@app.put("/api/admin/products/{product_id}/full")
def admin_full_update(product_id: int, data: dict, admin=Depends(require_admin)):
    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if not product:
        raise HTTPException(404, "Product not found")
    updatable = ["name", "description", "category", "brand", "emoji", "stock", "demand", "rating", "image", "tags"]
    for field in updatable:
        if field in data:
            product[field] = data[field]
    if "price" in data:
        product["price"] = float(data["price"])
        product["base_price"] = float(data["price"])
        product["competitor_prices"] = {
            "Amazon": round(float(data["price"]) * 1.08, 2),
            "Flipkart": round(float(data["price"]) * 1.06, 2),
            "Croma": round(float(data["price"]) * 1.04, 2),
        }
    return {"success": True, "product": product, "message": f"Product '{product['name']}' updated successfully"}

# ── Events Routes ──────────────────────────────────────────────────────────────
@app.post("/api/events")
async def log_event(event: BehaviorEvent, current_user=Depends(get_current_user)):
    event_type = event.type or event.event_type or "view"
    evt = {
        "type": event_type,
        "product_id": event.product_id,
        "category": event.category,
        "user_id": current_user.get("id") if current_user else "anonymous",
        "timestamp": datetime.now().isoformat(),
        "metadata": event.metadata or {},
    }
    EVENTS_LOG.append(evt)
    if len(EVENTS_LOG) > 1000:
        EVENTS_LOG.pop(0)
    live_state["total_events"] += 1
    
    if current_user and event.product_id:
        current_user.setdefault("session_path", [])
        if event.product_id not in current_user["session_path"]:
            current_user["session_path"].append(event.product_id)
        current_user.setdefault("session_events", []).append(evt)
    
    await manager.broadcast({
        "type": "new_event",
        "event": evt,
        "live_state": {k: v for k, v in live_state.items()},
    })
    return {"status": "logged"}

@app.get("/api/events/stream")
def get_recent_events():
    return {"events": EVENTS_LOG[-50:], "total": len(EVENTS_LOG)}

# ── Recommendations ────────────────────────────────────────────────────────────
@app.get("/api/recommendations")
def get_recommendations(user_id: Optional[str] = None, algorithm: Optional[str] = "hybrid", current_user=Depends(get_current_user)):
    user = current_user or {
        "affinities": {"electronics": 0.6, "audio": 0.5, "gaming": 0.4, "fashion": 0.3, "sports": 0.2, "home": 0.2},
        "session_path": [],
    }
    recos = reco_engine.get_recommendations(user, algorithm or "hybrid")
    return {"recommendations": recos, "algorithm": algorithm, "count": len(recos)}

# ── Dashboard ──────────────────────────────────────────────────────────────────
@app.get("/api/dashboard/metrics")
def get_dashboard_metrics():
    hours = list(range(24))
    time_series = [
        {
            "hour": f"{h:02d}:00",
            "revenue": round(random.uniform(20000, 120000) * (1.5 if 18 <= h <= 22 else 1.0), 0),
            "sessions": random.randint(80, 600),
            "conversions": random.randint(5, 45),
        }
        for h in hours
    ]
    
    categories = list(set(p["category"] for p in PRODUCTS))
    category_demand = [
        {
            "category": cat,
            "demand": round(sum(p["demand"] for p in PRODUCTS if p["category"] == cat) / max(1, sum(1 for p in PRODUCTS if p["category"] == cat)), 1),
            "revenue": round(sum(p["price"] * random.randint(1, 10) for p in PRODUCTS if p["category"] == cat), 0),
            "products": sum(1 for p in PRODUCTS if p["category"] == cat),
        }
        for cat in categories
    ]
    
    return {
        "live": {
            "active_users": live_state["active_users"] + random.randint(-3, 3),
            "revenue_today": round(live_state["revenue_today"] + random.uniform(-500, 500), 2),
            "orders_today": live_state["orders_today"],
            "conversion_rate": round(live_state["conversion_rate"] + random.uniform(-0.2, 0.2), 2),
            "price_updates": live_state["price_updates"],
            "total_events": live_state["total_events"],
        },
        "kpis": {
            "avg_order_value": round(sum(p["price"] for p in PRODUCTS) / len(PRODUCTS) * 0.8, 0),
            "ml_confidence": 93.2,
            "cart_abandonment": 68.4,
            "return_rate": 4.2,
        },
        "time_series": time_series,
        "recent_events": EVENTS_LOG[-15:],
        "category_demand": category_demand,
        "model_health": {
            "pricing_model": {"accuracy": 94.2, "last_trained": "2h ago", "status": "healthy"},
            "recommendation_model": {"accuracy": 89.7, "last_trained": "6h ago", "status": "healthy"},
            "intent_classifier": {"accuracy": 91.4, "last_trained": "1d ago", "status": "healthy"},
        },
        "currency": "INR",
        "currency_symbol": "₹",
    }

# ── Cart Routes ────────────────────────────────────────────────────────────────
@app.get("/api/cart")
def get_cart(current_user=Depends(get_current_user)):
    if not current_user:
        return {"items": [], "total": 0, "count": 0, "currency": "INR"}
    cart = current_user.get("cart", [])
    total = sum(item["price"] * item.get("qty", 1) for item in cart)
    return {"items": cart, "total": round(total, 2), "count": sum(i.get("qty", 1) for i in cart), "currency": "INR", "currency_symbol": "₹"}

@app.post("/api/cart/add/{product_id}")
def add_to_cart(product_id: int, current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Please sign in to add items to cart")
    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if not product:
        raise HTTPException(404, "Product not found")
    cart = current_user.setdefault("cart", [])
    existing = next((i for i in cart if i["id"] == product_id), None)
    if existing:
        existing["qty"] = existing.get("qty", 1) + 1
    else:
        # Use dynamic price
        pricing = pricing_model.calculate_dynamic_price(product)
        cart.append({
            "id": product_id,
            "name": product["name"],
            "emoji": product.get("emoji", "🛍️"),
            "image": product.get("image", ""),
            "price": pricing["ai_price"],
            "base_price": product["base_price"],
            "qty": 1,
            "category": product["category"],
        })
    total = sum(i["price"] * i.get("qty", 1) for i in cart)
    return {
        "cart": cart,
        "total": round(total, 2),
        "count": sum(i.get("qty", 1) for i in cart),
        "message": f"{product['name']} added to cart",
        "currency": "INR",
        "currency_symbol": "₹",
    }

@app.delete("/api/cart/remove/{product_id}")
def remove_from_cart(product_id: int, current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Login required")
    cart = current_user.get("cart", [])
    current_user["cart"] = [i for i in cart if i["id"] != product_id]
    total = sum(i["price"] * i.get("qty", 1) for i in current_user["cart"])
    return {
        "cart": current_user["cart"],
        "total": round(total, 2),
        "count": sum(i.get("qty", 1) for i in current_user["cart"]),
        "currency": "INR",
    }

@app.post("/api/cart/checkout")
def checkout(current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Login required")
    cart = current_user.get("cart", [])
    if not cart:
        raise HTTPException(400, "Cart is empty")
    total = sum(i["price"] * i.get("qty", 1) for i in cart)
    order_id = f"ORD-{random.randint(10000, 99999)}"
    current_user["total_purchases"] = current_user.get("total_purchases", 0) + len(cart)
    current_user["total_spent"] = current_user.get("total_spent", 0) + total
    current_user["cart"] = []
    live_state["orders_today"] += 1
    live_state["revenue_today"] += total
    return {
        "message": f"🎉 Order {order_id} placed successfully!",
        "order_id": order_id,
        "total": round(total, 2),
        "items_count": len(cart),
        "currency": "INR",
        "currency_symbol": "₹",
    }

# ── Wishlist Routes ────────────────────────────────────────────────────────────
@app.post("/api/wishlist/toggle/{product_id}")
def toggle_wishlist(product_id: int, current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(401, "Login required")
    wishlist = current_user.setdefault("wishlist", [])
    if product_id in wishlist:
        wishlist.remove(product_id)
        return {"action": "removed", "wishlist": wishlist}
    wishlist.append(product_id)
    return {"action": "added", "wishlist": wishlist}

@app.get("/api/wishlist")
def get_wishlist(current_user=Depends(get_current_user)):
    if not current_user:
        return {"items": []}
    wishlist_ids = current_user.get("wishlist", [])
    items = [p for p in PRODUCTS if p["id"] in wishlist_ids]
    return {"items": items}

# ── A/B Testing ────────────────────────────────────────────────────────────────
@app.get("/api/ab-tests")
def get_ab_tests():
    return {
        "tests": [
            {
                "id": "test_001",
                "name": "Dynamic Discount Messaging",
                "status": "running",
                "hypothesis": "Showing AI savings % increases click-through by 15%",
                "metric": "Click-through Rate",
                "start_date": "2025-01-10",
                "traffic_split": 50,
                "variants": [
                    {"id": "control", "name": "Control: Static Price", "visitors": 4821, "conversions": 312,
                     "revenue": 4019270, "avg_order_value": 12882, "bounce_rate": 42.1, "time_on_page": 68,
                     "conversion_rate": 6.47, "significance": None, "color": "#6366f1"},
                    {"id": "variant_a", "name": "Variant A: AI Badge", "visitors": 4903, "conversions": 401,
                     "revenue": 5270440, "avg_order_value": 13143, "bounce_rate": 36.8, "time_on_page": 84,
                     "conversion_rate": 8.18, "significance": 97.3, "color": "#10b981"},
                ],
                "winner": "variant_a",
                "lift": 26.4,
            },
            {
                "id": "test_002",
                "name": "Urgency Timer Display",
                "status": "running",
                "hypothesis": "Countdown timer for limited-time prices boosts immediate purchase",
                "metric": "Immediate Purchase Rate",
                "start_date": "2025-01-15",
                "traffic_split": 33,
                "variants": [
                    {"id": "control", "name": "Control: No Timer", "visitors": 3210, "conversions": 198,
                     "revenue": 2568570, "avg_order_value": 12972, "bounce_rate": 44.2, "time_on_page": 62,
                     "conversion_rate": 6.17, "significance": None, "color": "#6366f1"},
                    {"id": "variant_b", "name": "Variant B: Countdown", "visitors": 3198, "conversions": 271,
                     "revenue": 3505860, "avg_order_value": 12937, "bounce_rate": 38.1, "time_on_page": 79,
                     "conversion_rate": 8.47, "significance": 99.1, "color": "#f59e0b"},
                ],
                "winner": None,
                "lift": 37.3,
            },
            {
                "id": "test_003",
                "name": "Personalized Homepage Layout",
                "status": "completed",
                "hypothesis": "AI-personalized layout improves session revenue by 30%",
                "metric": "Session Revenue",
                "start_date": "2024-12-01",
                "traffic_split": 50,
                "variants": [
                    {"id": "control", "name": "Control: Category Grid", "visitors": 8400, "conversions": 638,
                     "revenue": 8214300, "avg_order_value": 12874, "bounce_rate": 48.2, "time_on_page": 55,
                     "conversion_rate": 7.6, "significance": None, "color": "#6366f1"},
                    {"id": "variant_a", "name": "Variant A: AI Personalized", "visitors": 8521, "conversions": 1116,
                     "revenue": 15776430, "avg_order_value": 14136, "bounce_rate": 31.4, "time_on_page": 92,
                     "conversion_rate": 13.1, "significance": 99.8, "color": "#10b981"},
                ],
                "winner": "variant_a",
                "lift": 72.4,
            },
        ]
    }

# ── Fairness Audit ─────────────────────────────────────────────────────────────
@app.get("/api/fairness/audit")
def get_fairness_audit():
    return {
        "overall_score": 91,
        "last_audit": datetime.now().isoformat(),
        "currency": "INR",
        "scores": {
            "demographic_parity": 88,
            "price_equity": 93,
            "recommendation_diversity": 89,
            "transparency": 95,
            "intent_respect": 94,
            "confusion_sensitivity": 87,
        },
        "demographic_parity": {
            "score": 0.97,
            "segments": {
                "age_18_25": {"avg_price_ratio": 0.98, "status": "passing"},
                "age_26_40": {"avg_price_ratio": 1.0, "status": "passing"},
                "age_41_60": {"avg_price_ratio": 1.02, "status": "passing"},
                "gender_male": {"avg_price_ratio": 1.02, "status": "passing"},
                "gender_female": {"avg_price_ratio": 1.0, "status": "passing"},
                "region_urban": {"avg_price_ratio": 0.99, "status": "passing"},
                "region_rural": {"avg_price_ratio": 1.0, "status": "passing"},
            }
        },
        "alerts": [
            {"type": "success", "category": "Price Transparency", "message": "All dynamic price factors are logged and auditable. Users can view pricing rationale on demand."},
            {"type": "warning", "category": "Group Disparity", "message": "New users receive 35% lower personalized discounts than premium members. Consider equity-adjusted discount floors."},
            {"type": "info", "category": "A/B Test Fairness", "message": "All experiments use stratified random sampling to ensure equal demographic representation."},
            {"type": "success", "category": "Model Audit", "message": "Recommendation model shows no statistically significant bias across gender or age segments (p > 0.05)."},
        ],
    }

# ── Intent API ─────────────────────────────────────────────────────────────────
@app.get("/api/intent/{user_id}")
def get_intent(user_id: str, current_user=Depends(get_current_user)):
    events = current_user.get("session_events", []) if current_user else []
    return intent_classifier.classify(events)

# ── Health Check ───────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "users": len(USERS_DB),
        "events": len(EVENTS_LOG),
        "active_users": live_state["active_users"],
        "version": "2.0.0",
        "currency": "INR",
    }

# ── WebSocket ──────────────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await websocket.send_text(json.dumps({
            "type": "connected",
            "message": "FutureCart AI Live Feed connected",
            "live_state": live_state,
        }))
        while True:
            live_state["active_users"] = max(10, live_state["active_users"] + random.randint(-2, 3))
            live_state["revenue_today"] += random.uniform(0, 2000)
            
            # Random price update event
            if random.random() > 0.7:
                prod = random.choice(PRODUCTS)
                pricing = pricing_model.calculate_dynamic_price(prod)
                await manager.broadcast({
                    "type": "price_update",
                    "product_id": prod["id"],
                    "product_name": prod["name"],
                    "old_price": prod["price"],
                    "new_price": pricing["ai_price"],
                    "currency": "INR",
                    "currency_symbol": "₹",
                    "timestamp": datetime.now().isoformat(),
                })
                live_state["price_updates"] += 1
            
            await manager.broadcast({
                "type": "metrics_update",
                "active_users": live_state["active_users"],
                "revenue_today": round(live_state["revenue_today"], 2),
                "orders_today": live_state["orders_today"],
                "conversion_rate": round(live_state["conversion_rate"] + random.uniform(-0.1, 0.1), 2),
                "price_updates": live_state["price_updates"],
                "currency": "INR",
            })
            await asyncio.sleep(4)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

# ── Startup ────────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    # Seed demo user (regular)
    demo_pass = hash_password("demo123")
    USERS_DB["demo@futurecart.ai"] = {
        "id": "usr_demo",
        "name": "Demo User",
        "email": "demo@futurecart.ai",
        "password_hash": demo_pass,
        "segment": "premium",
        "is_admin": False,
        "created_at": datetime.now().isoformat(),
        "cart": [],
        "wishlist": [],
        "affinities": {"electronics": 0.85, "audio": 0.72, "gaming": 0.4, "fashion": 0.2, "sports": 0.15, "home": 0.1},
        "session_events": [
            {"type": "view", "product_id": 1, "category": "electronics", "time_on_page": 45},
            {"type": "view", "product_id": 5, "category": "electronics", "time_on_page": 30},
            {"type": "cart", "product_id": 3, "category": "audio", "time_on_page": 60},
            {"type": "search", "search_query": "wireless earbuds", "time_on_page": 10},
            {"type": "view", "product_id": 9, "category": "audio", "time_on_page": 55},
        ],
        "session_path": [1, 5, 3, 9],
        "total_purchases": 7,
        "total_spent": 320640.0,
    }
    # Seed admin user
    admin_pass = hash_password("admin123")
    USERS_DB["admin@futurecart.ai"] = {
        "id": "usr_admin",
        "name": "Admin",
        "email": "admin@futurecart.ai",
        "password_hash": admin_pass,
        "segment": "admin",
        "is_admin": True,
        "created_at": datetime.now().isoformat(),
        "cart": [],
        "wishlist": [],
        "affinities": {},
        "session_events": [],
        "session_path": [],
        "total_purchases": 0,
        "total_spent": 0.0,
    }

# ── Static File Serving (must be last) ────────────────────────────────────────
FRONTEND_DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend', 'dist')

# Serve uploaded product images
if os.path.exists(UPLOAD_DIR):
    app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

if os.path.exists(FRONTEND_DIST):
    assets_dir = os.path.join(FRONTEND_DIST, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    async def serve_root():
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Don't intercept API or WS routes
        if (full_path.startswith("api/") or full_path == "api"
                or full_path == "ws" or full_path.startswith("ws/")
                or full_path.startswith("uploads/")):
            raise HTTPException(404, "Not found")
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
# ── Run Server ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
