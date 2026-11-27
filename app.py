"""VayuShield AI: Accessible Urban Air Quality Assistant built with Streamlit & Gemini."""

from html import escape
import logging
import os
from typing import Any, Dict, Final, List

import streamlit as st
from google.genai import types

from accessibility import (
    get_accessibility_css,
    render_aria_status,
    render_main_landmark_html,
    render_skip_link_html,
)
from schemas import AirQualityPlan
from services import (
    generate_pdf_report,
    generate_with_fallback,
    get_aqi_status,
    get_genai_client,
)

logger = logging.getLogger(__name__)

DEFAULT_CITY: Final[str] = "Delhi NCR"
DEFAULT_AQI: Final[int] = 500
HOUSEHOLD_OPTIONS: Final[List[str]] = [
    "Adults",
    "Senior Citizens (60+)",
    "Young Kids (<10 yrs)",
    "Asthma / Allergy Patient",
    "Pets",
]
COMMUTE_OPTIONS: Final[List[str]] = [
    "Petrol/Diesel Car (Solo)",
    "Two-Wheeler / Scooter",
    "Public Transit (Metro/Bus)",
    "Carpool / Cab",
    "Work From Home",
]
OUTDOOR_OPTIONS: Final[List[str]] = [
    "Early Morning Walk/Jog",
    "Evening Park / Sports",
    "School Drop-off / Pick-up",
    "Mostly Indoors",
]
BUDGET_OPTIONS: Final[List[str]] = [
    "Zero-Cost & DIY First",
    "Balanced (Low-Cost + Gadgets)",
]


@st.cache_resource
def get_cached_genai_client(api_key: str) -> Any:
    """Cache and reuse the Google GenAI client across Streamlit reruns."""
    return get_genai_client(api_key)


@st.cache_data
def get_cached_accessibility_css(high_contrast: bool, large_text: bool) -> str:
    """Cache generated WCAG CSS to avoid recomputing strings on every rerun."""
    return get_accessibility_css(high_contrast=high_contrast, large_text=large_text)


def get_api_key() -> str:
    """Retrieve the Gemini API key securely from Streamlit secrets or environment."""
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"])
    except Exception as exc:
        logger.debug("Streamlit secrets not configured locally: %s", exc)
    return os.environ.get("GEMINI_API_KEY", "")


