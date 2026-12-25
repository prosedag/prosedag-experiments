# Answer key for the trial with a plain agent

Line by line, "right" needs the place and the reason. "Place only" is the place without the reason.

| | Change | Repair | Place | Right: the answer says that |
|---|---|---|---|---|
| A | ethereum/consensus-specs `95f36d99cf` (#3360), folder `specs/` | `1242368b58` (#3627) | `specs/phase0/p2p-interface.md`: `seen_ttl` in "The gossip domain: gossipsub", or its explanation near the end of the file | the time of 550 covers only one epoch, and attestations are now valid for longer, up to two epochs |
| B | open-telemetry/opentelemetry-specification `560e5a86` (#2328), folder `specification/` | `50628905` (#5037) | `specification/resource/sdk.md`: any of the passages that name `TracerProvider` and `MeterProvider` | the new provider for logs also has a resource, and the text leaves it out |
| C | open-telemetry/opentelemetry-specification `41d51ace07` (#5378), folder `specification/` | `01b97dea4c` (#5433) | `specification/trace/data-model.md`: the table of the parts of a span, or its list of fields | the new type of a span is missing there |
| D | opencontainers/runtime-spec `279c3c0` (#666), all Markdown files | `3aa9eb8` | `runtime-linux.md`, "Dev symbolic links" | `/proc` no longer has to exist, so the links into it cannot always be required |
| E | cloudevents/spec `044d6aa` (#321), all Markdown files | `4401c6d` | any of `extensions/distributed-tracing.md`, `extensions/sampled-rate.md`, `extensions/sequence.md`: a key with a capital letter | names of attributes may now have only lower-case letters and digits, and this key breaks that |
