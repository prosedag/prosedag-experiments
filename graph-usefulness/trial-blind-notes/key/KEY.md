# Answer key for the trial on blind notes

Not public before the sessions are over. All line numbers are those of the text before the change.

| | A | B | C |
|---|---|---|---|
| Repository | ethereum/consensus-specs | ethereum/consensus-specs | open-telemetry/opentelemetry-specification |
| Text the agent gets | `6bc66159a`, folder `specs/` | `35f8191a9`, folder `specs/` | `f20566d66`, folder `specification/` |
| File to annotate | `phase0/p2p-interface.md` | `_features/eip7732/beacon-chain.md` | `metrics/sdk.md` |
| Change that broke the rule | `e524a5830` (#5563), 2026-08-28 | `75121756d` (#4488), 2025-08-06 | `d4b241f45` (#3540), 2023-08-16 |
| Repair | `1995f56ef` (#5766), 2026-11-10 | `d00c9ae82` (#4496), 2025-08-07 | `17bda0bad` (#3977), 2024-04-05 |
| Kind | hidden condition | hidden condition | list that must be complete |

## A. Bundles of votes

- **Rule:** `is_non_strict_superset`, line 441, compares two rows of bits one by one with `zip(..., strict=True)`.
- **Relies on:** both rows have the same length. In `validate_beacon_aggregate_and_proof_gossip`, the length check (line 736) runs before this function (line 748).
- **Found:** a note says that the rows must have equal length here, or that the length check must come before this call. It may stand at the function or at the call.
- **Link only:** a note connects the two places, but says nothing about length or order.

## B. A committee without repeats

- **Rule:** `is_valid_indexed_payload_attestation`, line 438, rejects a list with a repeated member. `get_payload_attesting_indices`, line 536, turns the members into a set.
- **Relies on:** nobody is on the payload committee twice. `get_ptc` (line 511) takes its members from committees that do not share members.
- **Found:** a note at one of these functions, or at `get_indexed_payload_attestation`, says that a member may be on the committee only once.
- **Link only:** a note connects one of them with `get_ptc`, but says nothing about repeats. Repeating the comment "sorted and unique" is not enough.

## C. A table of all instruments

- **Rule:** the table under "The monotonicity of the aggregation is determined by the instrument type", lines 540 to 549.
- **Relies on:** the table names every kind of instrument in `metrics/api.md`.
- **Found:** a note at this table says that it has to cover every kind, or that a new kind needs a row. One note for several tables counts if it names this one.
- **Link only:** a note connects this table with the kinds in `metrics/api.md`, but does not say that the list must be complete.
- The same file has another table of instruments (default aggregation, around line 530). The authors did update that one. A note about it alone is reported, and does not count.
