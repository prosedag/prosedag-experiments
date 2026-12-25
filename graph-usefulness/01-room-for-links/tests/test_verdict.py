"""The interval, the state of a set, the verdict, and the gates on invented lists for the real documents."""
import copy
import json
import sys
from fractions import Fraction as F

from invented import STUDY
import run_study as R
from score_study import interval, score, state, verdict

plan = {"draws": 2000, "seed": 1, "level": 0.95}
low, high = interval([(1, 5)] * 60, plan, "x")
assert low == high == F(1, 5)                                                            # all paragraphs alike: no spread
low, high = interval([(5, 5)] * 6 + [(0, 5)] * 54, plan, "x")
one = interval([(1, 1)] * 30 + [(0, 1)] * 270, plan, "x")
assert low < F(1, 10) < high and high - low > 1.5 * (one[1] - one[0])                    # places come in bunches: wider than for single places
assert interval([], plan, "x") is None and interval([(0, 0)] * 3, plan, "x") is None
limit = F(1, 10)
for ends, want in (((F(0), F(9, 100)), "under"), ((F(0), limit), "close"), ((limit, F(1, 2)), "over"), ((F(9, 100), F(1, 2)), "close")):
    assert state(True, ends, limit) == want
assert state(False, (F(0), F(0)), limit) == state(True, None, limit) == "invalid"
for states, want in ((["under", "under"], "FALSIFIED"), (["over", "under"], "PASS"), (["over", "invalid"], "PASS"), (["close", "over"], "PASS"),
                     (["close", "under"], "INCONCLUSIVE"), (["invalid", "under"], "INCONCLUSIVE"), (["close", "close"], "INCONCLUSIVE"), ([], "INCONCLUSIVE")):
    assert verdict(states) == want, states

if not R.SOURCE.is_file():
    sys.exit("inputs/source.json is missing: run `run_study.py source` first")
study = copy.deepcopy(R.STUDY)
study["interval"]["draws"] = 300
data = R.read_json(R.SOURCE)
good = R.pretended(data)
base, rows = score(study, data, good)
failed = lambda s: {g for g, ok in s["gates"].items() if not ok and "limit" not in g}
assert not failed(base) and base["verdict"] == "PASS"                                    # random places are often hidden
assert all(sum(a["kinds"].values()) == a["n_items"] == len(rows[n]) for n, a in base["arms"].items())
assert "place" not in json.dumps(base["arms"]).replace("places", "").replace("with_a_place", "").replace("with_a_hidden_place", "")
A, B = study["arms"]


def changed(edit) -> dict:
    """The score after a change of the good lists."""
    x = copy.deepcopy(good)
    edit(x)
    return score(study, data, x)[0]


one_reader = changed(lambda x: x[A]["readers"].pop())
assert failed(one_reader) >= {f"{A}_readers_valid_pass"} and one_reader["arms"][A]["state"] == "invalid"
other_model = changed(lambda x: x[A]["readers"][0].update(log=x[A]["readers"][0]["log"] | {"answers_by_model": {"other": 1}}))
assert f"{A}_readers_valid_pass" in failed(other_model)
other_draw = changed(lambda x: x[B]["paragraphs"].update(R01="KEP-127#summary:1"))
assert f"{B}_readers_valid_pass" in failed(other_draw)
few = changed(lambda x: [r["answers"].update({i: [] for i in r["answers"] if i > "R20"}) for r in x[A]["readers"]])
assert failed(few) == {f"{A}_min_places_pass"}
apart = changed(lambda x: x[A]["readers"][1]["answers"].update({i: [] for i in x[A]["paragraphs"] if i > "R25"}))
assert f"{A}_min_readers_overlap_pass" in failed(apart)
print("ok verdict")
