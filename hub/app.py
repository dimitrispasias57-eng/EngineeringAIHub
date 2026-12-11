import hashlib
import json
import logging
import re
import subprocess
import threading
import time
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .adapters.transport import call
from .contracts import Output, Schema
from .registry import TOOLS
from .routing import REJECT, detect, model_route, parameters

ROOT = Path(__file__).parent
app = FastAPI(title="Engineering AI Hub", version="0.1.0")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
records = OrderedDict()
lock = threading.Lock()
log = logging.getLogger("uvicorn.error")


class Task(Schema):
    question: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    tool: str | None = None
    mode: Literal["deterministic", "local-model"] = "deterministic"
    parameters: dict = Field(default_factory=dict, max_length=12)


@app.middleware("http")
async def local_only(request: Request, next_handler):
    if request.method == "POST" and request.headers.get("origin") not in (
        None,
        "http://" + request.headers.get("host", ""),
    ):
        return JSONResponse({"error": "Cross-origin execution is disabled"}, 403)
    return await next_handler(request)


@app.get("/api/tools")
def discover():
    return {
        k: {
            "name": t.label,
            "description": t.description,
            "input": t.inputs.model_json_schema(),
            "output": Output.model_json_schema(),
            "version": t.version,
            "source": t.source,
            "limits": t.limitation,
        }
        for k, t in TOOLS.items()
    }


@app.get("/api/availability")
def availability():
    import importlib.util

    from .adapters.microscopy import ARCHIVE

    status = {
        "microscopy": "archive ready" if ARCHIVE.exists() else "unavailable",
        "pipeline": "package installed"
        if importlib.util.find_spec("h2pipebench")
        else "unavailable",
    }
    for key, service, path in [
        ("cooling", "thermo", "/health"),
        ("copilot", "copilot", "/openapi.json"),
        ("local-model", "llm", "/health"),
    ]:
        try:
            call(service, path, timeout=2)
            status[key] = "online"
        except (ValueError, OSError):
            status[key] = "offline"
    return status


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


@app.post("/api/run")
def run(task: Task):
    start = time.monotonic()
    try:
        result = dispatch(task)
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        result = outcome(
            "unavailable",
            "Local model routing failed. Check the inference server or choose deterministic mode.",
        )
    result.update(
        id=uuid4().hex,
        question=task.question,
        mode=task.mode,
        selection="explicit" if task.tool else "automatic",
        hub_version=app.version,
        timestamp=datetime.now(timezone.utc).isoformat(),
        elapsed_ms=round((time.monotonic() - start) * 1000, 2),
    )
    with lock:
        records[result["id"]] = result
        if len(records) > 100:
            records.popitem(last=False)
    log.info(
        "hub_run id=%s tool=%s status=%s ms=%s",
        result["id"],
        result.get("tool"),
        result["status"],
        result["elapsed_ms"],
    )
    return result


@app.get("/api/history")
def history():
    with lock:
        return [
            {
                k: r.get(k)
                for k in ("id", "timestamp", "question", "tool", "status", "elapsed_ms")
            }
            for r in reversed(records.values())
        ]


@app.get("/api/runs/{identifier}")
def get_record(identifier: str):
    with lock:
        if identifier not in records:
            raise HTTPException(404, "Unknown or expired run")
        return records[identifier]


@app.get("/api/runs/{identifier}/report")
def report(identifier: str):
    data = get_record(identifier)
    return Response(
        json.dumps(data, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="engineering-run-{identifier}.json"'
        },
    )


@app.get("/")
def dashboard():
    return FileResponse(ROOT / "static" / "index.html")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
