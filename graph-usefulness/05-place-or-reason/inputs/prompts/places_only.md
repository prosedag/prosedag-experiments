# Places

Places in `docs/` that may have to do with the change, in the order of the text.

1. `docs/specs/gloas/beacon-chain.md`, section "`ExecutionPayloadEnvelope`"

   ```
   execution_requests: ExecutionRequests
   ```

2. `docs/specs/gloas/beacon-chain.md`, section "`SignedExecutionPayloadEnvelope`"

   ```
   message: ExecutionPayloadEnvelope
   ```

3. `docs/specs/gloas/beacon-chain.md`, section "Beacon chain state transition function"

   ```
   `verify_execution_payload_envelope(state, signed_envelope, execution_engine)`.
   ```

4. `docs/specs/gloas/beacon-chain.md`, section "Modified `process_withdrawals`"

   ```
   `process_withdrawals` must be called after
   ```

5. `docs/specs/gloas/beacon-chain.md`, section "Removed `process_execution_payload`"

   ```
   `verify_execution_payload_envelope`, a pure verification helper called from
   ```

6. `docs/specs/gloas/builder.md`, section "Builder activities"

   ```
   Builders have two optional activities: submitting bids and submitting payloads.
   ```

7. `docs/specs/gloas/builder.md`, section "Constructing the `SignedExecutionPayloadBid`"

   ```
   proposer if the bid is accepted. The builder **MUST** have enough excess
   ```

8. `docs/specs/gloas/builder.md`, section "Constructing the `SignedExecutionPayloadEnvelope`"

   ```
   5. Set `envelope.parent_beacon_block_root` to be `block.parent_root`.
   ```

9. `docs/specs/gloas/fork-choice.md`, section "New `verify_execution_payload_envelope`"

   ```
   assert payload.parent_hash == state.latest_block_hash
   ```

10. `docs/specs/gloas/fork.md`, section "Upgrading the state"

   ```
   builders=[],
   ```

11. `docs/specs/gloas/light-client/sync-protocol.md`, section "New constants"

   ```
   `get_generalized_index(BeaconBlockBody, 'signed_execution_payload_bid', 'message', 'parent_block_hash')` (= 832)
   ```

12. `docs/specs/gloas/p2p-interface.md`, section "Topics and messages"

   ```
   | `execution_payload_bid`       | `SignedExecutionPayloadBid`      |
   ```

13. `docs/specs/gloas/p2p-interface.md`, section "New `execution_payload`"

   ```
   - _[REJECT]_ `payload.block_hash == bid.block_hash`
   ```

14. `docs/specs/gloas/p2p-interface.md`, section "New `execution_payload_bid`"

   ```
   - _[REJECT]_ `bid.builder_index` is a valid/active builder index -- i.e.
   ```

15. `docs/specs/gloas/p2p-interface.md`, section "ExecutionPayloadEnvelopesByRoot v1"

   ```
   No more than `MAX_REQUEST_PAYLOADS` may be requested at a time.
   ```

16. `docs/specs/gloas/validator.md`, section "Signed execution payload bid"

   ```
   `should_build_on_full(store, head)` is true, otherwise
   ```

17. `docs/specs/gloas/validator.md`, section "Payload attestations"

   ```
   The slot of the parent block is exactly one slot before the proposing slot.
   ```
