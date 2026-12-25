# Gloas -- Honest Builder

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Becoming a builder](#becoming-a-builder)
  - [Builder withdrawal credentials](#builder-withdrawal-credentials)
  - [Submit deposit](#submit-deposit)
  - [Process deposit](#process-deposit)
  - [Builder index](#builder-index)
  - [Activation](#activation)
- [Builder activities](#builder-activities)
  - [Constructing the `SignedExecutionPayloadBid`](#constructing-the-signedexecutionpayloadbid)
  - [Constructing the `DataColumnSidecar`s](#constructing-the-datacolumnsidecars)
    - [Modified `get_data_column_sidecars`](#modified-get_data_column_sidecars)
    - [Modified `get_data_column_sidecars_from_block`](#modified-get_data_column_sidecars_from_block)
  - [Constructing the `SignedExecutionPayloadEnvelope`](#constructing-the-signedexecutionpayloadenvelope)
  - [Honest payload withheld messages](#honest-payload-withheld-messages)

<!-- mdformat-toc end -->

## Introduction

This is an accompanying document which describes the expected actions of a
"builder" participating in the Ethereum proof-of-stake protocol.

**Definition (Builder role):** With the Gloas upgrade, the protocol introduces a new type of staked actor (not
a validator) called a *builder*. Since builders are not validators, they do not
perform validator duties (e.g., attesting and proposing) and therefore do not
earn yield on their stake. Builders have the option to produce execution
payloads by submitting bids. This document is a collection of guidelines for
builders. [-> @BC-Builder (depends_on)]

## Becoming a builder

### Builder withdrawal credentials

**Rule (Builder credential prefix):** When submitting a deposit to the deposit contract, the `withdrawal_credentials`
field determines whether the staked actor will be a validator or a builder. To
be recognized as a builder, the `withdrawal_credentials` must use the
`BUILDER_WITHDRAWAL_PREFIX`. [-> @definition:builder-role, @BC-is-builder-withdrawal-credential, @BC-bc-prefix (depends_on)]

**Rule (Credential field format):** The `withdrawal_credentials` field must be: [-> @rule:builder-credential-prefix, @BC-bc-prefix (depends_on)]

- `withdrawal_credentials[:1] == BUILDER_WITHDRAWAL_PREFIX` (`0x03`)
- `withdrawal_credentials[1:12] == b'\x00' * 11`
- `withdrawal_credentials[12:] == builder_execution_address`

Where `builder_execution_address` is an execution-layer address that will
receive withdrawals.

### Submit deposit

**Rule (Builder deposit fields):** Builders follow the same deposit process as validators, but with the
builder-specific withdrawal credentials. The deposit must include: [-> @rule:credential-field-format (depends_on)]

- `pubkey`: The builder's BLS public key.
- `withdrawal_credentials`: With the `BUILDER_WITHDRAWAL_PREFIX` (`0x03`)
  prefix.
- `amount`: At least `MIN_DEPOSIT_AMOUNT` gwei.
- `signature`: BLS signature over the deposit data.

### Process deposit

**Rule (Builder deposit processing):** The beacon chain processes builder deposits identically to validator deposits,
with the withdrawal credentials using `BUILDER_WITHDRAWAL_PREFIX`. [-> @BC-process-deposit-request, @BC-apply-deposit-for-builder, @BC-bc-prefix (depends_on)]

### Builder index

**Definition (Builder index assignment):** When the deposit is processed on the beacon chain, the builder is assigned a
unique `builder_index` within the builder registry. This index is used to
identify the builder in execution payload bids and envelopes. [-> @BC-add-builder-to-registry, @BC-get-index-for-new-builder (depends_on)]

### Activation

**Rule (Builder activation):** Builders become active once the epoch in which they were registered (assigned an
index) has been finalized. Since registrations occur as soon as deposits reach
the beacon chain, builders typically become active two epochs after submitting
their deposit. [-> @BC-is-active-builder (depends_on)]

**Exception (Activation at fork):** *Note*: At the fork, pending deposits with the `BUILDER_WITHDRAWAL_PREFIX` are
applied to the builder registry. The builder's `deposit_epoch` is set to the
epoch of the pending deposit, not the fork epoch. Therefore, if that epoch is
finalized at the fork, the builder will be immediately active. See
`onboard_builders_from_pending_deposits` for details. [-> @rule:builder-activation (qualifies); @FORK-onboard-builders-from-pending-deposits, @BC-bc-prefix (depends_on)]

## Builder activities

**Rule (Builder payment obligation):** Builders have two optional activities: submitting bids and submitting payloads.
Builders can submit bids to produce execution payloads. They can broadcast these
bids in the form of `SignedExecutionPayloadBid` objects. These objects encode a
commitment to reveal an execution payload in exchange for a payment. When their
bids are chosen by the corresponding proposer, builders are expected to
broadcast an accompanying `SignedExecutionPayloadEnvelope` object honoring the
commitment. If a proposer accepts a builder's bid, the builder will pay the
proposer what it promised whether it submits the payload or not. [-> @BC-process-execution-payload-bid, @BC-apply-parent-execution-payload, @BC-SignedExecutionPayloadBid, @BC-SignedExecutionPayloadEnvelope (depends_on)]

### Constructing the `SignedExecutionPayloadBid`

**Rule (Bid construction):** Builders can broadcast a payload bid for the current or the next slot's proposer
to include. They produce a `SignedExecutionPayloadBid` as follows. [-> @BC-SignedExecutionPayloadBid (depends_on)]

01. Set `bid.parent_block_hash` to be the parent hash of the constructed
    payload, that is `payload.parent_hash`.
02. Set `bid.parent_block_root` to be the head of the consensus chain. This can
    be obtained from the beacon state as
    `hash_tree_root(state.latest_block_header)`. The `parent_block_root` and
    `parent_block_hash` must be compatible, in the sense that they both should
    come from the same `state` and `store` by the method described in this and
    the previous point.
03. Construct an execution payload. This can be performed with an external
    execution engine via a call to `engine_getPayloadV6`.
04. Set `bid.block_hash` to be the block hash of the constructed payload, that
    is `payload.block_hash`.
05. **Rule (Setting bid RANDAO):** Set `bid.prev_randao` to be the previous RANDAO of the constructed payload,
    that is `payload.prev_randao`. This value **MUST** equal
    `get_randao_mix(parent_state, get_current_epoch(parent_state))`, where
    `parent_state` is the post-state of `bid.parent_block_root`. [-> @BC-process-execution-payload-bid (depends_on)]
06. **Rule (Setting fee recipient):** Set `bid.fee_recipient` to be an execution address to receive the payment.
    The proposer's preferred fee recipient is obtained from the
    `SignedProposerPreferences` whose `message.proposal_slot` matches `bid.slot`
    and whose `message.dependent_root` matches
    `get_proposer_dependent_root(parent_state, compute_epoch_at_slot(bid.slot))`,
    where `parent_state` is the post-state of `bid.parent_block_root`. [-> @P2P-g-prefs, @P2P-SignedProposerPreferences (depends_on)]
07. **Rule (Setting gas limit):** Set `bid.gas_limit` to be the gas limit of the constructed payload, which
    **MUST** satisfy
    `is_gas_limit_target_compatible(parent_gas_limit, bid.gas_limit, target_gas_limit)`,
    where `parent_gas_limit` is the `gas_limit` of the parent execution payload
    and `target_gas_limit` is the `target_gas_limit` in the
    `SignedProposerPreferences` referenced in step 6. [-> @P2P-g-bid, @P2P-SignedProposerPreferences (depends_on)]
08. Set `bid.builder_index` to be the index of the builder performing these
    actions.
09. **Rule (Setting bid slot):** Set `bid.slot` to be the slot for which this bid is aimed. This slot
    **MUST** be either the current slot or the next slot. [-> @rule:bid-gossip-slot (depends_on)]
10. **Rule (Setting bid value):** Set `bid.value` to be the value (in gwei) that the builder will pay the
    proposer if the bid is accepted. The builder **MUST** have enough excess
    balance to fulfill this bid and all pending payments. [-> @BC-can-builder-cover-bid (depends_on)]
11. **Rule (Setting execution payment):** Set `bid.execution_payment` to zero. A non-zero value indicates a trusted
    execution-layer payment. Bids with non-zero `execution_payment` **MUST NOT**
    be broadcast to the `execution_payload_bid` gossip topic. [-> @rule:zero-execution-payment (depends_on)]
12. Set `bid.blob_kzg_commitments` to be the `blobsbundle.commitments` field
    returned by `engine_getPayloadV6`.
13. **Rule (Setting requests root):** Set `bid.execution_requests_root` to `hash_tree_root(execution_requests)`,
    where `execution_requests` is the `ExecutionRequests` field returned by
    `engine_getPayloadV6`. [-> @BC-process-parent-execution-payload (depends_on)]

**Definition (Bid signing):** After building the `bid`, the builder obtains a `signature` of the bid by using: [-> @BC-bc-domains, @BC-ExecutionPayloadBid (depends_on)]

```python
def get_execution_payload_bid_signature(
    state: BeaconState, bid: ExecutionPayloadBid, privkey: int
) -> BLSSignature:
    domain = get_domain(state, DOMAIN_BEACON_BUILDER, compute_epoch_at_slot(bid.slot))
    signing_root = compute_signing_root(bid, domain)
    return bls.Sign(privkey, signing_root)
```

**Rule (Bid broadcast):** Then the builder assembles
`signed_execution_payload_bid = SignedExecutionPayloadBid(message=bid, signature=signature)`
and broadcasts it on the `execution_payload_bid` global gossip topic. [-> @definition:bid-signing, @BC-SignedExecutionPayloadBid, @P2P-g-bid (depends_on)]

### Constructing the `DataColumnSidecar`s

#### **Definition (get_data_column_sidecars) [@BLD-get-data-column-sidecars]:** Modified `get_data_column_sidecars`

> [edge: depends_on] -> @P2P-DataColumnSidecar

```python
def get_data_column_sidecars(
    # [Modified in Gloas:EIP7732]
    # Removed `signed_block_header`
    # [New in Gloas:EIP7732]
    beacon_block_root: Root,
    # [New in Gloas:EIP7732]
    slot: Slot,
    # [Modified in Gloas:EIP7732]
    # Removed `kzg_commitments`
    # [Modified in Gloas:EIP7732]
    # Removed `kzg_commitments_inclusion_proof`
    cells_and_kzg_proofs: Sequence[
        Tuple[Vector[Cell, CELLS_PER_EXT_BLOB], Vector[KZGProof, CELLS_PER_EXT_BLOB]]
    ],
) -> Sequence[DataColumnSidecar]:
    """
    Given a beacon block root and the cells/proofs associated with each blob
    in the corresponding payload, assemble the sidecars which can be
    distributed to peers.
    """
    sidecars = []
    for column_index in range(NUMBER_OF_COLUMNS):
        column_cells, column_proofs = [], []
        for cells, proofs in cells_and_kzg_proofs:
            column_cells.append(cells[column_index])
            column_proofs.append(proofs[column_index])
        sidecars.append(
            # [Modified in Gloas:EIP7732]
            DataColumnSidecar(
                index=column_index,
                column=column_cells,
                kzg_proofs=column_proofs,
                slot=slot,
                beacon_block_root=beacon_block_root,
            )
        )
    return sidecars
```

#### **Definition (get_data_column_sidecars_from_block):** Modified `get_data_column_sidecars_from_block`

> [edge: depends_on] -> @BLD-get-data-column-sidecars
> [edge: depends_on] -> @P2P-DataColumnSidecar

*Note*: The function `get_data_column_sidecars_from_block` is modified to use
`beacon_block_root` instead of header and inclusion proof computations.

```python
def get_data_column_sidecars_from_block(
    signed_block: SignedBeaconBlock,
    cells_and_kzg_proofs: Sequence[
        Tuple[Vector[Cell, CELLS_PER_EXT_BLOB], Vector[KZGProof, CELLS_PER_EXT_BLOB]]
    ],
) -> Sequence[DataColumnSidecar]:
    """
    Given a signed block and the cells/proofs associated with each blob in the
    block, assemble the sidecars which can be distributed to peers.
    """
    beacon_block_root = hash_tree_root(signed_block.message)
    return get_data_column_sidecars(
        beacon_block_root,
        signed_block.message.slot,
        cells_and_kzg_proofs,
    )
```

### Constructing the `SignedExecutionPayloadEnvelope`

**Rule (Envelope reveal duty):** When the proposer publishes a valid `SignedBeaconBlock` containing a signed
commitment by the builder, the builder is later expected to broadcast the
corresponding `SignedExecutionPayloadEnvelope` that fulfills this commitment.
See below for a special case of an *honestly withheld payload*. [-> @BC-SignedExecutionPayloadEnvelope (depends_on)] [ref: @exception:honest-payload-withholding]

**Rule (Envelope construction):** To construct the `ExecutionPayloadEnvelope` the builder must perform the
following steps. We alias `block` to be the corresponding `BeaconBlock` and
alias `bid` to be the committed `ExecutionPayloadBid` in
`block.body.signed_execution_payload_bid.message`. [-> @BC-ExecutionPayloadEnvelope, @BC-ExecutionPayloadBid (depends_on)]

1. **Rule (Setting envelope payload):** Set `envelope.payload` to be the `ExecutionPayload` constructed when creating
   the corresponding bid. This payload **MUST** have the same block hash as
   `bid.block_hash`. [-> @FC-verify-execution-payload-envelope, @BC-ExecutionPayload (depends_on)]
2. Set `envelope.execution_requests` to be the `ExecutionRequests` associated
   with `payload`.
3. **Rule (Setting envelope builder):** Set `envelope.builder_index` to be the index of the builder performing these
   steps. This field **MUST** be `bid.builder_index`. [-> @FC-verify-execution-payload-envelope (depends_on)]
4. Set `envelope.beacon_block_root` to be `hash_tree_root(block)`.
5. Set `envelope.parent_beacon_block_root` to be `block.parent_root`.

**Definition (Envelope signing):** After preparing the `envelope` the builder signs it using: [-> @BC-bc-domains, @BC-ExecutionPayloadEnvelope, @FC-verify-execution-payload-envelope-signature (depends_on)]

```python
def get_execution_payload_envelope_signature(
    state: BeaconState, envelope: ExecutionPayloadEnvelope, privkey: int
) -> BLSSignature:
    domain = get_domain(state, DOMAIN_BEACON_BUILDER, compute_epoch_at_slot(state.slot))
    signing_root = compute_signing_root(envelope, domain)
    return bls.Sign(privkey, signing_root)
```

**Rule (Envelope broadcast):** Then the builder assembles
`signed_execution_payload_envelope = SignedExecutionPayloadEnvelope(message=envelope, signature=signature)`
and broadcasts it on the `execution_payload` global gossip topic. [-> @definition:envelope-signing, @BC-SignedExecutionPayloadEnvelope, @P2P-g-envelope (depends_on)]

### Honest payload withheld messages

**Exception (Honest payload withholding):** An honest builder that has seen a `SignedBeaconBlock` referencing his signed
bid, but that block was not timely and thus it is not the head of the builder's
chain, may choose to withhold their execution payload. For this, the builder
should act as if no block was produced and not broadcast the payload. [-> @rule:envelope-reveal-duty (qualifies)]
