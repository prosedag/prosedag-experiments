`docs/` holds the CloudEvents specification. Please make this change, directly in the files.

- `docs/spec.md`, "Attribute Naming Convention": replace the camelCase convention with a new rule. Names of attributes MUST consist of lower-case letters (`a` to `z`) or digits (`0` to `9`), and MUST begin with a lower-case letter. They SHOULD be descriptive and terse, and SHOULD NOT exceed 20 characters. The reason: some protocols and languages treat names as case-sensitive and others do not, and one event can pass through several of them.
- Rename the attributes that `docs/spec.md` defines, for example `eventType` to `eventtype`, there and in the documents for the transports and for JSON.
- In the HTTP transport, the prefix `CE-` becomes `ce-`.
