`docs/` holds the OpenTelemetry specification. Please make this change, directly in the files.

Add a new instrument, the synchronous Gauge, with the status "Experimental". It records a value that cannot be added up, at the moment when it changes.

- `docs/specification/metrics/api.md`: add the section in `draft.md` before "Asynchronous Gauge", with its text as it is.
- `docs/specification/metrics/sdk.md`: its default aggregation is the Last Value Aggregation.
