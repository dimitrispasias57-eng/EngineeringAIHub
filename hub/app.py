import json
import logging
import threading
import time
from collections import OrderedDict
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .adapters.transport import call
from .contracts import Output
from .registry import TOOLS
from .workbench import Task, dispatch, outcome

ROOT = Path(__file__).parent
app = FastAPI(title="Engineering AI Hub", version="0.1.0")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
records = OrderedDict()
lock = threading.Lock()
log = logging.getLogger("uvicorn.error")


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
        timestamp=datetime.now(UTC).isoformat(),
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
