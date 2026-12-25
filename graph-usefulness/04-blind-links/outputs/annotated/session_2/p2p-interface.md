# Gloas -- Networking

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Modification in Gloas](#modification-in-gloas)
  - [Configuration](#configuration)
  - [Containers](#containers)
    - [Modified `DataColumnSidecar`](#modified-datacolumnsidecar)
    - [New `ProposerPreferences`](#new-proposerpreferences)
    - [New `SignedProposerPreferences`](#new-signedproposerpreferences)
  - [Helpers](#helpers)
    - [Modified `Seen`](#modified-seen)
    - [Modified `compute_fork_version`](#modified-compute_fork_version)
    - [Modified `verify_data_column_sidecar_kzg_proofs`](#modified-verify_data_column_sidecar_kzg_proofs)
    - [Modified `verify_data_column_sidecar`](#modified-verify_data_column_sidecar)
  - [The gossip domain: gossipsub](#the-gossip-domain-gossipsub)
    - [Topics and messages](#topics-and-messages)
      - [Global topics](#global-topics)
        - [Modified `beacon_aggregate_and_proof`](#modified-beacon_aggregate_and_proof)
        - [Modified `beacon_block`](#modified-beacon_block)
        - [New `execution_payload`](#new-execution_payload)
        - [New `payload_attestation_message`](#new-payload_attestation_message)
        - [New `execution_payload_bid`](#new-execution_payload_bid)
        - [New `proposer_preferences`](#new-proposer_preferences)
      - [Attestation subnets](#attestation-subnets)
        - [Modified `beacon_attestation_{subnet_id}`](#modified-beacon_attestation_subnet_id)
      - [Blob subnets](#blob-subnets)
        - [Modified `data_column_sidecar_{subnet_id}`](#modified-data_column_sidecar_subnet_id)
  - [The Req/Resp domain](#the-reqresp-domain)
    - [Messages](#messages)
      - [BeaconBlocksByRange v2](#beaconblocksbyrange-v2)
      - [BeaconBlocksByRoot v2](#beaconblocksbyroot-v2)
      - [ExecutionPayloadEnvelopesByRange v1](#executionpayloadenvelopesbyrange-v1)
      - [ExecutionPayloadEnvelopesByRoot v1](#executionpayloadenvelopesbyroot-v1)

<!-- mdformat-toc end -->

## Introduction

This document contains the consensus-layer networking specifications for Gloas.

The specification of these changes continues in the same format as the network
specifications of previous upgrades, and assumes them as pre-requisite.

## Modification in Gloas

### **Definition (Envelope request limit):** Configuration

| Name                   | Value          | Description                                                       |
| ---------------------- | -------------- | ----------------------------------------------------------------- |
| `MAX_REQUEST_PAYLOADS` | `2**7` (= 128) | Maximum number of execution payload envelopes in a single request |

### Containers

#### **Definition (DataColumnSidecar) [@P2P-DataColumnSidecar]:** Modified `DataColumnSidecar`

**Rule (KZG commitments location) [@P2P-kzg-location]:** *Note*: The `signed_block_header`, `kzg_commitments`, and
`kzg_commitments_inclusion_proof` fields have been removed from
`DataColumnSidecar` in Gloas as header and inclusion proof verifications are no
longer required in Gloas. The KZG commitments are now located at
`block.body.signed_execution_payload_bid.message.blob_kzg_commitments` where
`block` is the `BeaconBlock` associated with `beacon_block_root`. [-> @P2P-DataColumnSidecar, @BC-ExecutionPayloadBid (depends_on)]

```python
class DataColumnSidecar(Container):
    index: ColumnIndex
    column: List[Cell, MAX_BLOB_COMMITMENTS_PER_BLOCK]
    # [Modified in Gloas:EIP7732]
    # Removed `kzg_commitments`
    kzg_proofs: List[KZGProof, MAX_BLOB_COMMITMENTS_PER_BLOCK]
    # [Modified in Gloas:EIP7732]
    # Removed `signed_block_header`
    # [Modified in Gloas:EIP7732]
    # Removed `kzg_commitments_inclusion_proof`
    # [New in Gloas:EIP7732]
    slot: Slot
    # [New in Gloas:EIP7732]
    beacon_block_root: Root
```

#### **Definition (ProposerPreferences) [@P2P-ProposerPreferences]:** New `ProposerPreferences`

*[New in Gloas:EIP7732]*

```python
class ProposerPreferences(Container):
    dependent_root: Root
    proposal_slot: Slot
    validator_index: ValidatorIndex
    fee_recipient: ExecutionAddress
    target_gas_limit: uint64
```

#### **Definition (SignedProposerPreferences) [@P2P-SignedProposerPreferences]:** New `SignedProposerPreferences`

> [edge: depends_on] -> @P2P-ProposerPreferences

*[New in Gloas:EIP7732]*

```python
class SignedProposerPreferences(Container):
    message: ProposerPreferences
    signature: BLSSignature
```

### Helpers

#### Modified `Seen`

```python
@dataclass
class Seen:
    proposer_slots: Set[Tuple[ValidatorIndex, Slot]]
    aggregator_epochs: Set[Tuple[ValidatorIndex, Epoch]]
    aggregate_data_roots: Dict[Tuple[Root, CommitteeIndex], Set[Tuple[boolean, ...]]]
    voluntary_exit_indices: Set[ValidatorIndex]
    proposer_slashing_indices: Set[ValidatorIndex]
    attester_slashing_indices: Set[ValidatorIndex]
    attestation_validator_epochs: Set[Tuple[ValidatorIndex, Epoch]]
    sync_contribution_aggregator_slots: Set[Tuple[ValidatorIndex, Slot, uint64]]
    sync_contribution_data: Dict[Tuple[Slot, Root, uint64], Set[Tuple[boolean, ...]]]
    sync_message_validator_slots: Set[Tuple[Slot, ValidatorIndex, uint64]]
    bls_to_execution_change_indices: Set[ValidatorIndex]
    data_column_sidecar_tuples: Set[Tuple[Slot, ValidatorIndex, ColumnIndex]]
    # [Modified in Gloas:EIP7732]
    # Removed `partial_data_column_headers`
```

#### **Definition (compute_fork_version) [@P2P-compute-fork-version]:** Modified `compute_fork_version`

> [edge: depends_on] -> @FORK-fork-config

```python
def compute_fork_version(epoch: Epoch) -> Version:
    """
    Return the fork version at the given ``epoch``.
    """
    if epoch >= GLOAS_FORK_EPOCH:
        return GLOAS_FORK_VERSION
    if epoch >= FULU_FORK_EPOCH:
        return FULU_FORK_VERSION
    if epoch >= ELECTRA_FORK_EPOCH:
        return ELECTRA_FORK_VERSION
    if epoch >= DENEB_FORK_EPOCH:
        return DENEB_FORK_VERSION
    if epoch >= CAPELLA_FORK_EPOCH:
        return CAPELLA_FORK_VERSION
    if epoch >= BELLATRIX_FORK_EPOCH:
        return BELLATRIX_FORK_VERSION
    if epoch >= ALTAIR_FORK_EPOCH:
        return ALTAIR_FORK_VERSION
    return GENESIS_FORK_VERSION
```

#### **Rule (verify_data_column_sidecar_kzg_proofs) [@P2P-verify-data-column-sidecar-kzg-proofs]:** Modified `verify_data_column_sidecar_kzg_proofs`

> [edge: depends_on] -> @P2P-DataColumnSidecar

```python
def verify_data_column_sidecar_kzg_proofs(
    sidecar: DataColumnSidecar,
    # [New in Gloas:EIP7732]
    kzg_commitments: List[KZGCommitment, MAX_BLOB_COMMITMENTS_PER_BLOCK],
) -> bool:
    """
    Verify if the KZG proofs are correct.
    """
    # The column index also represents the cell index
    cell_indices = [CellIndex(sidecar.index)] * len(sidecar.column)

    # Batch verify that the cells match the corresponding commitments and proofs
    return verify_cell_kzg_proof_batch(
        # [Modified in Gloas:EIP7732]
        commitments_bytes=kzg_commitments,
        cell_indices=cell_indices,
        cells=sidecar.column,
        proofs_bytes=sidecar.kzg_proofs,
    )
```

#### **Rule (verify_data_column_sidecar) [@P2P-verify-data-column-sidecar]:** Modified `verify_data_column_sidecar`

> [edge: depends_on] -> @P2P-DataColumnSidecar

```python
def verify_data_column_sidecar(
    sidecar: DataColumnSidecar,
    # [New in Gloas:EIP7732]
    kzg_commitments: List[KZGCommitment, MAX_BLOB_COMMITMENTS_PER_BLOCK],
) -> bool:
    """
    Verify if the data column sidecar is valid.
    """
    # The sidecar index must be within the valid range
    if sidecar.index >= NUMBER_OF_COLUMNS:
        return False

    # [Modified in Gloas:EIP7732]
    # A sidecar for zero blobs is invalid
    if len(sidecar.column) == 0:
        return False

    # [Modified in Gloas:EIP7732]
    # The column length must be equal to the number of commitments/proofs
    if len(sidecar.column) != len(kzg_commitments) or len(sidecar.column) != len(
        sidecar.kzg_proofs
    ):
        return False

    return True
```

### The gossip domain: gossipsub

Some gossip meshes are upgraded in Gloas to support upgraded types.

#### Topics and messages

Topics follow the same specification as in prior upgrades.

**Definition (Beacon block topic type):** The `beacon_block` topic is updated to support the modified type [-> @BC-BeaconBlockBody (depends_on)]

| Name           | Message Type        |
| -------------- | ------------------- |
| `beacon_block` | `SignedBeaconBlock` |

**Definition (New gossip topics) [@P2P-g-topics]:** The new topics along with the type of the `data` field of a gossipsub message
are given in this table: [-> @BC-SignedExecutionPayloadBid, @BC-SignedExecutionPayloadEnvelope, @BC-PayloadAttestationMessage, @P2P-SignedProposerPreferences (depends_on)]

| Name                          | Message Type                     |
| ----------------------------- | -------------------------------- |
| `execution_payload_bid`       | `SignedExecutionPayloadBid`      |
| `execution_payload`           | `SignedExecutionPayloadEnvelope` |
| `payload_attestation_message` | `PayloadAttestationMessage`      |
| `proposer_preferences`        | `SignedProposerPreferences`      |

##### Global topics

Gloas introduces new global topics for execution bid, execution payload and
payload attestation.

###### **Rule (Aggregate topic validation):** Modified `beacon_aggregate_and_proof`

Let `block` be the beacon block corresponding to
`aggregate.data.beacon_block_root`.

The following validations are added:

- **Rule (Aggregate index range):** _[REJECT]_ `aggregate.data.index < 2`.
- **Rule (Aggregate same-slot index):** _[REJECT]_ `aggregate.data.index == 0` if `block.slot == aggregate.data.slot`.
- **Rule (Aggregate payload validity):** _[REJECT]_ If `aggregate.data.index == 1` (payload present for a past block)
  the corresponding execution payload for `block` passes validation.
- **Rule (Aggregate payload seen):** _[IGNORE]_ When `aggregate.data.index == 1` (payload present for a past
  block), the corresponding execution payload for `block` has been seen (a
  client MAY queue attestations for processing once the payload is retrieved and
  SHOULD request the payload envelope via `ExecutionPayloadEnvelopesByRoot`
  using `aggregate.data.beacon_block_root`). [-> @BC-SignedExecutionPayloadEnvelope, @P2P-req-env-root (depends_on)]

**Exception (Aggregate zero-index removed):** The following validations are removed: [-> @rule:aggregate-topic-validation (qualifies)]

- _[REJECT]_ `aggregate.data.index == 0`.

###### **Rule (Block topic validation):** Modified `beacon_block`

> [edge: depends_on] -> @definition:beacon-block-topic-type

*[Modified in Gloas:EIP7732]*

**Rule (Block topic payload type):** The *type* of the payload of this topic changes to the (modified)
`SignedBeaconBlock` found in [the beacon-chain changes](./beacon-chain.md). [-> @BC-BeaconBlockBody (depends_on)]

**Exception (Removed payload checks):** There are no new validations for this topic. However, all validations with
regards to the `ExecutionPayload` are removed: [-> @rule:block-topic-validation (qualifies)]

- _[REJECT]_ The block's execution payload timestamp is correct with respect to
  the slot -- i.e.
  `execution_payload.timestamp == compute_time_at_slot(state, block.slot)`.
- If `execution_payload` verification of block's parent by an execution node is
  *not* complete:
  - [REJECT] The block's parent (defined by `block.parent_root`) passes all
    validation (excluding execution node verification of the
    `block.body.execution_payload`).
- otherwise:
  - [IGNORE] The block's parent (defined by `block.parent_root`) passes all
    validation (including execution node verification of the
    `block.body.execution_payload`).

**Rule (Bid-based block checks):** And instead the following validations are set in place with the alias
`bid = block.body.signed_execution_payload_bid.message`: [-> @BC-BeaconBlockBody, @BC-ExecutionPayloadBid (depends_on)]

- **Rule (Block KZG limit):** _[REJECT]_ The length of KZG commitments is less than or equal to the
  limitation defined in the consensus layer -- i.e. validate that
  `len(bid.blob_kzg_commitments) <= get_blob_parameters(get_current_epoch(state)).max_blobs_per_block`
- **Rule (Parent payload seen):** _[IGNORE]_ The block's parent execution payload (defined by
  `bid.parent_block_hash`) has been seen (via gossip or non-gossip sources) (a
  client MAY queue blocks for processing once the parent payload is retrieved).
- **Rule (Parent payload validity):** If `execution_payload` verification of block's execution payload parent by an
  execution node **is complete**:
  - [REJECT] The block's execution payload parent (defined by
    `bid.parent_block_hash`) passes all validation.
- **Rule (Bid parent match):** [REJECT] The bid's parent (defined by `bid.parent_block_root`) equals the
  block's parent (defined by `block.parent_root`).

###### **Rule (Envelope topic validation) [@P2P-g-envelope]:** New `execution_payload`

> [edge: depends_on] -> @P2P-g-topics

This topic is used to propagate execution payload messages as
`SignedExecutionPayloadEnvelope`.

**Rule (Envelope forwarding checks):** The following validations MUST pass before forwarding the
`signed_execution_payload_envelope` on the network, assuming the alias
`envelope = signed_execution_payload_envelope.message`,
`payload = envelope.payload`: [-> @BC-SignedExecutionPayloadEnvelope (depends_on)]

- **Rule (Envelope block seen):** _[IGNORE]_ The envelope's block root `envelope.beacon_block_root` has been
  seen (via gossip or non-gossip sources) (a client MAY queue payload for
  processing once the block is retrieved).
- **Rule (Single envelope per builder):** _[IGNORE]_ The node has not seen another valid
  `SignedExecutionPayloadEnvelope` for this block root from this builder.
- **Rule (Envelope finalized slot):** _[IGNORE]_ The envelope is from a slot greater than or equal to the latest
  finalized slot -- i.e. validate that
  `envelope.payload.slot_number >= compute_start_slot_at_epoch(store.finalized_checkpoint.epoch)`

Let `block` be the block with `envelope.beacon_block_root`. Let `bid` alias
`block.body.signed_execution_payload_bid.message` (notice that this can be
obtained from the `state.latest_execution_payload_bid`)

- **Rule (Envelope block validity):** _[REJECT]_ `block` passes validation.
- **Rule (Envelope slot match):** _[REJECT]_ `block.slot` equals `envelope.payload.slot_number`.
- **Rule (Envelope builder match):** _[REJECT]_ `envelope.builder_index == bid.builder_index` [-> @BC-ExecutionPayloadBid (depends_on)]
- **Rule (Envelope block hash):** _[REJECT]_ `payload.block_hash == bid.block_hash` [-> @BC-ExecutionPayloadBid (depends_on)]
- **Rule (Envelope requests root):** _[REJECT]_
  `hash_tree_root(envelope.execution_requests) == bid.execution_requests_root` [-> @BC-ExecutionPayloadBid (depends_on)]
- **Rule (Envelope gossip signature):** _[REJECT]_ `signed_execution_payload_envelope.signature` is valid as verified
  by `verify_execution_payload_envelope_signature`. [-> @FC-verify-execution-payload-envelope-signature (depends_on)]

###### **Rule (Payload attestation topic) [@P2P-g-ptc]:** New `payload_attestation_message`

> [edge: depends_on] -> @P2P-g-topics

This topic is used to propagate signed payload attestation message.

**Rule (Attestation forwarding checks):** The following validations MUST pass before forwarding the
`payload_attestation_message` on the network, assuming the alias
`data = payload_attestation_message.data`: [-> @BC-PayloadAttestationMessage (depends_on)]

- **Rule (Attestation current slot):** _[IGNORE]_ The message's slot is for the current slot (with a
  `MAXIMUM_GOSSIP_CLOCK_DISPARITY` allowance), i.e. `data.slot == current_slot`.
- **Rule (First attestation message):** _[IGNORE]_ The `payload_attestation_message` is the first valid message
  received from the validator with index
  `payload_attestation_message.validator_index`.
- **Rule (Attested block seen):** _[IGNORE]_ The message's block `data.beacon_block_root` has been seen (via
  gossip or non-gossip sources) (a client MAY queue attestation for processing
  once the block is retrieved. Note a client might want to request payload
  after).
- **Rule (Attested block slot):** _[IGNORE]_ The block referenced by `data.beacon_block_root` is at slot
  `data.slot`, i.e. the block has `block.slot == data.slot`.
- **Rule (Attested block validity):** _[REJECT]_ The message's block `data.beacon_block_root` passes validation.
- **Rule (Committee membership check):** _[REJECT]_ The message's validator index is within the payload committee in
  `get_ptc(state, data.slot)`. The `state` is the head state corresponding to
  processing the block up to the current slot as determined by the fork choice. [-> @BC-get-ptc (depends_on)]
- **Rule (Attestation signature check):** _[REJECT]_ `payload_attestation_message.signature` is valid with respect to
  the validator's public key.

###### **Rule (Bid topic validation) [@P2P-g-bid]:** New `execution_payload_bid`

> [edge: depends_on] -> @P2P-g-topics

This topic is used to propagate signed bids as `SignedExecutionPayloadBid`.

**Rule (Bid forwarding checks):** The following validations MUST pass before forwarding the
`signed_execution_payload_bid` on the network, assuming the alias
`bid = signed_execution_payload_bid.message`, the alias
`signed_proposer_preferences` for the validated `SignedProposerPreferences`
whose `message.proposal_slot` is `bid.slot` and `message.dependent_root` is
`get_proposer_dependent_root(parent_state, compute_epoch_at_slot(bid.slot))`,
where `parent_state` is the post-state of `bid.parent_block_root`, and the alias
`proposer_preferences = signed_proposer_preferences.message`: [-> @BC-SignedExecutionPayloadBid, @P2P-SignedProposerPreferences, @P2P-g-prefs (depends_on)]

- **Rule (Bid gossip slot):** _[IGNORE]_ `bid.slot` is the current slot or the next slot.
- **Rule (Matching preferences seen):** _[IGNORE]_ The matching `signed_proposer_preferences` has been seen.
- **Rule (Bid builder active):** _[REJECT]_ `bid.builder_index` is a valid/active builder index -- i.e.
  `is_active_builder(state, bid.builder_index)` returns `True`. [-> @BC-is-active-builder (depends_on)]
- **Rule (Zero execution payment):** _[REJECT]_ `bid.execution_payment == 0`. [-> @BC-ExecutionPayloadBid (depends_on)]
- **Rule (Bid fee recipient match):** _[REJECT]_ `bid.fee_recipient == proposer_preferences.fee_recipient`. [-> @P2P-ProposerPreferences (depends_on)]
- **Rule (Bid KZG limit):** _[REJECT]_ The length of KZG commitments is less than or equal to the
  limitation defined in the consensus layer -- i.e. validate that
  `len(bid.blob_kzg_commitments) <= get_blob_parameters(compute_epoch_at_slot(bid.slot)).max_blobs_per_block`.
- **Rule (First signed bid):** _[IGNORE]_ this is the first signed bid seen with a valid signature from the
  given builder for this slot.
- **Rule (Highest value bid):** _[IGNORE]_ this bid is the highest value bid seen for the tuple
  `(bid.slot, bid.parent_block_hash, bid.parent_block_root)`.
- **Rule (Bid value coverage):** _[IGNORE]_ `bid.value` is less or equal than the builder's excess balance --
  i.e. `can_builder_cover_bid(state, builder_index, amount)` returns `True`. [-> @BC-can-builder-cover-bid (depends_on)]
- **Rule (Bid gas limit compatibility):** _[IGNORE]_ `bid.parent_block_hash` is the block hash of a known execution
  payload in fork choice and
  `is_gas_limit_target_compatible(parent_gas_limit, bid.gas_limit, proposer_preferences.target_gas_limit)`
  is `True` where `parent_gas_limit` is the `gas_limit` of that execution
  payload. [-> @P2P-ProposerPreferences (depends_on)]
- **Rule (Known bid parent root):** _[IGNORE]_ `bid.parent_block_root` is the hash tree root of a known beacon
  block in fork choice.
- **Rule (Bid above parent slot):** _[REJECT]_ The bid is for a higher slot than its parent block -- i.e. validate
  that `bid.slot` is greater than the slot of the block with root
  `bid.parent_block_root`.
- **Rule (Bid RANDAO mix):** _[REJECT]_ `bid.prev_randao` is the correct RANDAO mix -- i.e. validate that
  `bid.prev_randao == get_randao_mix(parent_state, get_current_epoch(parent_state))`.
- **Rule (Bid gossip signature):** _[REJECT]_ `signed_execution_payload_bid.signature` is valid with respect to
  the `bid.builder_index`. [-> @BC-verify-execution-payload-bid-signature (depends_on)]

```python
def is_gas_limit_target_compatible(
    parent_gas_limit: uint64, gas_limit: uint64, target_gas_limit: uint64
) -> bool:
    """
    Check if ``gas_limit`` is compatible with ``target_gas_limit`` under the
    EIP-1559 transition rule from ``parent_gas_limit``.
    """
    max_gas_limit_difference = max(parent_gas_limit // 1024, 1) - 1
    min_gas_limit = parent_gas_limit - max_gas_limit_difference
    max_gas_limit = parent_gas_limit + max_gas_limit_difference

    if target_gas_limit >= min_gas_limit and target_gas_limit <= max_gas_limit:
        return gas_limit == target_gas_limit
    if target_gas_limit > max_gas_limit:
        return gas_limit == max_gas_limit
    return gas_limit == min_gas_limit
```

**Rule (Bid spam prevention):** *Note*: Implementations SHOULD include DoS prevention measures to mitigate spam
from malicious builders submitting numerous bids with minimal value increments.
Possible strategies include: (1) only forwarding bids that exceed the current
highest bid by a minimum threshold, or (2) forwarding only the highest observed
bid at regular time intervals. [-> @P2P-g-bid (depends_on)]

###### **Rule (Proposer preferences topic) [@P2P-g-prefs]:** New `proposer_preferences`

> [edge: depends_on] -> @P2P-g-topics
> [edge: depends_on] -> @P2P-ProposerPreferences

*[New in Gloas:EIP7732]*

This topic is used to propagate signed proposer preferences as
`SignedProposerPreferences`. These messages allow validators to communicate
their preferred `fee_recipient` and `target_gas_limit` to builders.

**Rule (Preference forwarding checks):** The following validations MUST pass before forwarding the
`signed_proposer_preferences` on the network, assuming the alias
`preferences = signed_proposer_preferences.message`: [-> @P2P-SignedProposerPreferences (depends_on)]

- **Rule (Preference lookahead range):** _[IGNORE]_ `preferences.proposal_slot` is within the proposer lookahead --
  i.e. `compute_epoch_at_slot(preferences.proposal_slot)` is in the range
  `[compute_epoch_at_slot(current_slot), compute_epoch_at_slot(current_slot) + MIN_SEED_LOOKAHEAD]`.
- **Rule (Proposal slot not passed):** _[IGNORE]_ `preferences.proposal_slot` has not already passed -- i.e.
  `preferences.proposal_slot > current_slot`.
- **Rule (Dependent root block seen):** _[IGNORE]_ The block with root `preferences.dependent_root` has been seen (via
  gossip or non-gossip sources) (a client MAY queue the message for
  re-processing once the block is retrieved).
- **Rule (Valid proposal slot):** _[REJECT]_ `is_valid_proposal_slot(state, preferences)` returns `True`, where
  `state` is the checkpoint state at the epoch
  `compute_epoch_at_slot(preferences.proposal_slot) - MIN_SEED_LOOKAHEAD` and
  the root `preferences.dependent_root`.
- **Rule (First preference message):** _[IGNORE]_ The `signed_proposer_preferences` is the first valid message seen
  for the tuple
  `(preferences.dependent_root, preferences.proposal_slot, preferences.validator_index)`.
- **Rule (Preference signature check):** _[REJECT]_ `signed_proposer_preferences.signature` is valid with respect to
  the validator's public key.

```python
def is_valid_proposal_slot(state: BeaconState, preferences: ProposerPreferences) -> bool:
    """
    Check if the validator is the proposer for the given slot within the
    proposer lookahead.
    """
    current_epoch = get_current_epoch(state)
    proposal_epoch = compute_epoch_at_slot(preferences.proposal_slot)
    if proposal_epoch < current_epoch:
        return False
    if proposal_epoch > current_epoch + Epoch(MIN_SEED_LOOKAHEAD):
        return False

    index = (proposal_epoch - current_epoch) * SLOTS_PER_EPOCH
    index += preferences.proposal_slot % SLOTS_PER_EPOCH
    return state.proposer_lookahead[index] == preferences.validator_index
```

```python
def get_proposer_dependent_root(state: BeaconState, epoch: Epoch) -> Root:
    """
    Return the dependent root for the proposer lookahead at ``epoch``.
    """
    return get_block_root_at_slot(
        state, Slot(compute_start_slot_at_epoch(Epoch(epoch - MIN_SEED_LOOKAHEAD)) - 1)
    )
```

**Rule (Early preference broadcast):** *Note*: Nodes SHOULD subscribe to this topic at least one epoch before the fork
activation. Proposers SHOULD broadcast their preferences in the epoch before the
fork. [-> @P2P-g-prefs, @FORK-fork-config (depends_on)]

##### Attestation subnets

###### **Rule (Attestation subnet validation):** Modified `beacon_attestation_{subnet_id}`

Let `block` be the beacon block corresponding to
`attestation.data.beacon_block_root`.

The following validations are added:

- **Rule (Attestation index range):** _[REJECT]_ `attestation.data.index < 2`.
- **Rule (Attestation same-slot index):** _[REJECT]_ `attestation.data.index == 0` if
  `block.slot == attestation.data.slot`.
- **Rule (Attested payload validity):** _[REJECT]_ If `attestation.data.index == 1` (payload present for a past
  block), the execution payload for `block` passes validation.
- **Rule (Attested payload seen):** _[IGNORE]_ When `attestation.data.index == 1` (payload present for a past
  block), the execution payload for `block` has been seen (a client MAY queue
  attestations for processing once the payload is retrieved and SHOULD request
  the payload envelope via `ExecutionPayloadEnvelopesByRoot` using
  `attestation.data.beacon_block_root`). [-> @BC-SignedExecutionPayloadEnvelope, @P2P-req-env-root (depends_on)]

**Exception (Subnet zero-index removed):** The following validations are removed: [-> @rule:attestation-subnet-validation (qualifies)]

- _[REJECT]_ `attestation.data.index == 0`.

##### Blob subnets

###### **Rule (Data column subnet validation) [@P2P-g-sidecar]:** Modified `data_column_sidecar_{subnet_id}`

> [edge: depends_on] -> @P2P-DataColumnSidecar

*[Modified in Gloas:EIP7732]*

**Rule (Sidecar forwarding checks):** The following validations MUST pass before forwarding the
`sidecar: DataColumnSidecar` on the network, assuming the alias
`bid = block.body.signed_execution_payload_bid.message` where `block` is the
`BeaconBlock` associated with `sidecar.beacon_block_root`: [-> @P2P-DataColumnSidecar, @P2P-kzg-location (depends_on)]

- **Rule (Sidecar block seen):** _[IGNORE]_ A valid block for the sidecar's `slot` has been seen (via gossip or
  non-gossip sources). If not yet seen, a client SHOULD queue the sidecar for
  deferred validation and possible processing once the block is received or
  retrieved. A client SHOULD queue at least one sidecar per peer per subnet.
- **Rule (Sidecar slot match):** _[REJECT]_ The sidecar's `slot` matches the slot of the block with root
  `beacon_block_root`.
- **Rule (Sidecar structure validity):** _[REJECT]_ The sidecar is valid as verified by
  `verify_data_column_sidecar(sidecar, bid.blob_kzg_commitments)`. [-> @P2P-verify-data-column-sidecar (depends_on)]
- **Rule (Sidecar correct subnet):** _[REJECT]_ The sidecar is for the correct subnet -- i.e.
  `compute_subnet_for_data_column_sidecar(sidecar.index) == subnet_id`.
- **Rule (Sidecar proof validity):** _[REJECT]_ The sidecar's column data is valid as verified by
  `verify_data_column_sidecar_kzg_proofs(sidecar, bid.blob_kzg_commitments)`. [-> @P2P-verify-data-column-sidecar-kzg-proofs (depends_on)]
- **Rule (First sidecar tuple):** _[IGNORE]_ The sidecar is the first sidecar for the tuple
  `(sidecar.beacon_block_root, sidecar.index)` with valid kzg proof.

**Rule (Deferred sidecar penalties):** *Note*: If the sidecar fails deferred validation, its forwarding peers MUST be
downscored retroactively. If validation succeeds, the client MUST re-broadcast
the sidecar. [-> @rule:sidecar-block-seen (depends_on)]

### The Req/Resp domain

#### Messages

##### **Rule (Blocks by range types):** BeaconBlocksByRange v2

> [edge: depends_on] -> @BC-BeaconBlockBody
> [edge: depends_on] -> @FORK-fork-config

**Protocol ID:** `/eth2/beacon_chain/req/beacon_blocks_by_range/2/`

<!-- eth_consensus_specs: skip -->

| `fork_version`           | Chunk SSZ type                |
| ------------------------ | ----------------------------- |
| `GENESIS_FORK_VERSION`   | `phase0.SignedBeaconBlock`    |
| `ALTAIR_FORK_VERSION`    | `altair.SignedBeaconBlock`    |
| `BELLATRIX_FORK_VERSION` | `bellatrix.SignedBeaconBlock` |
| `CAPELLA_FORK_VERSION`   | `capella.SignedBeaconBlock`   |
| `DENEB_FORK_VERSION`     | `deneb.SignedBeaconBlock`     |
| `ELECTRA_FORK_VERSION`   | `electra.SignedBeaconBlock`   |
| `FULU_FORK_VERSION`      | `fulu.SignedBeaconBlock`      |
| `GLOAS_FORK_VERSION`     | `gloas.SignedBeaconBlock`     |

##### **Rule (Blocks by root types):** BeaconBlocksByRoot v2

> [edge: depends_on] -> @BC-BeaconBlockBody
> [edge: depends_on] -> @FORK-fork-config

**Protocol ID:** `/eth2/beacon_chain/req/beacon_blocks_by_root/2/`

<!-- eth_consensus_specs: skip -->

| `fork_version`           | Chunk SSZ type                |
| ------------------------ | ----------------------------- |
| `GENESIS_FORK_VERSION`   | `phase0.SignedBeaconBlock`    |
| `ALTAIR_FORK_VERSION`    | `altair.SignedBeaconBlock`    |
| `BELLATRIX_FORK_VERSION` | `bellatrix.SignedBeaconBlock` |
| `CAPELLA_FORK_VERSION`   | `capella.SignedBeaconBlock`   |
| `DENEB_FORK_VERSION`     | `deneb.SignedBeaconBlock`     |
| `ELECTRA_FORK_VERSION`   | `electra.SignedBeaconBlock`   |
| `FULU_FORK_VERSION`      | `fulu.SignedBeaconBlock`      |
| `GLOAS_FORK_VERSION`     | `gloas.SignedBeaconBlock`     |

##### **Rule (Envelopes by range):** ExecutionPayloadEnvelopesByRange v1

> [edge: depends_on] -> @BC-SignedExecutionPayloadEnvelope

**Protocol ID:**
`/eth2/beacon_chain/req/execution_payload_envelopes_by_range/1/`

Request Content:

```
(
  start_slot: Slot
  count: uint64
)
```

Response Content:

```
(
  List[SignedExecutionPayloadEnvelope, MAX_REQUEST_BLOCKS_DENEB]
)
```

**Rule (Range method equivalence):** Specifications of req\\response methods are equivalent to
[BeaconBlocksByRange v2](#beaconblocksbyrange-v2), with the only difference
being the response content type. [-> @rule:blocks-by-range-types (depends_on)]

**Rule (Range context epoch):** For each successful `response_chunk`, the `ForkDigest` context epoch is
determined by `compute_epoch_at_slot(beacon_block.slot)` based on the
`beacon_block` referred to by
`signed_execution_payload_envelope.message.beacon_block_root`. [-> @P2P-compute-fork-version (depends_on)]

**Definition (Range chunk type):** Per `fork_version = compute_fork_version(epoch)`: [-> @P2P-compute-fork-version, @BC-SignedExecutionPayloadEnvelope, @FORK-fork-config (depends_on)]

<!-- eth_consensus_specs: skip -->

| `fork_version`       | Chunk SSZ type                         |
| -------------------- | -------------------------------------- |
| `GLOAS_FORK_VERSION` | `gloas.SignedExecutionPayloadEnvelope` |

##### **Rule (Envelopes by root) [@P2P-req-env-root]:** ExecutionPayloadEnvelopesByRoot v1

> [edge: depends_on] -> @BC-SignedExecutionPayloadEnvelope

**Protocol ID:** `/eth2/beacon_chain/req/execution_payload_envelopes_by_root/1/`

**Rule (Root context epoch):** For each successful `response_chunk`, the `ForkDigest` context epoch is
determined by `compute_epoch_at_slot(beacon_block.slot)` based on the
`beacon_block` referred to by
`signed_execution_payload_envelope.message.beacon_block_root`. [-> @P2P-compute-fork-version (depends_on)]

**Definition (Root chunk type):** Per `fork_version = compute_fork_version(epoch)`: [-> @P2P-compute-fork-version, @BC-SignedExecutionPayloadEnvelope, @FORK-fork-config (depends_on)]

<!-- eth_consensus_specs: skip -->

| `fork_version`       | Chunk SSZ type                         |
| -------------------- | -------------------------------------- |
| `GLOAS_FORK_VERSION` | `gloas.SignedExecutionPayloadEnvelope` |

Request Content:

```
(
  List[Root, MAX_REQUEST_PAYLOADS]
)
```

Response Content:

```
(
  List[SignedExecutionPayloadEnvelope, MAX_REQUEST_PAYLOADS]
)
```

**Rule (Envelope response length):** Requests execution payload envelopes by
`signed_execution_payload_envelope.message.beacon_block_root`. The response is a
list of `SignedExecutionPayloadEnvelope` whose length is less than or equal to
the number of requested execution payload envelopes. It may be less in the case
that the responding peer is missing payload envelopes. [-> @BC-SignedExecutionPayloadEnvelope (depends_on)]

**Rule (Envelope request cap):** No more than `MAX_REQUEST_PAYLOADS` may be requested at a time. [-> @definition:envelope-request-limit (depends_on)]

ExecutionPayloadEnvelopesByRoot is primarily used to recover recent execution
payload envelopes and attestations (e.g. when receiving a payload attestation or
attestation with revealed status as true but never received a payload).

**Rule (Envelope request encoding):** The request MUST be encoded as an SSZ-field.

**Rule (Envelope response chunks):** The response MUST consist of zero or more `response_chunk`. Each successful
`response_chunk` MUST contain a single `SignedExecutionPayloadEnvelope` payload. [-> @BC-SignedExecutionPayloadEnvelope (depends_on)]

**Rule (Envelope serving range):** Clients MUST support requesting payload envelopes on the epoch range
`[max(GLOAS_FORK_EPOCH, current_epoch - compute_min_epochs_for_block_requests()), current_epoch]`. [-> @FORK-fork-config (depends_on)]

**Exception (Out-of-range envelope roots):** If any root in the request content references a block earlier than this range,
peers MAY respond with error code `3: ResourceUnavailable` or not include the
payload envelope in the response. [-> @rule:envelope-serving-range (qualifies)]

**Rule (Minimum envelope response):** Clients MUST respond with at least one payload envelope, if they have it.
Clients MAY limit the number of payload envelopes in the response. [-> @rule:envelope-request-cap (depends_on)]
