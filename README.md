# 🛒 FutureCart AI — Dynamic Pricing & Personalization Engine

<div align="center">

![FutureCart Banner](https://img.shields.io/badge/FutureCart-AI--Powered-6366f1?style=for-the-badge&logo=future)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React-18+-61DAFB?style=for-the-badge&logo=react)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**A high-fidelity Intelligent E-Commerce Platform featuring Dynamic AI Pricing, Real-time Personalization, and Professional Analytics.**

[Explore Features](#🚀-features) • [Installation](#📦-installation) • [Architecture](#🏗️-architecture) • [Default Credentials](#🔑-default-credentials)

</div>

---

## 🌟 Overview

**FutureCart AI** is a cutting-edge demonstration of modern FinTech and E-Commerce capabilities. It goes beyond simple "shopping" by integrating machine learning models directly into the pricing and discovery engine. The platform dynamically adjusts prices based on demand, user segment, and competitor data, while delivering a personalized catalog experience through sophisticated recommendation algorithms.

### 🎥 High-Fidelity UI/UX
Designed with a **premium "Glassmorphic" aesthetic**, the interface provides a professional, high-end experience that feels alive through subtle micro-animations and real-time state synchronization via WebSockets.

---

## 🚀 Key Features

### 💎 Intelligent Pricing (ML-Powered)
- **Gradient Boosting Regressor**: Real-time price optimization based on demand scores, stock levels, and time-of-day.
- **Competitor Benchmarking**: Automatic price anchoring against live competitor market data.
- **Fairness-Aware Logic**: Built-in guardrails to ensure pricing transparency and segment fairness.

### 🎯 Proactive Personalization
- **Matrix Factorization (SVD)**: Collaborative filtering for hyper-personalized product recommendations.
- **Intent Classification**: Random Forest model that predicts user purchase intent (Browsing vs. Research vs. High Intent) from session behavior.
- **Real-time Event Streaming**: Every interaction feeds back into the ML engine for immediate adaptation.

### 📊 Professional Dashboards
- **Live KPI Tracking**: Real-time revenue, conversion rates, and active user monitoring.
- **A/B Testing Engine**: Integrated experimentation platform with statistical significance tracking.
- **Admin Control Center**: Full-cycle product management with automated GST-ready pricing loops.

---

## 🏗️ Tech Stack

### Backend Infrastructure
- **FastAPI**: High-performance Python web framework for the core API.
- **Uvicorn**: Lightning-fast ASGI server implementation.
- **Scikit-Learn**: Powering the Pricing, Recommendation, and Intent models.
- **JWT & Passlib**: Secure, stateless authentication and salted password hashing.

### Frontend Experience
- **React 18**: Modern component-based UI architecture.
- **Vite**: Ultra-fast build tool and development server.
- **Framer Motion**: Powering premium layout transitions and micro-animations.
- **Recharts**: Sophisticated data visualization for the analytics suite.

---

## 📦 Installation & Setup

### Prerequisites
- **Python 3.11+**
- **Node.js 18+**
- **npm 9+**

### Step 1: Clone and Repository Setup
```bash
git clone https://github.com/your-username/futurecart-ai.git
cd futurecart-ai
```

### Step 2: Backend Initialization
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Frontend Initialization (Optional for Dev)
```bash
cd ../frontend
npm install
npm run build # Generates the production build served by the backend
```

---

## 🏃 Running the Application

### Singular Port Production Mode (Recommended)
The backend is configured to serve both the API and the React frontend on a single port for seamless deployment.

```bash
cd backend
python main.py
```
**Access the app at**: `http://localhost:3000`

---

## 🔑 Default Credentials

| Role | Email | Password |
|------|-------|----------|
| **Admin** | `admin@futurecart.ai` | `admin123` |
| **Demo User** | `demo@futurecart.ai` | `demo123` |

---

## 📁 Project Structure

```text
futurecart-ai/
├── backend/
│   ├── main.py          # FastAPI Core & ML Integration
│   ├── requirements.txt # Python Dependencies
│   └── uploads/         # Local Product Image Assets
├── frontend/
│   ├── src/             # React Application Logic
│   ├── dist/            # Production Build Artifacts
│   └── package.json     # Node Dependencies
└── SETUP_GUIDE.md       # Detailed technical setup
```

---

<div align="center">

**Built with ❤️ by the Debug Squad**  
*The platform for the future of intelligent commerce.*

© 2025 FutureCart AI. All prices in ₹ INR.

</div>
**Debug Squad** for educational and demonstration purposes.

---

## 📄 License

MIT License - Feel free to use this project for learning and development.

---

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the SETUP_GUIDE.md for detailed instructions
3. Ensure all prerequisites are installed correctly

---

<div align="center">

**Made with ❤️ by Debug Squad**

**© 2025 FutureCart AI. All prices in ₹ INR.**

</div>