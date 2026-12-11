import subprocess
import sys

from pydantic import Field

from ..contracts import Metric, Output, Schema, Series, Tool


class Pipe(Schema):
    length_km: float = Field(ge=0.01, le=200, description="Length (km)")
    diameter_mm: float = Field(ge=10, le=1500, description="Inside diameter (mm)")
    inlet_mpa: float = Field(
        ge=0.100001, le=30, description="Absolute inlet pressure (MPa)"
    )
    temperature_k: float = Field(ge=200, le=500, description="Gas temperature (K)")
    mass_flow: float = Field(ge=0.0001, le=100, description="Mass flow (kg/s)")
    roughness_um: float = Field(ge=0, le=2000, description="Wall roughness (µm)")
    compare_mm: float | None = Field(
        default=None, ge=10, le=1500, description="Optional second inside diameter (mm)"
    )


def solve(p):
    from h2pipebench.api import Pipeline, simulate

    metrics, curves, summaries = [], [], []
    for diameter in [p.diameter_mm] + (
        [p.compare_mm] if p.compare_mm is not None else []
    ):
        pipe = Pipeline(
            length_m=p.length_km * 1000,
            diameter_m=diameter / 1000,
            inlet_pressure_Pa=p.inlet_mpa * 1e6,
            inlet_temperature_K=p.temperature_k,
            mass_flow_kg_s=p.mass_flow,
            roughness_m=p.roughness_um * 1e-6,
        )
        run = simulate(pipe, model="real_isothermal", audit_points=51)
        drop = run.summary["dp_Pa"] / 1e6
        label = f"{diameter:g} mm"
        metrics.append(Metric(label=f"Pressure drop · {label}", value=drop, unit="MPa"))
        curves.append(
            Series(
                label=label,
                x_unit="km",
                y_unit="MPa abs",
                points=list(zip(run.profile.x_m / 1000, run.profile.p_Pa / 1e6)),
            )
        )
        summaries.append(f"{label} pipe: {drop:.5g} MPa pressure drop.")
    return Output(
        summary=" ".join(summaries),
        metrics=metrics,
        series=curves,
        details={
            "model": "real_isothermal",
            "samples": 51,
            "other_parameters": "H2PipeBench Pipeline defaults",
            "friction": "colebrook",
        },
    )


def execute(p):
    completed = subprocess.run(
        [sys.executable, "-m", "hub.pipe_worker"],
        input=p.model_dump_json(),
        text=True,
        capture_output=True,
        timeout=35,
    )
    if completed.returncode:
        raise ValueError(
            "Solver could not complete this operating point within its physical domain."
        )
    return Output.model_validate_json(completed.stdout)


TOOL = Tool(
    "H2PipeBench",
    "Pipeline pressure drop and diameter comparison",
    Pipe,
    execute,
    "b95e525",
    "Horizontal steady pure hydrogen at fixed temperature. Research calculation only.",
    "https://github.com/dimitrispasias57-eng/H2PipeBench/tree/b95e52530df0f3d00df43bb0e134027cfa3948bf",
)
