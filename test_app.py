"""Automated unit tests for VayuShield AI schemas, services, and accessibility."""

from unittest.mock import MagicMock

import pytest

from accessibility import (
    get_accessibility_css,
    render_aria_status,
    render_main_landmark_html,
    render_skip_link_html,
)
from schemas import AirQualityPlan, IndoorHack, RoutineItem, SustainableSwap
from services import (
    clean_pdf_text,
    generate_pdf_report,
    generate_with_fallback,
    get_aqi_status,
)


def _sample_plan() -> AirQualityPlan:
    """Create a valid sample AirQualityPlan for testing."""
    return AirQualityPlan(
        smog_risk_level="Severe",
        est_pm25_exposure_drop="-55%",
        est_weekly_co2_saved="42.5 kg",
        executive_summary="Keep windows sealed during peak inversion and shift exercise indoors.",
        daily_routine=[
            RoutineItem(
                time_block="6:00 AM - 9:00 AM",
                action="Cancel outdoor walks and seal door gaps.",
                direct_impact="Prevents peak morning PM2.5 inhalation.",
            )
        ],
        indoor_hacks=[
            IndoorHack(
                title="Frequent Damp Mopping",
                cost_tier="Zero-Cost",
                instructions="Mop floors twice daily with a damp microfiber cloth.",
                direct_impact="Prevents settled particulate dust from re-entering the air.",
            )
        ],
        sustainable_swaps=[
            SustainableSwap(
                current_habit="Solo petrol car commute",
                sustainable_swap="Metro transit or carpool",
                health_impact="Cuts in-cabin traffic pollution exposure.",
                environmental_impact="Saves ~35 kg CO2 weekly.",
            )
        ],
        community_advisory="Dear Neighbors, AQI is severe today. Let us avoid car idling.",
    )


@pytest.mark.parametrize(
    "aqi,expected_label",
    [
        (40, "Good"),
        (85, "Satisfactory"),
        (160, "Moderate"),
        (250, "Poor"),
        (350, "Very Poor"),
        (480, "Severe (Smog Alert)"),
    ],
)
def test_get_aqi_status(aqi: int, expected_label: str) -> None:
    """Verify AQI thresholds map to the correct color-blind-safe text labels."""
    label, icon = get_aqi_status(aqi)
    assert label == expected_label
    assert isinstance(icon, str) and len(icon) > 0


def test_clean_pdf_text_sanitizes_unicode() -> None:
    """Verify smart punctuation and symbols are converted to Latin-1 safe characters."""
    raw = "Save 40 kg CO₂ — “zero-cost” & ₹500 • done"
    cleaned = clean_pdf_text(raw)
    assert "CO2" in cleaned
    assert "Rs. 500" in cleaned
    assert "—" not in cleaned


def test_generate_pdf_report_returns_valid_pdf_bytes() -> None:
    """Verify PDF generation outputs non-empty valid PDF bytes."""
    pdf_bytes = generate_pdf_report("Delhi NCR", 500, _sample_plan())
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500


def test_generate_with_fallback_recovers_from_404_and_503() -> None:
    """Verify fallback skips 404 models and retries 503 before succeeding."""
    mock_client = MagicMock()
    mock_response = MagicMock(text="ok")
    mock_client.models.generate_content.side_effect = [
        Exception("404 NOT_FOUND"),
        Exception("503 UNAVAILABLE"),
        mock_response,
    ]
    result = generate_with_fallback(mock_client, contents="test prompt")
    assert result.text == "ok"
    assert mock_client.models.generate_content.call_count == 3


def test_accessibility_css_and_landmarks() -> None:
    """Verify WCAG CSS modes, skip link, main landmark, and XSS-safe ARIA status."""
    css_hc = get_accessibility_css(high_contrast=True, large_text=True)
    assert "font-size: 19px" in css_hc
    assert "#000000" in css_hc
    assert "focus-visible" in css_hc
    assert "prefers-reduced-motion" in css_hc

    assert 'href="#main-content"' in render_skip_link_html()
    assert 'role="main"' in render_main_landmark_html()

    aria_html = render_aria_status("Summary", "<script>alert(1)</script>")
    assert 'role="status"' in aria_html
    assert 'aria-live="polite"' in aria_html
    assert "<script>" not in aria_html