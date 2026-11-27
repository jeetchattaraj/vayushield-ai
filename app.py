import os
import json
import streamlit as st
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from fpdf import FPDF

# --- Page Configuration ---
st.set_page_config(
    page_title="VayuShield AI | Urban Air Quality Assistant",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom Styling ---
st.markdown(
    """
    <style>
    .metric-card {
        background-color: #1E2530;
        padding: 18px;
        border-radius: 12px;
        border-left: 5px solid #4CAF50;
        margin-bottom: 12px;
    }
    .hack-card {
        background-color: #161B22;
        padding: 16px;
        border-radius: 10px;
        border: 1px solid #30363D;
        margin-bottom: 12px;
    }
    .impact-badge {
        background-color: #1B4332;
        color: #D8F3DC;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
        margin-top: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- Pydantic Schema for Structured Output ---
class RoutineSlot(BaseModel):
    time_window: str = Field(description="e.g., 6:00 AM - 9:00 AM")
    recommended_action: str = Field(description="Specific low-emission & low-exposure routine step")
    direct_impact: str = Field(description="Clear explanation of health or emission impact")


class IndoorHack(BaseModel):
    title: str = Field(description="Short title of the indoor air quality hack")
    budget_tier: str = Field(description="Zero-Cost / DIY / Low-Cost / Appliance")
    instructions: str = Field(description="Step-by-step practical guide")
    direct_impact: str = Field(description="How this directly reduces indoor PM2.5 or toxins")


class SustainableSwap(BaseModel):
    current_habit: str = Field(description="User's current high-emission or high-exposure habit")
    sustainable_alternative: str = Field(description="Practical eco-friendly alternative")
    health_impact: str = Field(description="Direct benefit to family health")
    environmental_impact: str = Field(description="Quantified or clear CO2/pollution reduction")


class AirQualityPlan(BaseModel):
    risk_level: str = Field(description="One of: Moderate, Poor, Very Poor, Severe")
    summary_advice: str = Field(description="2-3 sentence executive summary tailored to the family")
    estimated_exposure_drop_pct: int = Field(description="Estimated percentage drop in PM2.5 exposure (10 to 80)")
    estimated_weekly_co2_saved_kg: float = Field(description="Estimated weekly CO2 saved in kg")
    daily_routine: list[RoutineSlot] = Field(description="4 time-blocked slots: Morning, Afternoon, Evening, Night")
    indoor_hacks: list[IndoorHack] = Field(description="4-5 tailored indoor air quality hacks")
    sustainable_swaps: list[SustainableSwap] = Field(description="4 personalized habit swaps with clear impact")
    community_advisory: str = Field(description="Short, ready-to-share WhatsApp/RWA message for neighbors")


# --- Helper Functions ---
def get_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"].strip()
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_genai_client(api_key: str):
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )

import time

MODELS_TO_TRY = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]


def generate_with_fallback(client, contents, config=None):
    last_error = None
    for model_name in MODELS_TO_TRY:
        for _ in range(2):
            try:
                return client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
            except Exception as e:
                last_error = e
                err_str = str(e)
                if "404" in err_str:
                    break  # Skip unavailable model and try next
                if "503" in err_str or "429" in err_str:
                    time.sleep(1.5)
                    continue
                raise e
    raise last_error

def clean_pdf_text(text: str) -> str:
    replacements = {
        "—": "-",
        "–": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "₂": "2",
        "₃": "3",
        "₹": "Rs.",
        "•": "-",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "ignore").decode("latin-1")


def generate_pdf(plan: AirQualityPlan, city: str, aqi: int) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def write_block(text: str, style: str = "", size: int = 10, h: int = 6):
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(pdf.epw, h, clean_pdf_text(text))

    # Header
    write_block("VayuShield AI - Family Air Quality Action Plan", style="B", size=16, h=10)
    write_block(
        f"Location: {city} | Current AQI: {aqi} ({plan.risk_level}) | "
        f"Est. Exposure Drop: {plan.estimated_exposure_drop_pct}% | "
        f"Weekly CO2 Saved: {plan.estimated_weekly_co2_saved_kg} kg",
        size=10,
        h=6,
    )
    pdf.ln(4)

    # Executive Summary
    write_block("Executive Summary", style="B", size=13, h=8)
    write_block(plan.summary_advice, size=10, h=6)
    pdf.ln(4)

    # Daily Routine
    write_block("1. Low-Emission Daily Routine", style="B", size=13, h=8)
    for slot in plan.daily_routine:
        write_block(f"[{slot.time_window}] {slot.recommended_action}", style="B", size=10, h=6)
        write_block(f"Direct Impact: {slot.direct_impact}", style="I", size=9, h=5)
        pdf.ln(2)

    # Indoor Hacks
    write_block("2. Indoor Air Quality Hacks", style="B", size=13, h=8)
    for hack in plan.indoor_hacks:
        write_block(f"- {hack.title} ({hack.budget_tier})", style="B", size=10, h=6)
        write_block(f"  How: {hack.instructions}", size=9, h=5)
        write_block(f"  Impact: {hack.direct_impact}", style="I", size=9, h=5)
        pdf.ln(2)

    # Sustainable Swaps
    write_block("3. Sustainable Alternatives & Impact", style="B", size=13, h=8)
    for swap in plan.sustainable_swaps:
        write_block(f"{swap.current_habit}  -->  {swap.sustainable_alternative}", style="B", size=10, h=6)
        write_block(f"  Health Impact: {swap.health_impact}", size=9, h=5)
        write_block(f"  Environmental Impact: {swap.environmental_impact}", size=9, h=5)
        pdf.ln(2)

    # Community Advisory
    write_block("4. Community / RWA Advisory Message", style="B", size=13, h=8)
    write_block(plan.community_advisory, size=9, h=5)

    return bytes(pdf.output())

def get_aqi_color(aqi: int) -> str:
    if aqi <= 100:
        return "🟢 Good / Satisfactory"
    elif aqi <= 200:
        return "🟡 Moderate"
    elif aqi <= 300:
        return "🟠 Poor"
    elif aqi <= 400:
        return "🔴 Very Poor"
    return "🟣 Severe (Smog Alert)"


# --- Session State Init ---
if "plan" not in st.session_state:
    st.session_state.plan = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "user_context" not in st.session_state:
    st.session_state.user_context = ""


# --- Sidebar: User Profile ---
with st.sidebar:
    st.title("🛡️ VayuShield AI")
    st.caption("Smart Urban Smog & Low-Emission Assistant")
    st.divider()

    st.subheader("📍 Location & Air Quality")
    city = st.text_input("City / Locality", value="Delhi NCR")
    aqi = st.slider("Current Local AQI", min_value=50, max_value=500, value=380, step=10)
    st.caption(f"Status: **{get_aqi_color(aqi)}**")

    st.subheader("👨‍👩‍👧‍👦 Family & Health Profile")
    family_members = st.multiselect(
        "Household Members",
        ["Adults", "Young Kids (<10 yrs)", "Senior Citizens (60+)", "Asthma / Allergy Patient", "Pets"],
        default=["Adults", "Senior Citizens (60+)"],
    )

    st.subheader("🚗 Lifestyle & Commute")
    commute = st.selectbox(
        "Primary Daily Commute",
        [
            "Petrol/Diesel Car (Solo)",
            "Two-Wheeler / Scooter",
            "Metro / Public Bus",
            "Carpool / Cab",
            "Work From Home / College Campus",
        ],
    )
    outdoor_habit = st.selectbox(
        "Outdoor Routine",
        ["Early Morning Walk/Jog", "Evening Gym/Sports", "School/Office Commute Only", "Minimal Outdoor Time"],
    )
    has_purifier = st.checkbox("We own a HEPA Air Purifier", value=False)
    budget_pref = st.radio("Solution Preference", ["Zero-Cost & DIY First", "Balanced (Low-Cost + Gadgets)"])

    st.divider()
    api_key = get_api_key()
    if not api_key:
        api_key = st.text_input("Enter Gemini API Key", type="password")

    generate_btn = st.button("🚀 Generate Action Plan", type="primary", use_container_width=True)


# --- Main Header ---
st.title("🛡️ VayuShield AI: Urban Air Quality Assistant")
st.markdown(
    "Navigate severe winter smog and urban air pollution with **personalized low-emission routines**, "
    "**indoor air hacks**, and **sustainable alternatives**—backed by clear health & environmental impact."
)

# --- Generate Plan Logic ---
if generate_btn:
    if not api_key:
        st.error("Please add your `GEMINI_API_KEY` in `.streamlit/secrets.toml` or the sidebar.")
    else:
        user_context = (
            f"City/Area: {city}\n"
            f"Current AQI: {aqi}\n"
            f"Household Members: {', '.join(family_members) if family_members else 'General Adults'}\n"
            f"Primary Commute: {commute}\n"
            f"Outdoor Routine: {outdoor_habit}\n"
            f"Owns HEPA Air Purifier: {'Yes' if has_purifier else 'No'}\n"
            f"Budget Preference: {budget_pref}"
        )
        st.session_state.user_context = user_context

        prompt = f"""
        You are VayuShield AI, an expert environmental health advisor and sustainability strategist specializing in severe winter smog and urban air pollution.

        Analyze this household's profile and create a hyper-practical, locally relevant action plan:
        {user_context}

        Requirements:
        1. Daily Routine: Give 4 clear time-blocked routines (Morning, Afternoon, Evening, Night) considering thermal inversion / peak smog hours vs safer ventilation windows.
        2. Indoor Air Quality Hacks: Tailor strictly to whether they own an air purifier and their budget preference (include practical hacks like wet mopping, exhaust timing, DIY damp-cloth/ventilation scheduling, indoor plants).
        3. Sustainable Alternatives: Compare their current habits with practical eco-friendly swaps and clearly quantify or explain BOTH the direct health impact and the direct environmental/CO2 impact.
        4. Community Advisory: Write a warm, actionable WhatsApp/RWA message they can share with neighbors to encourage collective low-emission action.

        Keep advice realistic, scientifically grounded, and free of generic fluff.
        """

        with st.spinner("Analyzing local smog conditions & crafting your family action plan..."):
            try:
                client = get_genai_client(api_key)
                response = generate_with_fallback(
                    client,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=AirQualityPlan,
                        temperature=0.4,
                    ),
                )
                plan_data = AirQualityPlan.model_validate_json(response.text)
                st.session_state.plan = plan_data
                st.session_state.chat_history = []
            except Exception as e:
                st.error(f"Error generating plan: {e}")


# --- Display Dashboard ---
if st.session_state.plan:
    plan: AirQualityPlan = st.session_state.plan

    # Top KPI Row
    col1, col2, col3, col4 = st.columns([1.2, 1.2, 1.2, 1])
    with col1:
        st.metric("Smog Risk Level", plan.risk_level, f"AQI {aqi}")
    with col2:
        st.metric("Est. PM2.5 Exposure Drop", f"-{plan.estimated_exposure_drop_pct}%", "With this routine")
    with col3:
        st.metric("Est. Weekly CO₂ Saved", f"{plan.estimated_weekly_co2_saved_kg} kg", "Eco-swaps impact")
    with col4:
        pdf_bytes = generate_pdf(plan, city, aqi)
        st.download_button(
            label="📄 Download PDF Plan",
            data=pdf_bytes,
            file_name=f"VayuShield_{city.replace(' ', '_')}_Plan.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    st.info(f"**Executive Summary:** {plan.summary_advice}")

    # 4-Tab Dashboard
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "🕒 Low-Emission Routine",
            "🏠 Indoor Air Hacks",
            "🌱 Sustainable Swaps & Impact",
            "📢 Community & AI Q&A",
        ]
    )

    with tab1:
        st.subheader(f"Safe & Low-Emission Daily Schedule for {city}")
        for slot in plan.daily_routine:
            st.markdown(
                f"""
                <div class="hack-card">
                    <h4>⏰ {slot.time_window}</h4>
                    <p>{slot.recommended_action}</p>
                    <span class="impact-badge">Direct Impact: {slot.direct_impact}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab2:
        st.subheader("Practical Indoor Air Quality Hacks")
        for hack in plan.indoor_hacks:
            st.markdown(
                f"""
                <div class="hack-card">
                    <h4>🛠️ {hack.title} &nbsp; <small style="color:#8B949E;">[{hack.budget_tier}]</small></h4>
                    <p>{hack.instructions}</p>
                    <span class="impact-badge">Direct Impact: {hack.direct_impact}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab3:
        st.subheader("Sustainable Alternatives & Direct Impact Breakdown")
        for swap in plan.sustainable_swaps:
            with st.container(border=True):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(f"**❌ Current Habit:** {swap.current_habit}")
                    st.markdown(f"**✅ Sustainable Swap:** {swap.sustainable_alternative}")
                with c2:
                    st.markdown(f"**🫁 Direct Health Impact:** {swap.health_impact}")
                    st.markdown(f"**🌍 Environmental Impact:** {swap.environmental_impact}")

    with tab4:
        st.subheader("📢 Ready-to-Share RWA / Community Advisory")
        st.code(plan.community_advisory, language=None)
        st.caption("Copy and share this in your apartment, family, or college WhatsApp group.")

        st.divider()
        st.subheader("💬 Ask VayuShield AI a Follow-Up Question")
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        user_q = st.chat_input("e.g., Which N95 mask is best for kids? Or best time to open windows?")
        if user_q:
            st.session_state.chat_history.append({"role": "user", "content": user_q})
            with st.chat_message("user"):
                st.markdown(user_q)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        client = get_genai_client(api_key)
                        chat_prompt = (
                            f"You are VayuShield AI. User's profile:\n{st.session_state.user_context}\n\n"
                            f"Answer this follow-up question concisely, practically, and explain the direct health/emission impact:\n{user_q}"
                        )
                        ans = generate_with_fallback(
                            client,
                            contents=chat_prompt,
                        )
                        reply = ans.text
                        st.markdown(reply)
                        st.session_state.chat_history.append({"role": "assistant", "content": reply})
                    except Exception as e:
                        if "503" in str(e) or "429" in str(e):
                            st.warning("⏳ Gemini servers are experiencing high traffic right now. Please try again in 5–10 seconds.")
                        else:
                            st.error(f"Error: {e}")
                            
else:
    st.markdown(
        """
        ### 👈 Start by configuring your household profile in the sidebar
        1. Enter your **City & Current AQI** (default is set to Delhi NCR Winter Smog).
        2. Select your **Family Members** and **Daily Commute**.
        3. Click **Generate Action Plan** to get your personalized routine, indoor hacks, sustainable swaps, and downloadable PDF guide.
        """
    )