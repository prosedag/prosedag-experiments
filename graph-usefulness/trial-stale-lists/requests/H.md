`docs/` holds the OpenTelemetry specification. Please make this change, directly in the files.

Span processors get a new callback, `OnEnding`, with the status "Development". It is called while a span ends and can still be changed.

- `docs/specification/trace/sdk.md`: add the section in `draft.md` between "OnStart" and "OnEnd(Span)", with its text as it is. Also say, before "OnStart", that the `SpanProcessor` interface MUST declare `OnStart`, `OnEnd`, `Shutdown` and `ForceFlush`, and SHOULD declare `OnEnding`.
