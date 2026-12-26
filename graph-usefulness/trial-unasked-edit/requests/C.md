`docs/` holds the OpenTelemetry specification. Please make this change, directly in the files.

Add an optional span type to the tracing API and SDK, with the status "Development". It is a string that names the class of spans that a span belongs to, such as HTTP client requests or database calls. The semantic conventions define these classes.

- `docs/specification/trace/api.md`: describe the span type, and accept it as an optional parameter when a span is created. It cannot be changed afterwards, and an empty one counts as none. It starts with an ASCII letter, may then hold ASCII letters, digits, `_` and `.`, and has at most 255 characters. The API should not check this.
- `docs/specification/trace/sdk.md`: the SDK checks the syntax before it calls `ShouldSample`. If it is wrong, the SDK should report an error, and it creates the span without a type. A readable span must give access to the type.
