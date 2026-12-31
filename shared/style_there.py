"""Is this style really here, with everything it needs? Said in plain words BEFORE any work, never as a programmer's error. (31 December 2026)

    python shared/style_there.py            all styles: ready, only for short shots, or what is missing
    python shared/style_there.py 20         one style. Exit 0 = everything is there
`any_style.py new` and `sculpted/make.py new` ask this first.
"""
import glob
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); STYLES = os.path.join(HERE, "styles")
TELL = "TELL THE PERSON, in their language, before you do anything else:"
CAN = {"film": "whole stories, people speak", "narrator": "a whole film with a narrator; its people do not talk to each other", "shot": "only short shots and titles inside another film, not a whole story", "look": "only a look test, not built yet"}
BRING = "a fresh download of the kit from where the person got it brings it back (their films lie in my_videos: keep that folder)"


def gone(number, s):
    """What is not there -> plain sentences."""
    need, bad = [], []
    if s.get("own"):
        need += [os.path.join(ROOT, *x.split("/")) for x in ((s.get("with") or "").split(" part ")[0], s.get("start_from") or "") if x]
    else:
        d = os.path.join(STYLES, s["folder"]); need += [d, os.path.join(d, "index.html")]
        for f in glob.glob(os.path.join(d, "*.html")):                                    # what the page loads: beside it or among the common parts
            for x in re.findall(r"""["']([^"'\s$<>()]+\.m?js)["']""", open(f, encoding="utf-8", errors="replace").read()):
                if "://" in x or x.startswith("data:"):
                    continue
                x = re.sub(r"^three/", "vendor/three/", re.sub(r"^[./]+", "", x.split("?")[0])).replace("node_modules/three/build/", "vendor/three/").replace("node_modules/three/examples/jsm/", "vendor/three/addons/")
                if not any(os.path.exists(os.path.join(b, x)) for b in (d, os.path.join(STYLES, "common"))):
                    need.append(os.path.join(STYLES, "common", x))
    lost = sorted({os.path.relpath(x, ROOT).replace(os.sep, "/") for x in need if not os.path.exists(x)})
    if lost:
        bad.append(f"parts of this style are missing in this copy: {', '.join(lost[:4])}{' and more' if len(lost) > 4 else ''}. Without them it cannot be drawn. {BRING}")
    if str(number) == "36" and not shutil.which("node"):
        bad.append("Node.js is not on this computer (free, nodejs.org). The example painting works, but no NEW picture can be painted. I can install it: python setup.py yes")
    return bad


def there(number, styles):
    """The style, or a clear answer why not."""
    n = str(number).strip().lstrip("0") or "0"
    if n not in styles:
        sys.exit(f"{TELL}\n  - There is no style \"{number}\" here. There are {len(styles)}: {', '.join(styles)}, and the sculpted ones (python shared/sculpted/make.py styles).\n"
                 "  - Offer the two that come nearest to what they want: python shared/any_style.py pick WORD WORD (all as pictures: shared/styles/MENU.jpg)\n"
                 "  - Or it can be learned from their own pictures or a clip: shared/sculpted/NEW_STYLE.md. Say honestly that this takes about a day and does not always succeed.")
    s, bad = styles[n], gone(n, styles[n])
    if bad:
        print(f"{TELL}\n  Style {n}, {s['name']}: " + "\n  - ".join(["", *bad]).strip())
        if any(b.startswith("parts") for b in bad):
            sys.exit("  Until then offer another style: python shared/any_style.py pick WORD WORD")
    if s.get("ready") in ("shot", "look", "narrator"):
        print(f"{TELL} style {n} can do {CAN[s['ready']]}.")
    return s


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); sys.path.insert(0, HERE); import any_style as A
    S = A.styles()
    if sys.argv[1:]:
        s = there(sys.argv[1], S); sys.exit(1 if gone(sys.argv[1], s) else print(f"Style {sys.argv[1]}, {s['name']}: everything is there.") or 0)
    out = {n: gone(n, s) for n, s in S.items()}
    print("\n".join(f"{n:>3} {s['name']:<24} " + ("NOT COMPLETE: " + " ".join(out[n]) if out[n] else "ready: " + CAN.get(s.get("ready"), "")) for n, s in S.items())); sys.exit(1 if any(out.values()) else 0)
