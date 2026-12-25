"""Two small invented document sets for the tests."""
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY), str(STUDY / "scripts")]
from rules.addresses import Source, read_set  # noqa: E402

LEASE = """# Garden Lease

1. <span class="header_2" id="1">Use</span>
    1. <span class="header_3" id="1.1">Planting.</span>  The Tenant may plant any Crop on the <span class="keyterms_link">Plot</span>.
    2. <span class="header_3" id="1.2">Water.</span>  The Tenant may draw water from the well, except as Section 2.1(b) says.
        a. The pump runs from May to September.
        b. The hose stays on its reel.
            i. A broken reel is replaced by the owner.
2. <span class="header_2" id="2">Limits</span>
    1. <span class="header_3" id="2.1">Drought.</span>  In a drought:
        a. the owner puts up a sign; and
        b. the well is closed.
    2. <span class="header_3" id="2.2">Noise.</span>  Quiet hours start at eight. Section 4 of the UK Addendum does not apply.
    3. <span class="header_3" id="2.3">Bonfires.</span>  No open flames after dusk.
3. <span class="header_2" id="3">Definitions</span>
    1. **"Crop"** means a plant that is eaten.
    2. **"Tenant"** or **"Renter"** means the person who signs.
"""
NOTE = """# Note

1. **Words**. The keeper of the keys (“**Keeper**”) opens the gate.

2. **Gate**. Ask the Keeper.
"""
PROPOSAL = """# KEP-7: Paint the gate

<!-- toc -->
- [Summary](#summary)
<!-- /toc -->

## Summary

<!--
Say what this is about.
-->

The gate gets a new coat of paint, as the [colour section](#colour-choice) says.
It dries for a day.

- first item
  goes on here

  and here
- second item

## Colour choice

The field `gateColour` is new:

```go
type GateSpec struct {
	// GateColour is the colour.
	GateColour string `json:"gateColour"`
}

# not a heading
```

See the previous section for the drying time.

### Test Plan

1. Look at it.
1. Touch it.

## Test Plan

Nobody touches a wet gate. The colour choice is final.

[1]: https://example.com
"""


def lease() -> Source:
    """The set of contracts."""
    return Source(read_set("contract", {"Lease": LEASE, "Note": NOTE}))


def gate() -> Source:
    """The set of proposals."""
    return Source(read_set("proposal", {"KEP-7": PROPOSAL}))
