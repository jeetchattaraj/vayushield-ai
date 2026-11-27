"""Pydantic data models for structured Gemini JSON output in VayuShield AI."""

from typing import List
from pydantic import BaseModel, Field


class RoutineItem(BaseModel):
    """Represents a single time-blocked low-emission daily routine item."""

    time_block: str = Field(
        ...,
        description="Time window, e.g., '6:00 AM - 9:00 AM'",
    )
    action: str = Field(
        ...,
        description="Practical low-emission action tailored to the household",
    )
    direct_impact: str = Field(
        ...,
        description="Clear health or emission-reduction impact of this action",
    )


class IndoorHack(BaseModel):
    """Represents an actionable indoor air quality improvement hack."""

    title: str = Field(..., description="Short, descriptive name of the hack")
    cost_tier: str = Field(
        ...,
        description="Cost category, e.g., 'Zero-Cost' or 'Low-Cost'",
    )
    instructions: str = Field(
        ...,
        description="Step-by-step instructions to implement the hack",
    )
    direct_impact: str = Field(
        ...,
        description="Direct indoor PM2.5 or VOC reduction impact",
    )


class SustainableSwap(BaseModel):
    """Represents a sustainable lifestyle alternative with quantified impacts."""

    current_habit: str = Field(..., description="Current high-emission or risky habit")
    sustainable_swap: str = Field(..., description="Practical eco-friendly alternative")
    health_impact: str = Field(..., description="Direct respiratory/health benefit")
    environmental_impact: str = Field(
        ...,
        description="Quantified or clear CO2/emission reduction impact",
    )


class AirQualityPlan(BaseModel):
    """Complete structured family air quality action plan returned by Gemini."""

    smog_risk_level: str = Field(
        ...,
        description="Risk category, e.g., 'Moderate', 'Poor', 'Very Poor', 'Severe'",
    )
    est_pm25_exposure_drop: str = Field(
        ...,
        description="Estimated PM2.5 exposure reduction, e.g., '-55%'",
    )
    est_weekly_co2_saved: str = Field(
        ...,
        description="Estimated weekly CO2 saved, e.g., '42.5 kg'",
    )
    executive_summary: str = Field(
        ...,
        description="Concise 2-3 sentence priority summary for the household",
    )
    daily_routine: List[RoutineItem] = Field(
        ...,
        description="4 time-blocked routines covering Morning, Afternoon, Evening, Night",
    )
    indoor_hacks: List[IndoorHack] = Field(
        ...,
        description="Practical indoor air quality hacks matched to budget and purifier status",
    )
    sustainable_swaps: List[SustainableSwap] = Field(
        ...,
        description="Eco-friendly swaps with direct health and environmental impacts",
    )
    community_advisory: str = Field(
        ...,
        description="Warm, ready-to-share WhatsApp/RWA message for neighbors",
    )