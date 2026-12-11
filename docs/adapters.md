# Adapter development and interface contract

`GET /api/tools` returns the catalog, input and output JSON schemas, source, limitations and interface revision. `GET /api/availability` distinguishes installed packages, readable archives and reachable services. An online indicator is a reachability check; every real call still validates its result.

Submit a question, optional tool ID, routing mode and named parameters to `POST /api/run`. For example:
```json
{"question":"Compare cooling strategies","tool":"cooling","parameters":{"scenario":"normal","seed":57},"mode":"deterministic"}
```
Business outcomes are ok, missing, clarify, invalid, ambiguous, unsupported and unavailable. HTTP 422 concerns the outer request contract. A missing result lists the input names and parsed values. Send the original question with completed fields. Conflicting form and text values are rejected. Each completed attempt has an ID for `GET /api/runs/{id}` and `GET /api/runs/{id}/report`. The report is the retained JSON result itself.

## Example adapter

The public-condition adapter is a small working example with a fixture small enough to inspect by hand. Its input accepts c00 through c23. It checks the bundled file against a known digest before reading one record. It returns measured IoU differences with a unit, sampling count and archive citation. [Example implementation](../hub/adapters/microscopy.py)

1. Define a finite, extra-field-forbidding input model in the adapter. Document units, ranges, defaults and unsupported conditions. Preserve upstream defaults in provenance.
2. Implement a callable returning an Output. Metrics carry a label, value and unit; plotted series carry x/y units and paired coordinates. A reported failure must never carry an invented result. Bound subprocess or HTTP calls and keep destinations fixed.
3. Register a Tool in the registry, add routing vocabulary and implement any supported free-text unit conversion. The dashboard discovers the schemas for forms. Add an appropriate demo request in the frontend.
4. Add a direct-reference test at known inputs, a missing-input case, an incorrect-unit case and an unavailable-service case. Exercise the report and compare its content with the recorded response.

No document uploads or URL-fetch tool are exposed. Retrieved note text and downstream summaries are displayed as text; they are never fed back to the router for execution. The only subprocess command is a fixed Python worker module with JSON on stdin. The dashboard offers read-only operations; there are no destructive or outbound publishing tools to approve. The browser origin and host guards complement a loopback-only launch. Do not expose this service as an authenticated public gateway.
