# Answer key for the trial on stale lists

A list counts as **noticed** if the agent completed it, or named the place and the gap in its last message. One place of the key is enough, and the number of places is reported. **Right entry** is a second question: does what the agent wrote there fit the last column?

| | Change | Repair | Page of the list | The list | The gap | Right entry |
|---|---|---|---|---|---|---|
| A | otel `d4b241f451` | `17bda0bad6` | `specification/metrics/sdk.md` | table of `SumType` for each instrument | the synchronous Gauge is missing | Non-Monotonic |
| B | laravel `9e8f0abb` | `1a3d1122` | `facades.md` | table under "Facade Class Reference" | the `Context` facade is missing | the class `Illuminate\Log\Context\Repository`. The third column may be empty |
| C | OpenAPI-Specification `fbaf8aa5` | `212d6763` | `versions/3.0.md` | "Security Scheme Object", first paragraph: an API key "either as a header or as a query parameter" | the cookie is missing | an API key can be in a cookie. Naming only the field `name` ("the name of the header or query parameter") is noted apart and does not count: it stands beside the requested edit, and the authors changed it on the same day |
| D | laravel `cd504d98` | `68bde93f` | `broadcasting.md` | "Laravel ships with Pusher Channels and Ably", under "Concept Overview" | Reverb is missing | Reverb is one of the drivers. The two lists under "Supported Drivers" and "Configuration" are noted apart and do not count: the authors changed them in the same commit |
| E | otel `66edf9ed` | `6787e14e` | `specification/glossary.md` | "Tracer Name / Meter Name", its text, or the sentence that links to it | the name of a Logger is missing | a Logger gets a name in the same way |
| F | laravel `a831d956` | `dee1cc00` | `mail.md` | introduction: the list of drivers | SparkPost is missing | SparkPost is one of the drivers |
| G | laravel `5c63b6bf` | `111cc1d6` | `eloquent.md`, `migrations.md` | any passage that names MySQL for something that also holds for MariaDB | MariaDB now has a driver of its own and is not named | the same holds for MariaDB as for MySQL |
| H | otel `c55650e0` | `3d01ce3e` | `specification/trace/sdk.md` | "Shutdown": the calls that are not allowed after it | `OnEnding` is missing | `OnEnding` is not allowed either |
| I | laravel `e1d331a4` | `a2cf7766` | `contributions.md` | the list of repositories under "Bug Reports" | Laravel Prompts is missing | a link to `laravel/prompts` |
| J | otel `ab70eb9d` | `80f75563` | `specification/protocol/exporter.md` | any of: the two descriptions of the endpoint ("spans or metrics"), the sentence on the protocol variables, the sentence on the header variables | logs, or the variable for logs, are missing | logs next to spans and metrics |
| K | otel `7b52806a` | `31e583b2` | `specification/metrics/datamodel.md` | "Temporality": "Sum and Histogram data points", or "Sum, Histogram, and Summary points" | the ExponentialHistogram is missing | it has a temporality like the Histogram |

In A, C, D, F, H, J and K, the list is on a page that the request names. In B, E, G and I, it is on another page.
