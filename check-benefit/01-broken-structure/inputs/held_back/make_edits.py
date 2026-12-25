#!/usr/bin/env python3
"""Writes edits.json next to it. One edit has several replacements in one file; each old text stands there exactly once."""
import json
from pathlib import Path
P = "title-45-part-"
A = lambda *r: [list(x) for x in r]
notify = "**Definition (Discovery by covered entity) [@164D-discovery-individual]:**"
edits = [
 # circles through nesting
 {"id": "e01", "kind": "circle", "how": "nesting", "file": P + "164-subpart-D.md", "node": "@rule:notice-log", "replace": A(
   (notify, "- **Rule (Notice log):** The covered entity shall keep a log of the notices that it sends within the time limit of paragraph (b) of this section. [-> @rule:individual-notice-deadline (depends_on)]\n\n" + notify))},
 {"id": "e02", "kind": "circle", "how": "nesting", "file": P + "160-subpart-E.md", "node": "@rule:evidence-period-start", "replace": A(
   ("**Exception (Short periods):**", "- **Rule (Evidence period start):** For evidence that is submitted under § 160.312(a)(3)(i), the period begins with the day after the notification is received. [-> @rule:30-day-evidence-deadline (depends_on)]\n\n**Exception (Short periods):**"))},
 # circles through written links
 {"id": "e03", "kind": "circle", "how": "written", "file": P + "160-subpart-D.md", "node": "@rule:penalty-factors", "replace": A(
   ("which may be mitigating or aggravating as appropriate: [-> @160A-violation, @160A-asp, @160A-ce, @160A-ba (depends_on)]",
    "which may be mitigating or aggravating as appropriate. If the respondent has requested a hearing, the findings of the ALJ on these factors apply: [-> @160A-violation, @160A-asp, @160A-ce, @160A-ba, @160E-hearing (depends_on)]"))},
 {"id": "e04", "kind": "circle", "how": "written", "file": P + "164-subpart-E.md", "node": "@rule:general-disclosure-rule", "replace": A(
   ("except as permitted or required by this subpart or by subpart C of part 160 of this subchapter. [-> @160A-phi, @160A-use, @160A-disclosure, @160C-app, @160A-ce, @160A-ba (depends_on);",
    "except as permitted or required by this subpart or by subpart C of part 160 of this subchapter. For any other use or disclosure, the time limit of § 164.404(b) applies. [-> @160A-phi, @160A-use, @160A-disclosure, @160C-app, @160A-ce, @160A-ba, @rule:individual-notice-deadline (depends_on);"))},
 # missing targets
 {"id": "e05", "kind": "missing", "how": "alias renamed, other files keep the old one", "file": P + "160-subpart-E.md", "node": "@160E-time", "replace": A(
   ("**Rule (Computing time periods) [@160E-time]:**", "**Rule (Computing time periods) [@160E-computation]:**"),
   ("must be excluded from the computation. [-> @160E-time (qualifies)]", "must be excluded from the computation. [-> @160E-computation (qualifies)]"),
   ("must be added to the time permitted for any response. [-> @160E-time (qualifies)]", "must be added to the time permitted for any response. [-> @160E-computation (qualifies)]"))},
 {"id": "e06", "kind": "missing", "how": "topic changed, so the ID made from it changes", "file": P + "164-subpart-E.md", "node": "@rule:electronic-copy", "replace": A(
   ("**Rule (Electronic copy):**", "**Rule (Copy in electronic form):**"))},
 # nodes without a link
 {"id": "e07", "kind": "unlinked", "how": "new node, its reference is only in the prose", "file": P + "160-subpart-E.md", "node": "@rule:remote-attendance", "replace": A(
   ("**Rule (Open hearing):**", "**Rule (Remote attendance):** The ALJ may allow a party to attend the hearing under § 160.504 by video.\n\n**Rule (Open hearing):**"))},
 {"id": "e08", "kind": "unlinked", "how": "the only link of a node in another file is removed", "file": P + "164-subpart-E.md", "node": "@definition:disclosure-defined", "replace": A(
   ("may not use or disclose protected health information, except as permitted or required by this subpart or by subpart C of part 160 of this subchapter. [-> @160A-phi, @160A-use, @160A-disclosure, @160C-app,",
    "may not use or share protected health information, except as permitted or required by this subpart or by subpart C of part 160 of this subchapter. [-> @160A-phi, @160A-use, @160C-app,"))},
 # harmless
 {"id": "e09", "kind": None, "how": "a new link that closes no circle", "file": P + "164-subpart-D.md", "node": "@rule:individual-notice-deadline", "replace": A(
   ("in no case later than 60 calendar days after discovery of a breach. [-> @164D-notify-individual (depends_on)]\n\n**Rule (Individual notice content)",
    "in no case later than 60 calendar days after discovery of a breach. [-> @164D-notify-individual, @164D-discovery-individual (depends_on)]\n\n**Rule (Individual notice content)"))},
 {"id": "e10", "kind": None, "how": "a nested item cites its own parent, which replaces the link from nesting", "file": P + "160-subpart-C.md", "node": "@rule:parking-costs", "replace": A(
   ("**Exception (Fees not due at service):**", "- **Rule (Parking costs):** Parking costs are paid together with the mileage under paragraph (a)(4) of this section. [-> @rule:witness-fees-and-mileage (depends_on)]\n\n**Exception (Fees not due at service):**"))},
]
Path(__file__).with_name("edits.json").write_text(json.dumps(edits, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
