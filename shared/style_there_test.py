"""Is a missing style said in plain words? Works on a copy in memory, changes nothing."""
import io, os, sys, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import any_style as A
import style_there as T


def say(f):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(); c = 0
        except SystemExit as e: c = str(e)
    return o.getvalue() + str(c)


S, ok = A.styles(), True


def t(name, good):
    global ok; ok &= bool(good); print("PASS" if good else "FAIL", name)


t("every style of the kit has all its parts", not [n for n, s in S.items() if any(b.startswith("parts") for b in T.gone(n, s))])
x = say(lambda: T.there(77, S)); t("an unknown style: said, with a way on", "no style" in x and "pick" in x and "learned" in x)
x = say(lambda: T.there(20, {**S, "20": {**S["20"], "folder": "20_gone"}})); t("a missing folder: said, nothing is started", "missing in this copy" in x and "another style" in x)
old = T.shutil.which; T.shutil.which = lambda n: None; x = say(lambda: T.there(36, S)); T.shutil.which = old; t("36 without Node.js: said", "Node.js" in x)
keep = T.os.path.exists; T.os.path.exists = lambda p: False if str(p).endswith("three.module.js") else keep(p); x = T.gone("20", S["20"]); T.os.path.exists = keep; t("a missing common part is found", x and "three" in x[0])
t("a style for short shots says so", "short shots" in say(lambda: T.there(20, S)))
print("style_there_test: " + ("all good" if ok else "NOT GOOD")); sys.exit(0 if ok else 1)
