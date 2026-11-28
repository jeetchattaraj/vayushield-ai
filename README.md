# 🛡️ VayuShield AI — Urban Air Quality Assistant

🚀 **Live Demo:** [Try VayuShield AI here](https://vayushield-ai.streamlit.app/)

**VayuShield AI** is a GenAI-powered assistant built for **PromptWars Challenge 6** to help families and urban communities navigate severe winter smog and air pollution. It delivers hyper-practical, low-emission daily routines, indoor air quality hacks, and sustainable alternatives—while clearly explaining the direct health and environmental impact of every choice.

## ✨ Key Features
- **Location & Household Profiling:** Tailors plans based on City, local AQI (50–500+), vulnerable family members (kids, senior citizens, asthma patients, pets), commute mode, and budget preference.
- **Low-Emission Daily Routine:** Time-blocked schedule (Morning, Afternoon, Evening, Night) optimized around smog inversion and safe ventilation windows.
- **Indoor Air Quality Hacks:** Practical Zero-Cost, DIY, and gadget-based solutions to lower indoor PM2.5.
- **Sustainable Swaps & Impact Breakdown:** Side-by-side habit swaps with clear health and weekly CO₂ reduction impact.
- **Community / RWA Advisory & AI Q&A:** Ready-to-share WhatsApp/RWA neighborhood message plus an interactive follow-up assistant.
- **PDF Action Plan Export:** One-click downloadable family action plan (`fpdf2`).

## 🛠️ Tech Stack
- **Frontend & Deployment:** Streamlit
- **AI Engine:** Google Gemini (`gemini-2.5-flash`) with Pydantic structured JSON outputs
- **PDF Generation:** `fpdf2`
- **Testing & CI:** `pytest` + GitHub Actions

## 🚀 Local Setup
```bash
git clone https://github.com/jeetchattaraj/vayushield-ai.git
cd vayushield-ai
pip install -r requirements.txt
