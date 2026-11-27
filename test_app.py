import pytest
from app import (
    AirQualityPlan,
    IndoorHack,
    RoutineSlot,
    SustainableSwap,
    clean_pdf_text,
    generate_pdf,
    get_aqi_color,
)


def sample_plan() -> AirQualityPlan:
    return AirQualityPlan(
        risk_level="Severe",
        summary_advice="Avoid outdoor morning walks and use wet mopping indoors.",
        estimated_exposure_drop_pct=55,
        estimated_weekly_co2_saved_kg=12.5,
        daily_routine=[
            RoutineSlot(
                time_window="6:00 AM - 9:00 AM",
                recommended_action="Stay indoors and do light stretching.",
                direct_impact="Avoids peak morning smog inversion.",
            )
        ],
        indoor_hacks=[
            IndoorHack(
                title="Wet Mopping",
                budget_tier="Zero-Cost",
                instructions="Mop floors daily instead of dry sweeping.",
                direct_impact="Traps settled PM2.5 dust.",
            )
        ],
        sustainable_swaps=[
            SustainableSwap(
                current_habit="Solo petrol car commute",
                sustainable_alternative="Metro or carpooling",
                health_impact="Reduces direct traffic fume inhalation.",
                environmental_impact="Saves ~10 kg CO2 per week.",
            )
        ],
        community_advisory="Dear neighbors, AQI is severe today. Please avoid burning waste and carpool where possible.",
    )


def test_get_aqi_color():
    assert "Good" in get_aqi_color(80)
    assert "Moderate" in get_aqi_color(150)
    assert "Poor" in get_aqi_color(250)
    assert "Very Poor" in get_aqi_color(350)
    assert "Severe" in get_aqi_color(450)


def test_clean_pdf_text():
    raw = "Save ₹500 — reduce CO₂ & O₃ “emissions” • daily"
    cleaned = clean_pdf_text(raw)
    assert "Rs.500" in cleaned
    assert "CO2" in cleaned
    assert "O3" in cleaned
    assert "₹" not in cleaned
    assert "—" not in cleaned


def test_air_quality_plan_schema():
    plan = sample_plan()
    assert plan.risk_level == "Severe"
    assert 10 <= plan.estimated_exposure_drop_pct <= 80
    assert len(plan.daily_routine) == 1
    assert len(plan.indoor_hacks) == 1
    assert len(plan.sustainable_swaps) == 1


def test_generate_pdf_output():
    plan = sample_plan()
    pdf_bytes = generate_pdf(plan, city="Delhi NCR", aqi=380)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF")