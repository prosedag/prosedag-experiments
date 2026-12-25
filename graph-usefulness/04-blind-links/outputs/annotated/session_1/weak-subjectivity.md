# Gloas -- Weak Subjectivity Guide

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Weak Subjectivity Period](#weak-subjectivity-period)
  - [Calculating the Weak Subjectivity Period](#calculating-the-weak-subjectivity-period)
    - [Modified `compute_weak_subjectivity_period`](#modified-compute_weak_subjectivity_period)

<!-- mdformat-toc end -->

## Introduction

**Rule (inherited Electra behavior):** This document is an extension of the
[Electra -- Weak Subjectivity Guide](../electra/weak-subjectivity.md). All
behaviors and definitions defined in this document, and documents it extends,
carry over unless explicitly noted or overridden.

**Exception (changed WSP calculation):** This document is a guide for implementing Weak Subjectivity protections in
Gloas. The Weak Subjectivity Period (WSP) calculations have changed in Gloas due
to EIP-8061, which separates activation, exit, and consolidation churn into
independently tunable parameters.
[-> @rule:inherited-electra-behavior (qualifies); @definition:compute-weak-subjectivity-period (depends_on)]

## Weak Subjectivity Period

### Calculating the Weak Subjectivity Period

#### **Definition (compute_weak_subjectivity_period):** Modified `compute_weak_subjectivity_period`

> [edge: depends_on] -> @BC-BeaconState
> [edge: depends_on] -> @definition:get-consolidation-churn-limit
> [edge: depends_on] -> @BC-get_activation_churn_limit
> [edge: depends_on] -> @BC-get_exit_churn_limit

```python
def compute_weak_subjectivity_period(state: BeaconState) -> uint64:
    """
    Returns the weak subjectivity period for the current ``state``.
    This computation takes into account the effect of:
        - exit churn (weighted 2/3)
        - activation churn (weighted 1/3)
        - consolidation churn (weighted 1)
    """
    t = get_total_active_balance(state)
    # [Modified in Gloas:EIP8061]
    delta = (
        2 * get_exit_churn_limit(state) // 3
        + get_activation_churn_limit(state) // 3
        + get_consolidation_churn_limit(state)
    )
    epochs_for_validator_set_churn = SAFETY_DECAY * t // (2 * delta * 100)
    return MIN_VALIDATOR_WITHDRAWABILITY_DELAY + epochs_for_validator_set_churn
```
