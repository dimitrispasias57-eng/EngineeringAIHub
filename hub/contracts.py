from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Metric(Schema):
    label: str
    value: float
    unit: str


class Series(Schema):
    label: str
    x_unit: str
    y_unit: str
    points: list[tuple[float, float]] = Field(min_length=1)


class Output(Schema):
    summary: str
    metrics: list[Metric] = []
    series: list[Series] = []
    details: dict = {}
    citations: list[str] = []
    action: str = "ok"


@dataclass(frozen=True)
class Tool:
    label: str
    description: str
    inputs: type[Schema]
    execute: Callable
    version: str
    limitation: str
    source: str
