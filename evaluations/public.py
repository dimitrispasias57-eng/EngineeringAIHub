"""Evaluate the frozen public-readiness questions; keep historic results intact."""
import json
from pathlib import Path
from statistics import median
from .run import run

ROOT = Path(__file__).parent


def evaluate(filename, modes):
    cases = json.loads((ROOT / filename).read_text(encoding="utf-8"))
    results = {}
    for mode in modes:
        rows = []
        for question, tool, status, *fields in cases:
            response = run(question, mode=mode, parameters=fields[0] if fields else {})
            rows.append(dict(question=question, expected=[tool, status],
                             actual=[response.get("tool"), response["status"]],
                             passed=tool == response.get("tool") and status == response["status"],
                             ms=response["elapsed_ms"]))
        results[mode] = dict(passed=sum(x["passed"] for x in rows), total=len(rows),
                             median_ms=median(x["ms"] for x in rows), cases=rows)
    return results


if __name__ == "__main__":
    report = {"original_regression": evaluate("cases.json", ["deterministic"]),
              "fresh": evaluate("public_cases.json", ["deterministic", "local-model"])}
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    (output / "public_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for suite, modes in report.items():
        for mode, r in modes.items():
            print(suite, mode, r["passed"], "/", r["total"])

