"""python shared/still_check_test.py: a full picture passes, a bare table is found; a speaker at the edge is found, a speaker outside on purpose is not."""
import numpy as np
import still_check as S

r = np.random.default_rng(1)
full = np.kron(r.integers(0, 255, (32, 18, 3), np.uint8), np.ones((40, 40, 1), np.uint8)); bare = full.copy(); bare[760:] = (60, 90, 140)
assert not S.still(full) and any("EMPTY" in x for x in S.still(bare)) and not S.still(bare, sparse=True)
act = lambda x: {"fps": 10, "lines": [{"who": "a", "start": 0, "end": 2}], "people": {"a": {"points": {"head": [[x * 720, 300]] * 20}}}}
assert S.cut_off(act(.04), 720) and not S.cut_off(act(.5), 720) and not S.cut_off(act(-.4), 720)
print("still_check: ALL GOOD")