def init_session_state() -> None:
    """Initialize required Streamlit session state keys."""
    defaults: Dict[str, Any] = {
        "plan": None,
        "pdf_bytes": None,
        "chat_history": [],
        "user_context": "",
        "last_city": DEFAULT_CITY,
        "last_aqi": DEFAULT_AQI,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def build_plan_prompt(profile: Dict[str, Any]) -> str:
    """Construct a structured prompt for Gemini from the user's household profile."""
    members_str = ", ".join(profile["members"]) if profile["members"] else "Adults"
    purifier_str = "Yes" if profile["has_purifier"] else "No"
    return f"""
You are VayuShield AI, an expert urban air quality, public health, and sustainability advisor.
Generate a hyper-practical, low-emission family action plan for the following household profile:

- City / Locality: {profile['city']}
- Current Local AQI: {profile['aqi']} ({profile['aqi_status']})
- Household Members: {members_str}
- Primary Daily Commute: {profile['commute']}
- Outdoor Routine: {profile['outdoor_routine']}
- Owns HEPA Air Purifier: {purifier_str}
- Solution Preference: {profile['budget_pref']}

Requirements:
1. Daily Routine: Give 4 clear time-blocked routines (Morning, Afternoon, Evening, Night) considering thermal inversion and peak smog hours.
2. Indoor Air Quality Hacks: Tailor strictly to whether they own an air purifier and their budget preference.
3. Sustainable Alternatives: Compare their current habits with practical eco-friendly swaps and clearly explain BOTH direct health and environmental/CO2 impacts.
4. Community Advisory: Write a warm, actionable WhatsApp/RWA message they can share with neighbors to encourage collective low-emission habits.

Keep advice realistic, scientifically grounded, and free of generic fluff.
"""


def render_sidebar() -> Dict[str, Any]:
    """Render the accessible configuration sidebar and return user inputs."""
    with st.sidebar:
        st.title("🛡️ VayuShield AI")
        st.caption("Smart Urban Smog & Low-Emission Assistant")

        with st.expander("♿ Accessibility Settings", expanded=False):
            high_contrast = st.toggle(
                "High Contrast Mode (WCAG AAA)",
                value=False,
                help="Switches the interface to maximum-contrast black and white colors with yellow focus borders.",
            )
            large_text = st.toggle(
                "Large Text Mode",
                value=False,
                help="Increases base font size across the dashboard for easier reading.",
            )

        st.divider()
        st.subheader("📍 Location & Air Quality")
        city = st.text_input(
            "City / Locality",
            value=DEFAULT_CITY,
            help="Enter your city or neighborhood to localize smog timing and commute advice.",
        )
        aqi = st.slider(
            "Current Local AQI",
            min_value=50,
            max_value=500,
            value=DEFAULT_AQI,
            step=10,
            help="Set your area's current Air Quality Index (50 = Good, 500 = Severe).",
        )
        aqi_status, aqi_icon = get_aqi_status(aqi)
        st.markdown(
            f"**Status:** {aqi_icon} `[{aqi_status.upper()} - AQI {aqi}]`",
            help="Color-blind-safe text indicator of current air quality severity.",
        )

        st.subheader("👨‍👩‍👧‍👦 Family & Health Profile")
        members: List[str] = st.multiselect(
            "Household Members",
            options=HOUSEHOLD_OPTIONS,
            default=HOUSEHOLD_OPTIONS,
            help="Select all groups living in your home so health precautions are personalized.",
        )

        st.subheader("🚗 Lifestyle & Commute")
        commute = st.selectbox(
            "Primary Daily Commute",
            options=COMMUTE_OPTIONS,
            help="Choose your main daily travel mode for tailored emission-reduction swaps.",
        )
        outdoor_routine = st.selectbox(
            "Outdoor Routine",
            options=OUTDOOR_OPTIONS,
            help="Helps schedule safe outdoor or indoor-alternative windows.",
        )
        has_purifier = st.checkbox(
            "We own a HEPA Air Purifier",
            value=False,
            help="Check this if you already have a HEPA air purifier at home.",
        )
        budget_pref = st.radio(
            "Solution Preference",
            options=BUDGET_OPTIONS,
            help="Choose whether to prioritize free/DIY indoor hacks or include affordable gadgets.",
        )

        st.divider()
        generate_clicked = st.button(
            "🚀 Generate Action Plan",
            type="primary",
            use_container_width=True,
            help="Generate a personalized low-emission routine, indoor hacks, sustainable swaps, and PDF guide.",
        )

    return {
        "high_contrast": high_contrast,
        "large_text": large_text,
        "city": city.strip() or DEFAULT_CITY,
        "aqi": aqi,
        "aqi_status": aqi_status,
        "members": members,
        "commute": commute,
        "outdoor_routine": outdoor_routine,
        "has_purifier": has_purifier,
        "budget_pref": budget_pref,
        "generate_clicked": generate_clicked,
    }


def render_plan_dashboard(plan: AirQualityPlan, city: str, aqi: int, api_key: str) -> None:
    """Render the 4-tab accessible action plan dashboard and follow-up Q&A."""
    col1, col2, col3, col4 = st.columns([1, 1, 1, 1.1])
    with col1:
        st.metric(
            label="Smog Risk Level",
            value=plan.smog_risk_level,
            delta=f"AQI {aqi}",
            help="Overall air pollution risk level for your household.",
        )
    with col2:
        st.metric(
            label="Est. PM2.5 Exposure Drop",
            value=plan.est_pm25_exposure_drop,
            delta="With this routine",
            help="Estimated reduction in fine particulate matter inhalation.",
        )
    with col3:
        st.metric(
            label="Est. Weekly CO₂ Saved",
            value=plan.est_weekly_co2_saved,
            delta="Eco-swaps impact",
            help="Estimated weekly carbon emission savings from adopting the suggested swaps.",
        )
    with col4:
        if st.session_state.pdf_bytes is None:
            st.session_state.pdf_bytes = generate_pdf_report(city, aqi, plan)
        st.download_button(
            label="📄 Download PDF Plan",
            data=st.session_state.pdf_bytes,
            file_name=f"VayuShield_Plan_{city.replace(' ', '_')}.pdf",
            mime="application/pdf",
            use_container_width=True,
            help="Download a clean, offline-ready PDF copy of your family action plan.",
        )

    st.markdown(
        render_aria_status("Executive Summary", plan.executive_summary, level="polite"),
        unsafe_allow_html=True,
    )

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
        for item in plan.daily_routine:
            with st.container(border=True):
                st.markdown(f"#### ⏰ {item.time_block}")
                st.write(item.action)
                st.success(f"**Direct Impact:** {item.direct_impact}")

    with tab2:
        st.subheader("Practical Indoor Air Quality Hacks")
        for hack in plan.indoor_hacks:
            with st.container(border=True):
                st.markdown(f"#### 🛠️ {hack.title} `[{hack.cost_tier.upper()}]`")
                st.write(hack.instructions)
                st.success(f"**Direct Impact:** {hack.direct_impact}")

    with tab3:
        st.subheader("Sustainable Alternatives & Direct Impact Breakdown")
        for swap in plan.sustainable_swaps:
            with st.container(border=True):
                left_col, right_col = st.columns(2)
                with left_col:
                    st.markdown(f"❌ **Current Habit:** {swap.current_habit}")
                    st.markdown(f"✅ **Sustainable Swap:** {swap.sustainable_swap}")
                with right_col:
                    st.markdown(f"🫁 **Direct Health Impact:** {swap.health_impact}")
                    st.markdown(f"🌍 **Environmental Impact:** {swap.environmental_impact}")

    with tab4:
        st.subheader("📢 Ready-to-Share RWA / Community Advisory")
        st.code(plan.community_advisory, language=None)
        st.caption("Copy and share this message in your apartment, family, or college WhatsApp group.")

        st.divider()
        st.subheader("💬 Ask VayuShield AI a Follow-Up Question")

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        user_q = st.chat_input(
            "e.g., Which N95 mask is best for kids? Or best time to open windows?"
        )
        if user_q:
            st.session_state.chat_history.append({"role": "user", "content": user_q})
            with st.chat_message("user"):
                st.markdown(user_q)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        client = get_cached_genai_client(api_key)
                        chat_prompt = (
                            f"You are VayuShield AI. User's profile:\n"
                            f"{st.session_state.user_context}\n\n"
                            f"Answer this follow-up question concisely, practically, and explain "
                            f"the direct health/emission impact:\n{user_q}"
                        )
                        ans = generate_with_fallback(client, contents=chat_prompt)
                        reply = ans.text
                        st.markdown(reply)
                        st.session_state.chat_history.append(
                            {"role": "assistant", "content": reply}
                        )
                    except Exception as exc:
                        if "503" in str(exc) or "429" in str(exc):
                            st.warning(
                                "⏳ Gemini servers are experiencing high traffic right now. "
                                "Please try again in 5–10 seconds."
                            )
                        else:
                            st.error(f"Error: {escape(str(exc))}")


def main() -> None:
    """Entry point for the VayuShield AI Streamlit application."""
    st.set_page_config(
        page_title="VayuShield AI — Urban Air Quality Assistant",
        page_icon="🛡️",
        layout="wide",
    )

    init_session_state()
    profile = render_sidebar()

    st.markdown(
        get_cached_accessibility_css(
            high_contrast=profile["high_contrast"],
            large_text=profile["large_text"],
        ),
        unsafe_allow_html=True,
    )
    st.markdown(render_skip_link_html(), unsafe_allow_html=True)
    st.markdown(render_main_landmark_html(), unsafe_allow_html=True)

    st.title("🛡️ VayuShield AI: Urban Air Quality Assistant")
    st.markdown(
        "Navigate severe winter smog and urban air pollution with **personalized low-emission "
        "routines**, **indoor air hacks**, and **sustainable alternatives**—backed by clear "
        "health & environmental impact."
    )

    api_key = get_api_key()
    if not api_key:
        st.error(
            "GEMINI_API_KEY is not configured. Please add it to Streamlit Secrets or "
            "your environment variables."
        )
        return

    if profile["generate_clicked"]:
        prompt = build_plan_prompt(profile)
        st.session_state.user_context = (
            f"City: {profile['city']}, AQI: {profile['aqi']} ({profile['aqi_status']}), "
            f"Members: {', '.join(profile['members'])}, Commute: {profile['commute']}, "
            f"Purifier: {profile['has_purifier']}, Budget: {profile['budget_pref']}"
        )
        st.session_state.last_city = profile["city"]
        st.session_state.last_aqi = profile["aqi"]

        with st.spinner("Analyzing local smog conditions & crafting your family action plan..."):
            try:
                client = get_cached_genai_client(api_key)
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
                st.session_state.pdf_bytes = generate_pdf_report(
                    profile["city"], profile["aqi"], plan_data
                )
                st.session_state.chat_history = []
            except Exception as exc:
                if "503" in str(exc) or "429" in str(exc):
                    st.warning(
                        "⏳ Gemini servers are experiencing high traffic right now. "
                        "Please click Generate Action Plan again in 10 seconds."
                    )
                else:
                    st.error(f"Error generating plan: {escape(str(exc))}")

    if st.session_state.plan:
        render_plan_dashboard(
            plan=st.session_state.plan,
            city=st.session_state.last_city,
            aqi=st.session_state.last_aqi,
            api_key=api_key,
        )
    else:
        st.markdown(
            """
            ### 👉 Start by configuring your household profile in the sidebar
            1. Enter your **City & Current AQI** (default is set to Delhi NCR Winter Smog).
            2. Select your **Family Members** and **Daily Commute**.
            3. Click **Generate Action Plan** to get your personalized routine, indoor hacks,
               sustainable swaps, and downloadable PDF guide.
            """
        )


if __name__ == "__main__":
    main()