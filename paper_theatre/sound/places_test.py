"""Do all places and sounds work, and is a bare film found out? About 20 seconds, no voices needed."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import places as P

ok = True


def t(name, good, more=""):
    global ok; ok &= bool(good); print("PASS" if good else "FAIL", name, "" if good else more)


lost = [n for n in P.LAYERS if not P.takes(n)]; t("every layer has its recording", not lost, lost)
bad = []
for n, (_, L) in P.PLACES.items():
    x = P.bed(n, 3); bad += [n] if x.shape != (3 * P.SR, 2) or not np.isfinite(x).all() or abs(np.sqrt((x ** 2).mean()) - 1) > .01 else []
t("every place sounds, in stereo, equally loud", not bad, bad)
x = P.bed("market", 60); t("a long scene is filled to its end", np.abs(x[-P.SR:]).mean() > .1)
bad = [n for n in P.names() for x in [P.one(n)] if len(x) < 2000 or not .15 < np.abs(x).max() <= 1]; t("every sound can be heard", not bad, bad)
a, b = P.one("cloth"), P.one("cloth"); t("the same sound twice is another take", len(a) != len(b) or not np.allclose(a, b)); t("a sound is cut to length", len(P.one("pour", 1.0)) == P.SR)
q = lambda f, n: {"t": n, "sfx": f}
t("bare voices are found out", len(P.thin({}, [], [], 12)) == 2); t("a place and things that happen: nothing to say", not P.thin({"place": "market"}, [q("tap", 3), q("cloth", 7)], [], 11))
t("a long nothing is found out", "6.0 s" in " ".join(P.thin({"place": "market"}, [q("tap", 1), q("cloth", 7)], [], 9))); t("silence on purpose is allowed", not P.thin({"quiet_on_purpose": "space"}, [], [], 30))
lost = [n for n in P.MUSIC if not os.path.exists(os.path.join(P.TUNES, n + ".ogg"))]; more = [f for f in os.listdir(P.TUNES) if f.endswith(".ogg") and f[:-4] not in P.MUSIC]; t("every piece of music is there and listed", not lost and not more, (lost, more))
x = P.tune({"track": "calm_loop"}, 45, None); t("music fills a long film and ends softly", len(x) == 45 * P.SR and np.abs(x[30 * P.SR:31 * P.SR]).mean() > .1 and np.abs(x[-200:]).max() < .1)
x = P.tune({"track": {"is": "lofi_tea", "from": "1.start", "to": "2.end", "gain": .5}}, 20, lambda c: {"1.start": 5, "2.end": 12}[c["on"]]); t("music only where it is wanted", not x[:5 * P.SR].any() and not x[12 * P.SR:].any() and .3 < np.sqrt((x[6 * P.SR:10 * P.SR] ** 2).mean()) < .7)
t("music alone is enough for a film that explains", not P.thin({"track": "lofi_tea"}, [q("pop", 3), q("click", 7)], [], 11))
try: P.one("no_such_sound"); c = ""
except SystemExit as e: c = str(e)
t("an unknown sound: the names are given", "There are:" in c and "CC0" in c)
E2 = os.path.join(P.ROOT, "shared", "sculpted", "examples"); bad = []
for f in sorted(os.listdir(E2)) if os.path.isdir(E2) else []:
    d = json.load(open(os.path.join(E2, f), encoding="utf-8")) if f.endswith(".json") else {}
    if isinstance(d, dict) and "phrases" in d: bad += [f"{f}: {c['sfx']}" for c in d["cues"] if not P.takes(c["sfx"]) and not hasattr(P.F, c["sfx"])] + ([] if d.get("place") else [f + ": no place"])
t("every example has a place and only sounds that exist", not bad, bad)
print("places_test: " + ("all good" if ok else "NOT GOOD")); sys.exit(0 if ok else 1)
