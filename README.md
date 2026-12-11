# Engineering AI Hub

[![Test Hub](https://github.com/dimitrispasias57-eng/EngineeringAIHub/actions/workflows/test.yml/badge.svg)](https://github.com/dimitrispasias57-eng/EngineeringAIHub/actions/workflows/test.yml) · [Open the public workbench](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/hub.html) · [Recorded walkthrough](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/assets/hub.mp4)

## Compatibility with the revised Copilot

The full deterministic path now passes all 30 previously frozen integration cases, including “Please define coefficient of performance.” That example had already selected the correct application; the downstream assistant now supplies the note. The optional local model path passed 14/30. The original deterministic regression remains 18/18. All four adapters ran, all four downloaded reports matched and the pressure profile matched 51 native reference points. The check used isolated local service ports and the existing Hub implementation. [Per-case evidence](evaluations/career_results.json)

## Earlier public evaluation

The revised deterministic router recognises pipe geometry requests and returns an invalid-input error for a zero diameter. It passed all 18 original cases. On 30 separately frozen requests, deterministic mode returned the expected application and final status 29 times, compared with 14 for the local model. The deterministic miss selected the Copilot correctly, but its downstream rules declined “Please define coefficient of performance.” Mode comparisons include downstream execution. Run `python -m evaluations.public` with the native services available. [Frozen cases](evaluations/public_cases.json) · [Per-case evidence](evaluations/public_results.json)

The browser edition runs the public pipeline solver, ThermoAI, the deterministic Copilot and the checksum-verified microscopy archive in an isolated worker. The native API below supports optional local model routing and a local run history. [Licence](LICENSE)

Operate independent scientific applications from one local workbench. Start with a question, supply missing measurements through the form, and download the result with its inputs, units, source and timestamp. The Hub owns the routing, validation and reporting. The original applications own their scientific calculations.

![Live cooling comparison in the engineering workbench](career/cooling.png)

## Run locally

Use Python 3.12 and Git. From this directory:

```sh
uv sync --frozen --extra test
uv run --frozen uvicorn hub.app:app --host 127.0.0.1 --port 8789
```

Open [the workbench](http://127.0.0.1:8789) or [the API](http://127.0.0.1:8789/docs). The pinned H2PipeBench package and archived MicroStructAI adapter work without other services after installation. Start the optional loopback services to enable ThermoAI, the Copilot and local model routing. [Deployment](docs/deployment.md)

## Try a complete engineering request

Enter **Calculate hydrogen pipeline pressure drop for 50 km, 500 mm, 8 MPa absolute, 313.15 K, 6 kg/s and 20 µm roughness.** H2PipeBench returns a pressure loss of approximately **0.093515 MPa**. The plotted series is absolute pressure along the pipe. Enter a second inside diameter under the H2PipeBench card to compare two profiles. For a partially specified request the Hub lists the inputs it needs.

| Application | What the Hub can do |
|---|---|
| H2PipeBench | Convert supported units and call the pinned public isothermal solver for a steady horizontal pipe. |
| ThermoAI | Compare three strategies for a synthetic 12-hour episode, show time outside limits and inspect a six-step conditional forecast with healthy-equipment bands. |
| Engineering AI Copilot | Request a cited passage, validated energy calculation or clarification from its existing two-note service. |
| MicroStructAI | Retrieve paired segmentation scores and bootstrap intervals for public synthetic conditions c00–c23. Patient uploads and inference from new images are unavailable. |

## Architecture

```mermaid
flowchart TD
 UI[Browser workbench or API client] --> API[FastAPI request schema]
 API --> R[Explicit selection, deterministic router or local Qwen]
 R --> V[Allowlisted registry and typed parameters]
 V --> H[Bounded H2PipeBench worker]
 V --> T[ThermoAI loopback API]
 V --> C[Engineering AI Copilot loopback API]
 V --> M[Checksum-verified public evidence]
 H --> O[Validated result with units and provenance]
 T --> O
 C --> O
 M --> O
 O --> UI
 O --> D[Run history and JSON report]
```

## Verification

Run `uv run --extra test pytest --cov=hub` for the self-contained tests. With all services running, `uv run --extra test python -m evaluations.run` executes the integration evaluation and direct-reference comparisons. The recorded 18-case results were **17/18** complete cases for deterministic routing and **9/18** for local model routing. Direct interface checks exercised all four applications. These figures describe a small project-authored suite. [Technical report](docs/technical-report.md) · [Per-case evidence](evaluations/results.json) · [Adapter guide](docs/adapters.md)

[One-page case study](career/case-study.pdf) · [Demo, CV, LinkedIn and interview materials](career/portfolio.md) · [Release status](docs/STATUS.md)
