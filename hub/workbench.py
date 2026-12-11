"""Validate and execute a single engineering request in the configured runtime."""

import hashlib
import json
import logging
import re
import subprocess
from typing import Literal

from pydantic import Field, ValidationError

from .contracts import Output, Schema
from .registry import TOOLS
from .routing import REJECT, detect, model_route, parameters

log = logging.getLogger(__name__)


class Task(Schema):
    question: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    tool: str | None = None
    mode: Literal["deterministic", "local-model"] = "deterministic"
    parameters: dict = Field(default_factory=dict, max_length=12)


def outcome(status, message, **more):
    return {"status": status, "message": message, **more}


def dispatch(task):
    q = task.question
    if re.search(REJECT, q, re.I):
        return outcome(
            "unsupported", "Only local read-only engineering operations are available."
        )
    matches = detect(q)
    if len(matches) > 1 and not task.tool:
        return outcome(
            "ambiguous",
            "Choose one application and submit each calculation separately.",
            candidates=matches,
        )
    key = task.tool
    if key is None:
        key = (
            model_route(q) if task.mode == "local-model" else next(iter(matches), None)
        )
    if key == "ambiguous":
        return outcome("ambiguous", "Specify one application.")
    if key not in TOOLS:
        return outcome("unsupported", "No registered tool supports this request.")
    t = TOOLS[key]
    if key == "microscopy" and re.search(
        r"diagnos|stiffness|patient|this .*image|recover .*propert", q, re.I
    ):
        return outcome("unavailable", t.limitation, tool=key, source=t.source)
    try:
        values = parameters(key, q)
        for k, v in task.parameters.items():
            if isinstance(v, bool):
                raise ValueError(f"{k} cannot be a Boolean measurement.")
            if k in values and values[k] != v:
                raise ValueError(f"Conflicting {k} in request and form.")
            values[k] = v
        args = t.inputs.model_validate(values)
    except ValidationError as e:
        errors = e.errors(include_input=False, include_url=False)
        invalid = [x for x in errors if x["type"] != "missing"]
        if invalid:
            return outcome(
                "invalid",
                "; ".join(f"{x['loc'][0]}: {x['msg']}" for x in invalid),
                tool=key,
            )
        missing = [x["loc"][0] for x in errors]
        return outcome(
            "missing",
            "Supply " + ", ".join(missing) + " using the parameter form.",
            tool=key,
            missing=missing,
            parsed=values,
        )
    except ValueError as e:
        return outcome("invalid", str(e), tool=key)
    try:
        out = Output.model_validate(t.execute(args))
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        StopIteration,
        subprocess.SubprocessError,
    ) as e:
        log.warning("adapter_failure tool=%s type=%s", key, type(e).__name__)
        return outcome(
            "unavailable",
            "Execution failed or the service returned an invalid result. Check availability and the operating point.",
            tool=key,
        )
    payload = out.model_dump()
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    return outcome(
        out.action,
        out.summary,
        tool=key,
        inputs=args.model_dump(),
        result=payload,
        source=t.source,
        interface=t.version,
        limits=t.limitation,
        output_sha256=digest,
    )
