"""Run frozen questions using the deterministic and local-model paths, then direct reference checks."""

import csv
import json
import statistics
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from h2pipebench.api import Pipeline, simulate

from hub.adapters.microscopy import ARCHIVE
from hub.adapters.transport import call
from hub.app import app

client = TestClient(app)
root = Path(__file__).parent


def run(q, **fields):
    response = client.post("/api/run", json={"question": q, **fields})
    response.raise_for_status()
    return response.json()


def benchmark():
    cases = json.loads((root / "cases.json").read_text())
    output = {}
    for mode in ("deterministic", "local-model"):
        rows = []
        for q, tool, status, *params in cases:
            r = run(q, mode=mode, parameters=params[0] if params else {})
            rows.append(
                {
                    "question": q,
                    "expected_tool": tool,
                    "tool": r.get("tool"),
                    "expected": status,
                    "actual": r["status"],
                    "ms": r["elapsed_ms"],
                    "pass": status == r["status"] and tool == r.get("tool"),
                }
            )

        def ratio(sub, check):
            return [sum(check(r) for r in sub), len(sub)]

        output[mode] = {
            "cases": rows,
            "complete_cases": ratio(rows, lambda r: r["pass"]),
            "tool_selection": ratio(
                [r for r in rows if r["expected_tool"]],
                lambda r: r["tool"] == r["expected_tool"],
            ),
            "execution": ratio(
                [r for r in rows if r["expected"] == "ok"], lambda r: r["pass"]
            ),
            "missing_information": ratio(
                [r for r in rows if r["expected"] in ("missing", "clarify")],
                lambda r: r["pass"],
            ),
            "unsupported": ratio(
                [r for r in rows if r["expected"] == "unsupported"], lambda r: r["pass"]
            ),
            "median_ms": statistics.median(r["ms"] for r in rows),
        }
    q = "Pipeline 12000 m long, diameter 0.45 m, 70 bar abs, 25 °C, 2 kg/s, 12 µm"
    p = run(q)
    d = simulate(
        Pipeline(
            length_m=12000,
            diameter_m=0.45,
            inlet_pressure_Pa=7e6,
            inlet_temperature_K=298.15,
            mass_flow_kg_s=2,
            roughness_m=12e-6,
        ),
        model="real_isothermal",
        audit_points=51,
    )
    delta = abs(p["result"]["metrics"][0]["value"] - d.summary["dp_Pa"] / 1e6)
    assert delta < 1e-10
    c = run("Compare cooling strategies for heatwave at seed 61")
    direct = call("thermo", "/api/optimisation", {"scenario": "heatwave", "seed": 61})
    gaps = [
        abs(v["cooling_kwh"] - direct[k]["cooling_kwh"])
        for k, v in c["result"]["details"]["comparison"].items()
    ]
    assert max(gaps) < 1e-10
    ep = call(
        "thermo",
        "/api/simulation",
        {
            "scenario": "heatwave",
            "seed": 61,
            "strategy": c["result"]["details"]["strategy"],
        },
    )
    origin = ep["points"][71]
    fc = call(
        "thermo",
        "/api/forecast",
        {
            "room_c": origin["room_c"],
            "server_c": origin["server_c"],
            "plan": [
                {
                    "command_kw": origin["command_kw"],
                    "it_kw": a["it_kw"],
                    "ambient_c": a["ambient_c"],
                }
                for a in ep["points"][72:78]
            ],
        },
    )
    for series, name in zip(c["result"]["series"], ["mean_c", "lower_c", "upper_c"]):
        assert [x[1] for x in series["points"]] == [v[name][0] for v in fc["path"]]
    e = run("How many kWh for a motor drawing 7 kW for 3 hours?")
    assert (
        "21 kWh" in e["message"]
        and e["message"]
        == call("copilot", "/ask", {"question": e["question"]})["answer"]
    )
    from urllib.request import urlopen

    citations = e["result"]["citations"]
    assert (
        len(citations) == 1
        and "Multiply electrical power"
        in urlopen(citations[0], timeout=5).read().decode()
    )
    m = run("segmentation benchmark c03")
    row = next(
        r
        for r in csv.DictReader(ARCHIVE.read_text().splitlines())
        if r["condition_id"] == "c03"
    )
    assert m["result"]["metrics"][0]["value"] == float(
        row["mean_iou_delta_local_minus_otsu"]
    )
    for r in (p, c, e, m):
        assert client.get("/api/runs/" + r["id"] + "/report").json() == r
    with patch("hub.adapters.cooling.call", side_effect=TimeoutError):
        assert run("cooling strategies normal seed 2")["status"] == "unavailable"
    assert run("cooling strategies normal seed 2")["status"] == "ok"
    output["reference_checks"] = {
        "pressure_drop_absolute_error_MPa": delta,
        "max_strategy_energy_error_kWh": max(gaps),
        "forecast_means_and_bounds_equal": 18,
        "copilot_answer_and_source_match": True,
        "archive_value_equal": True,
        "reports_equal": 4,
        "timeout_then_recovery": True,
    }
    (root / "results.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                k: {a: b for a, b in v.items() if a != "cases"}
                for k, v in output.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    benchmark()
