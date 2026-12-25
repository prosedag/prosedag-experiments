# Places

Places in `docs/` that may have to do with the change, in the order of the text.

1. `docs/specs/gloas/beacon-chain.md`, section "`ExecutionPayloadEnvelope`"

   ```
   execution_requests: ExecutionRequests
   ```

   *Note*: `ExecutionRequests` must list every kind of request that a payload can carry, because the envelope has no other field for them.

2. `docs/specs/gloas/beacon-chain.md`, section "`SignedExecutionPayloadEnvelope`"

   ```
   message: ExecutionPayloadEnvelope
   ```

   *Note*: `verify_execution_payload_envelope_signature` covers only `message`. Anything that needs protection must therefore be inside `message`.

3. `docs/specs/gloas/beacon-chain.md`, section "Beacon chain state transition function"

   ```
   `verify_execution_payload_envelope(state, signed_envelope, execution_engine)`.
   ```

   *Note*: `verify_execution_payload_envelope` only checks the envelope. It must not change `state`, because the payload is processed in the next block.

4. `docs/specs/gloas/beacon-chain.md`, section "Modified `process_withdrawals`"

   ```
   `process_withdrawals` must be called after
   ```

   *Note*: The withdrawals depend on the order in `process_block`. The parent's payload must come before them, and the bid must come after them.

5. `docs/specs/gloas/beacon-chain.md`, section "Removed `process_execution_payload`"

   ```
   `verify_execution_payload_envelope`, a pure verification helper called from
   ```

   *Note*: `on_execution_payload_envelope` is the only handler that calls this check. A payload that arrives in another way would not be checked.

6. `docs/specs/gloas/builder.md`, section "Builder activities"

   ```
   Builders have two optional activities: submitting bids and submitting payloads.
   ```

   *Note*: The two activities match the two network topics for builders. A new kind of message from builders would have to be added here.

7. `docs/specs/gloas/builder.md`, section "Constructing the `SignedExecutionPayloadBid`"

   ```
   proposer if the bid is accepted. The builder **MUST** have enough excess
   ```

   *Note*: `can_builder_cover_bid` makes this check. It must count the same pending payments as the builder does here.

8. `docs/specs/gloas/builder.md`, section "Constructing the `SignedExecutionPayloadEnvelope`"

   ```
   5. Set `envelope.parent_beacon_block_root` to be `block.parent_root`.
   ```

   *Note*: `verify_execution_payload_envelope` checks this field against the parent root in `state`. Both must be the root of the same block.

9. `docs/specs/gloas/fork-choice.md`, section "New `verify_execution_payload_envelope`"

   ```
   assert payload.parent_hash == state.latest_block_hash
   ```

   *Note*: `apply_parent_execution_payload` sets `latest_block_hash`. This check needs the hash of the last payload that was applied to `state`.

10. `docs/specs/gloas/fork.md`, section "Upgrading the state"

   ```
   builders=[],
   ```

   *Note*: `onboard_builders_from_pending_deposits` adds the first builders at the end of this function. Until then, the list must stay empty.

11. `docs/specs/gloas/light-client/sync-protocol.md`, section "New constants"

   ```
   `get_generalized_index(BeaconBlockBody, 'signed_execution_payload_bid', 'message', 'parent_block_hash')` (= 832)
   ```

   *Note*: The number depends on the order of the fields in `BeaconBlockBody` and in the bid. If a field moves, it must be computed again.

12. `docs/specs/gloas/p2p-interface.md`, section "Topics and messages"

   ```
   | `execution_payload_bid`       | `SignedExecutionPayloadBid`      |
   ```

   *Note*: The section on `execution_payload_bid` holds the checks for this topic. They expect a message of this type.

13. `docs/specs/gloas/p2p-interface.md`, section "New `execution_payload`"

   ```
   - _[REJECT]_ `payload.block_hash == bid.block_hash`
   ```

   *Note*: `bid` is the one in the block that the envelope names. A block commits to one payload, so one hash is enough here.

14. `docs/specs/gloas/p2p-interface.md`, section "New `execution_payload_bid`"

   ```
   - _[REJECT]_ `bid.builder_index` is a valid/active builder index -- i.e.
   ```

   *Note*: `process_execution_payload_bid` makes the same check again later. The builder's status must not change in between, or the two can disagree.

15. `docs/specs/gloas/p2p-interface.md`, section "ExecutionPayloadEnvelopesByRoot v1"

   ```
   No more than `MAX_REQUEST_PAYLOADS` may be requested at a time.
   ```

   *Note*: The list type of the request uses the same constant. A request with more entries than that could not be encoded.

16. `docs/specs/gloas/validator.md`, section "Signed execution payload bid"

   ```
   `should_build_on_full(store, head)` is true, otherwise
   ```

   *Note*: `should_build_on_full` decides which payload the proposer builds on. The bid must follow the same decision as the rest of the block.

17. `docs/specs/gloas/validator.md`, section "Payload attestations"

   ```
   The slot of the parent block is exactly one slot before the proposing slot.
   ```

   *Note*: `process_payload_attestation` accepts only attestations for the slot before the block. Older ones must be left out here.
