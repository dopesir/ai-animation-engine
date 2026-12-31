"""Does the look at whole films still find what it was built for? python shared/sculpted/worlds_test.py (seconds, no Blender)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worlds as W


def main():
    r = np.random.default_rng(1); base = [np.kron(r.integers(0, 255, (6, 3, 3)), np.ones((8, 9, 1))).astype(np.float32) for _ in range(4)]
    still = np.concatenate([np.repeat(b[None], 25, 0) for b in base]); fly = np.concatenate([np.stack([np.roll(b, i * 3, 1) for i in range(25)]) for b in base])
    t = [i // 25 for i in W.worlds(still)]; assert set(t) == {0, 1, 2, 3}, f"every world has to be found, also the last one: {t}"
    s, f = W.movement(still)[0], W.movement(fly)[0]; assert s < 2.1 < f and W.slow(s, f) and not W.slow(f, f) and not W.slow(s, None), f"still cuts must be found, however many cuts: {s} {f}"
    ok = {str(i): {"points": 8} for i in (1, 2)} | {"film": {"points": 7}}; assert not W.judge(ok, 2) and W.judge(ok | {"2": {"points": 4, "missing": "x"}}, 2) and W.judge(ok, 3) and W.judge(ok | {"film": {"points": 3}}, 2), "one sentence that does not happen stops the film; a missing answer is never a yes"
    print("worlds_test: all good")


if __name__ == "__main__":
    main()
