# Presenting Engineering AI Hub

## 90-second demonstration

| Time | Show | Explain |
|---|---|---|
| 0–15 s | Read the four availability cards. Choose H2PipeBench. Enter “Calculate hydrogen pipeline pressure drop for 50 km and 500 mm.” | “The question gives the geometry. A pressure loss also depends on flow, inlet conditions and roughness.” |
| 15–35 s | Supply 8 MPa absolute, 313.15 K, 6 kg/s and 20 µm. Set the comparison diameter to 550 mm. | “The package computes both cases at the same operating point. The Hub converts units and calls the existing solver. The two drops are approximately 0.0935 and 0.0581 MPa.” |
| 35–50 s | Switch plot series and inspect a sample. Download the JSON. | “This report stores the request, normalized inputs, interface revision, profile, timestamp and output hash. Moving the plot slider reads a solver sample.” |
| 50–70 s | Choose ThermoAI, normal scenario, seed 57. Compare the table and healthy forecast band. | “The three controllers share a synthetic schedule. I check violation minutes before comparing energy. The forecast assumes the current command stays fixed.” |
| 70–90 s | Open a previous run and the scored comparison. | “A model can propose a route, but the deterministic mode did better on our integration suite. Numerical values come from the applications in either mode.” |

[Pipeline comparison screenshot](pipeline.png) · [Cooling comparison screenshot](cooling.png)

## December integration study

Using the revised Copilot, deterministic routing and downstream execution passed 30/30 on the earlier 30-case set. The optional local model passed 14/30. The change restored a definition the downstream rules had declined. The Hub router itself was unchanged. [Evidence](../evaluations/career_results.json)

## Industry CV bullets

- Built a local FastAPI orchestration workbench with four allowlisted adapters spanning an installed scientific solver, two HTTP applications and a versioned public evidence archive.
- Implemented validated unit conversion, missing-parameter forms, timeout handling and exportable run provenance. Checked solver pressure drop, three controller energy totals and six forecast steps against direct application calls.
- Evaluated deterministic and local-model routing on 18 project-authored requests. The deterministic route passed 17 complete cases and the local model passed nine. Added browser checks for four applications, chart inspection and report fidelity.

## LinkedIn draft

A scientific assistant can choose the right field and still compute the wrong thing. “500 millimetres” describes a pipe diameter. A solver expecting metres needs 0.5. And pressure needs a reference: a gauge reading and an absolute reading are different inputs.

I built Engineering AI Hub to test those boundaries across separate engineering applications. It asks for missing conditions, passes validated inputs to the original tool and returns a report that preserves the source and units. One adapter runs a public pipeline solver. Another compares synthetic cooling strategies. A third delegates energy questions to a local assistant. A fourth reads archived synthetic measurements.

The result that most affected the design was a routing comparison. On 18 integration requests, deterministic routing passed 17 cases; a small local language model passed nine. Explicit tool selection is also available. The reusable part of the project is the interface around each scientific tool and the evidence that a call through the Hub agrees with a direct call.

## Skills and job requirements

| Role requirement | Evidence | Interview question |
|---|---|---|
| AI systems architecture | Registry, schemas, local model route, direct selection | Why separate tool selection from parameter validation? |
| Scientific software integration | Public Python solver, HTTP adapters, archived CSV | How can you reproduce a result without copying a scientific implementation? |
| Applied AI evaluation | Per-case outcomes, deterministic comparator, direct checks | Which failure rate justifies the default route? |
| Backend reliability | Bounded worker, error outcomes, source hashes and reports | What happens when a solver or model service disappears? |
| Scientific communication | Interactive chart, labeled limitations and two-scenario demo | Why is a synthetic confidence band useful only in some conditions? |

## Interview and personal learning guide

**Trace one pressure calculation.** Start in the browser, inspect the normalized MPa and km fields, follow the Pipe schema into the fixed worker, then compare the public solver's Pa output with the displayed MPa. Repeat with a different diameter and inspect the report; decide which values changed because of unit conversion and which changed because of physics.

**Why keep independent applications?** Each application already owns its equations, evidence and validation. Separate adapters retain release boundaries and let an interface fail visibly. The Hub adds no new evidence for the original scientific models simply by calling them.

**Does a matching result prove the model is correct?** Agreement checks the translation and response path at the tested inputs. Field validation needs measurements and engineering review beyond this integration suite.

**What does the language model actually control?** It may choose an ID from a constrained enum when automatic local-model routing is requested. It cannot provide executable code, choose a destination URL or fabricate a valid solver response. In deterministic mode, the Hub routes by registered domain phrases.

**What happens during a fault?** A timeout returns unavailable. A missing input produces a form rather than an estimate. A missing package or offline service is visible in the workbench. Model availability and application availability are separate. Reopen the original report from history to check whether a result was actually produced.

**What cannot be inferred from microscopy here?** This adapter answers a narrow public benchmark question using a paired-results table. A new blood-cell image has no authorized inference path in the Hub. Scientific conclusions about a patient or mechanical properties require evidence absent from that interface.

**Preparation exercise.** Run each dashboard example, retrieve its JSON, and identify the upstream tool, input units, uncertainty source and one limit. Then issue an unsupported request and a request naming two applications. Explain why neither should generate a scientific calculation.
