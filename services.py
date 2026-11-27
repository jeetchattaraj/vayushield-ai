"""Core business logic, Gemini API client with fallback, and PDF generation for VayuShield AI."""

import logging
import time
from typing import Any, Final, Optional, Tuple

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from google import genai
from google.genai import types

from schemas import AirQualityPlan

logger = logging.getLogger(__name__)

MODELS_TO_TRY: Final[Tuple[str, ...]] = ("gemini-3.5-flash-lite", "gemini-2.5-flash")
MAX_RETRIES_PER_MODEL: Final[int] = 2
BASE_RETRY_DELAY_SECONDS: Final[float] = 1.0

PDF_CHAR_REPLACEMENTS: Final[dict[str, str]] = {
    "—": "-",
    "–": "-",
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
    "•": "-",
    "₂": "2",
    "₹": "Rs. ",
}


def get_genai_client(api_key: str) -> genai.Client:
    """Initialize and return a Google GenAI client configured for v1beta.

    Args:
        api_key: Valid Google Gemini API key.

    Returns:
        Configured genai.Client instance.
    """
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


def generate_with_fallback(
    client: Any,
    contents: str,
    config: Optional[types.GenerateContentConfig] = None,
) -> Any:
    """Call Gemini generate_content with automatic retry and model fallback.

    Handles 404 (unavailable model) by skipping to the next model, and 429/503
    (rate limit / high traffic) by retrying with exponential backoff.

    Args:
        client: Initialized GenAI client.
        contents: Prompt string to send to the model.
        config: Optional GenerateContentConfig (e.g., JSON schema mode).

    Returns:
        Model response object from the first successful call.

    Raises:
        Exception: Re-raises the last encountered error if all models fail.
    """
    last_error: Optional[Exception] = None
    for model_name in MODELS_TO_TRY:
        for attempt in range(MAX_RETRIES_PER_MODEL):
            try:
                return client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
            except Exception as exc:
                last_error = exc
                err_str = str(exc)
                if "404" in err_str:
                    logger.warning("Model %s unavailable (404), trying fallback.", model_name)
                    break
                if "503" in err_str or "429" in err_str:
                    delay = BASE_RETRY_DELAY_SECONDS * (attempt + 1)
                    logger.warning("Transient error on %s, retrying in %.1fs.", model_name, delay)
                    time.sleep(delay)
                    continue
                raise
    if last_error is not None:
        raise last_error
    raise RuntimeError("No models available in MODELS_TO_TRY.")


def get_aqi_status(aqi: int) -> Tuple[str, str]:
    """Return a color-blind-safe text category and visual indicator for a given AQI.

    Args:
        aqi: Air Quality Index integer value.

    Returns:
        Tuple of (status_label, visual_indicator).
    """
    if aqi <= 50:
        return "Good", "🟢"
    if aqi <= 100:
        return "Satisfactory", "🟡"
    if aqi <= 200:
        return "Moderate", "🟠"
    if aqi <= 300:
        return "Poor", "🔴"
    if aqi <= 400:
        return "Very Poor", "🟣"
    return "Severe (Smog Alert)", "🟣"


def clean_pdf_text(text: str) -> str:
    """Sanitize Unicode characters so fpdf2 Latin-1 fonts render cleanly without errors.

    Args:
        text: Raw text string potentially containing special Unicode punctuation.

    Returns:
        Latin-1 safe text string.
    """
    cleaned = text
    for old, new in PDF_CHAR_REPLACEMENTS.items():
        cleaned = cleaned.replace(old, new)
    return cleaned.encode("latin-1", "ignore").decode("latin-1")


def generate_pdf_report(city: str, aqi: int, plan: AirQualityPlan) -> bytes:
    """Build a downloadable offline PDF family action plan from structured plan data.

    Args:
        city: Target city or locality name.
        aqi: Current local AQI value.
        plan: Validated AirQualityPlan Pydantic object.

    Returns:
        Raw PDF bytes ready for Streamlit download button.
    """
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    width = pdf.epw

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        width,
        10,
        clean_pdf_text("VayuShield AI - Family Air Quality Action Plan"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_font("Helvetica", "", 10)
    meta_line = (
        f"Location: {city} | Current AQI: {aqi} ({plan.smog_risk_level}) | "
        f"Est. Exposure Drop: {plan.est_pm25_exposure_drop} | "
        f"Weekly CO2 Saved: {plan.est_weekly_co2_saved}"
    )
    pdf.multi_cell(width, 6, clean_pdf_text(meta_line), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(width, 8, "Executive Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(width, 6, clean_pdf_text(plan.executive_summary), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(width, 8, "1. Low-Emission Daily Routine", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    for item in plan.daily_routine:
        pdf.set_font("Helvetica", "B", 10)
        pdf.multi_cell(width, 6, clean_pdf_text(f"[{item.time_block}] {item.action}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "I", 9)
        pdf.multi_cell(width, 5, clean_pdf_text(f"Direct Impact: {item.direct_impact}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(width, 8, "2. Indoor Air Quality Hacks", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    for hack in plan.indoor_hacks:
        pdf.set_font("Helvetica", "B", 10)
        pdf.multi_cell(width, 6, clean_pdf_text(f"- {hack.title} ({hack.cost_tier})"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(width, 5, clean_pdf_text(f"How: {hack.instructions}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "I", 9)
        pdf.multi_cell(width, 5, clean_pdf_text(f"Impact: {hack.direct_impact}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(width, 8, "3. Sustainable Alternatives & Impact", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    for swap in plan.sustainable_swaps:
        pdf.set_font("Helvetica", "B", 10)
        pdf.multi_cell(width, 6, clean_pdf_text(f"- Swap: {swap.current_habit} -> {swap.sustainable_swap}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(width, 5, clean_pdf_text(f"Health Impact: {swap.health_impact}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.multi_cell(width, 5, clean_pdf_text(f"Environmental Impact: {swap.environmental_impact}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(width, 8, "4. Community / RWA Advisory", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(width, 6, clean_pdf_text(plan.community_advisory), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    return bytes(pdf.output())