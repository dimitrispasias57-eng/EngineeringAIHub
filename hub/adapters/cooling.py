from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..contracts import Metric, Output, Schema, Series, Tool
from .transport import call


class Cooling(Schema):
    scenario: Literal[
        "normal", "degradation", "heat_surge", "sensor_bias", "failure", "heatwave"
    ]
    seed: int = Field(ge=0, le=19999, description="Repeatable synthetic schedule")
    load: float = Field(default=1, ge=0.65, le=1.45, description="IT load multiplier")
    ambient_offset: float = Field(
        default=0, ge=-10, le=15, description="Outdoor offset (°C)"
    )


class Operating(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    cooling_kwh: float = Field(ge=0)
    violation_minutes: int = Field(ge=0)
    server_peak_c: float
    room_peak_c: float


def execute(p):
    settings = p.model_dump()
    comparison = call("thermo", "/api/optimisation", settings)
    rows = {
        name: Operating.model_validate(comparison[name])
        for name in ("rule", "physics", "hybrid")
    }
    feasible = [name for name, r in rows.items() if r.violation_minutes == 0]
    choice = (
        min(feasible, key=lambda n: rows[n].cooling_kwh)
        if feasible
        else min(rows, key=lambda n: (rows[n].violation_minutes, rows[n].cooling_kwh))
    )
    episode = call("thermo", "/api/simulation", dict(settings, strategy=choice))
    if len(episode["points"]) != 144:
        raise ValueError("Incomplete 12-hour replay")
    start = episode["points"][71]
    future = episode["points"][72:78]
    forecast = call(
        "thermo",
        "/api/forecast",
        {
            "room_c": start["room_c"],
            "server_c": start["server_c"],
            "model": "hybrid",
            "plan": [
                {
                    "command_kw": start["command_kw"],
                    "it_kw": x["it_kw"],
                    "ambient_c": x["ambient_c"],
                }
                for x in future
            ],
        },
    )
    curves = [
        Series(
            label=name,
            x_unit="minutes from start",
            y_unit="°C",
            points=[(360 + x["ahead_min"], x[key][0]) for x in forecast["path"]],
        )
        for name, key in [
            ("Forecast", "mean_c"),
            ("Lower band", "lower_c"),
            ("Upper band", "upper_c"),
        ]
    ]
    if any(len(s.points) != 6 for s in curves):
        raise ValueError("Incomplete forecast")
    prefix = (
        "Lowest cooling electricity among strategies within sampled limits"
        if feasible
        else "All strategies exceeded a limit. Shortest violation time, then lowest electricity"
    )
    return Output(
        summary=f"{prefix}: {choice}.",
        metrics=[
            Metric(
                label="Cooling electricity", value=rows[choice].cooling_kwh, unit="kWh"
            ),
            Metric(
                label="Time outside limits",
                value=rows[choice].violation_minutes,
                unit="min",
            ),
            Metric(
                label="Peak server temperature",
                value=rows[choice].server_peak_c,
                unit="°C",
            ),
        ],
        series=curves,
        details={
            "strategy": choice,
            "comparison": {k: v.model_dump() for k, v in rows.items()},
            "forecast_origin_min": 360,
            "forecast_model": "hybrid, fixed current command",
            "nominal_healthy_coverage": forecast["nominal_coverage"],
            "outside_training_range": forecast["outside_training_range"],
            "schedule_date": episode["date"],
        },
    )


TOOL = Tool(
    "ThermoAI",
    "Compare cooling strategies and inspect a 30-minute forecast",
    Cooling,
    execute,
    "API /api/optimisation + /api/simulation + /api/forecast",
    "Synthetic 12-hour replay. Forecast bands are calibrated under healthy equipment; coverage can collapse under faults.",
    "https://github.com/dimitrispasias57-eng/ThermoAI/releases/tag/v1.0.2",
)
