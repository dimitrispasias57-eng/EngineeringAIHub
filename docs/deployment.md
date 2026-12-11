# Local deployment

Install Git and uv, then follow the two commands in the [README](../README.md). The first installation downloads the pinned public H2PipeBench package and numerical dependencies. The Hub uses no paid services or API credentials. Keep the listener on loopback. The app has no user accounts or tenant isolation.

| Process | Address the Hub expects | Start or verify |
|---|---|---|
| Hub | 127.0.0.1:8789 | Launch `uvicorn hub.app:app` from the Hub environment as shown in the README. |
| ThermoAI | 127.0.0.1:8732 | In its existing environment run `python -m uvicorn thermoai.api:app --host 127.0.0.1 --port 8732`. Check /health. |
| Copilot | 127.0.0.1:8765 | In its existing environment and repository root run `python -m uvicorn api:app --host 127.0.0.1 --port 8765`. Open /docs. |
| Optional model server | 127.0.0.1:18735 | Use the Copilot's documented Qwen2.5-1.5B Q4_K_M weights and llama.cpp setup. The alias is engineering-router. Check /health. |
| H2PipeBench and MicroStructAI archive | In-process installation or packaged public data | No separate server. The solver runs in a time-limited child process. The archive is verified at lookup. |

Use **Refresh availability** after starting a service. Deterministic mode skips Hub LLM inference. Selecting an application explicitly also bypasses application routing; the Copilot engine selector separately controls inference inside that upstream application. Missing services return unavailable. The adapter development instructions identify the fixed destinations.

The latest 100 attempts are retained in process memory, shared by local browser sessions, and expire on restart or eviction. Download JSON to keep a run. Re-execute with the recorded inputs and same upstream builds. IDs, clocks, timing and local model choices may vary. Open a stored run from history to retrieve its original response.

## Browser verification

With Playwright installed in a separate Python environment, run `python evaluations/browser.py --url http://127.0.0.1:8789`. On Windows the check uses Edge. On Linux install Chromium with Playwright first. Add `--capture` to refresh both dashboard screenshots. The script runs real applications and requires their local services. Unit tests need no running servers.
