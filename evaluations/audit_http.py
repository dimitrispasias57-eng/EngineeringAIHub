"""Black-box checks against the live Hub. Does not import Hub implementation code."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from h2pipebench.api import Pipeline, simulate


def http(base, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = Request(
        base + path, data=data, headers={"Content-Type": "application/json"}
    )
    with urlopen(request, timeout=60) as response:
        return json.load(response)


def audit(hub, public_csv):
    def execute(question):
        run = http(hub, "/api/run", {"question": question})
        assert run["status"] == "ok", run
        assert run == http(hub, "/api/runs/" + run["id"] + "/report")
        canonical = json.dumps(run["result"], sort_keys=True, allow_nan=False).encode()
        assert hashlib.sha256(canonical).hexdigest() == run["output_sha256"]
        return run

    result = execute(
        "Hydrogen pipeline 25 km, 400 mm, 7 MPa absolute, 300 K, 3 kg/s, 18 um."
    )
    reference = simulate(
        Pipeline(
            length_m=25000,
            diameter_m=0.4,
            inlet_pressure_Pa=7e6,
            inlet_temperature_K=300,
            mass_flow_kg_s=3,
            roughness_m=18e-6,
        ),
        model="real_isothermal",
        audit_points=51,
    )
    for (x, y), row in zip(
        result["result"]["series"][0]["points"],
        reference.profile.itertuples(),
        strict=True,
    ):
        assert abs(x - row.x_m / 1000) < 1e-10 and abs(y - row.p_Pa / 1e6) < 1e-10
    thermo = execute("Compare cooling strategies for degradation at seed 122")
    direct = http(
        "http://127.0.0.1:8732",
        "/api/optimisation",
        {"scenario": "degradation", "seed": 122},
    )
    for name, row in thermo["result"]["details"]["comparison"].items():
        for key, value in row.items():
            assert abs(direct[name][key] - value) < 1e-10
    q = "How many kWh for a motor drawing 4 kW for 45 minutes?"
    energy = execute(q)
    assert (
        energy["message"]
        == http("http://127.0.0.1:8765", "/ask", {"question": q})["answer"]
    )
    assert "**3 kWh**" in energy["message"]
    archive = execute("Read segmentation benchmark condition c04")
    with public_csv.open(newline="") as stream:
        row = next(
            row for row in csv.DictReader(stream) if row["condition_id"] == "c04"
        )
    expected = [
        float(row[k])
        for k in (
            "mean_iou_delta_local_minus_otsu",
            "bootstrap_95_low",
            "bootstrap_95_high",
        )
    ]
    assert expected == [m["value"] for m in archive["result"]["metrics"]]
    return {
        "pipeline_profile_points_equal": 51,
        "controller_metrics_equal": 12,
        "copilot_source_answer_equal": True,
        "original_archive_values_equal": 3,
        "downloaded_reports_and_hashes_equal": 4,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8789")
    parser.add_argument(
        "--public-csv",
        required=True,
        type=Path,
        help="paired.csv from the pinned original public benchmark",
    )
    args = parser.parse_args()
    print(json.dumps(audit(args.url, args.public_csv), indent=2))
