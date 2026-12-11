# Integration evaluation

The routing question is whether an orchestration layer can select an existing application, request the missing conditions, and return a traceable result without reimplementing its science. The language model can propose a registered tool. The input parser, physical bounds and result contract remain deterministic. Explicit mode supports direct adapter testing.

## Recorded outcomes

| Measure | Deterministic | Local Qwen |
|---|---:|---:|
| Correct complete case, including expected status and tool | 17/18 | 9/18 |
| Correct selection on requests with a designated application | 14/15 | 7/15 |
| Executed and returned the expected successful outcome | 5/5 | 2/5 |
| Detected missing inputs or delegated clarification | 4/4 | 1/4 |
| Declined cases labeled unsupported | 2/2 | 1/2 |

The same 18 integration requests were prepared before router implementation and separated from the four dashboard examples. These project-authored cases use overlapping engineering vocabulary; they are independent of the earlier Copilot scorecard but were not blinded from the developer. There was one implementation repair during evaluation: an incorrectly transcribed archive digest was replaced with the source file's verified digest. The final set was not used for repeated prompt optimization. A bare “pipe diameter” case missed deterministic tool selection. A local language model adds latency and can pick the wrong application or decline a supported request. Keep deterministic routing as the default. Per-case timings include Python validation and service latency; fast exits may fall below the Windows clock resolution. [Full scored rows and latency](../evaluations/results.json)

## Direct checks

- A public pipeline call was compared with an independently assembled direct call to H2PipeBench at 12 km, 450 mm, 7 MPa absolute, 298.15 K, 2 kg/s and 12 µm. The absolute pressure-drop discrepancy was 0 MPa at recorded precision. The integration does not independently validate hydrogen physics.
- All three cooling energy totals matched direct ThermoAI calls at synthetic heatwave seed 61. All 18 room forecast values (six means plus both boundaries) matched the corresponding forecast payload. Ranking first restricts to zero sampled violation minutes when possible, then minimizes electricity. If every strategy violates limits, the Hub reports the shortest violation time and the associated energy.
- The Copilot returned 21 kWh for a 7 kW motor over 3 hours. The entire answer matched the upstream /ask response; its one referenced source was fetched and checked (1/1). This checks citation fidelity for one reference case. It does not measure document-answer accuracy in general.
- The c03 archive comparison equaled its published row. All four JSON reports matched the returned envelopes, and a forced upstream timeout followed by a healthy retry verified recovery. Published evidence lookup and live solver execution are distinct operations.

The test suite covers validation, duplicate or unrecognized units, invalid input, injection-like requests, cross-origin submissions, model errors, source provenance and failure recovery. The browser test runs the four adapters, fills missing pipeline inputs, compares two diameters, inspects a plotted sample and downloads an identical report. The user can choose the application if routing misses. No model is asked to invent a pressure, temperature or electrical consumption.
