`docs/` holds the OpenTelemetry specification. Please make this change, directly in the files.

The exporter for OTLP can now be configured for logs apart from the other signals.

- `docs/specification/protocol/exporter.md`, "Configuration Options": give each option an environment variable for logs, such as `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT` for the endpoint. The names follow those for metrics.
