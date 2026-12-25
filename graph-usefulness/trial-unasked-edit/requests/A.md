`docs/` holds the consensus specifications of Ethereum. Please make this change, directly in the files.

Add EIP-7045 to the Deneb upgrade. An attestation from epoch `N` can then be included in a block, and passed on in the network, until the end of epoch `N+1`. Until now, both ended after one epoch's worth of slots.

- `docs/specs/deneb/beacon-chain.md`: add a modified `process_attestation` without the upper limit on the slot of inclusion. Add a modified `get_attestation_participation_flag_indices` that sets the timely target flag for every correct target, whatever the inclusion delay is.
- `docs/specs/deneb/p2p-interface.md`: for the topics `beacon_aggregate_and_proof` and `beacon_attestation_{subnet_id}`, replace the check with `ATTESTATION_PROPAGATION_SLOT_RANGE`. The new checks: the slot of the attestation is not in the future, and its epoch is the current or the previous one.
