"""python shared/research_test.py     without internet: every limit of the researcher has to hold"""
import io, os, tempfile, zipfile
import research as R
T = tempfile.TemporaryDirectory(); R.BOX = T.name


def no(f, *a, **k):
    try:
        f(*a, **k)
    except R.No:
        return True
    return False


for u in ("http://zenodo.org/x", "https://evil.com/a.png", "https://zenodo.org.evil.com/a", "https://me:pw@zenodo.org/a", "https://zenodo.org:8443/a", "file:///C:/x", "https://127.0.0.1/a", "https://www.instagram.com/reel/x"):
    assert no(R.allowed, u), u
assert no(R.Stay().redirect_request, None, None, 302, "", {}, "https://evil.com/a"), "a library may not send us somewhere else"
for w in ("a@b.com cell", r"C:\Users\x", "call 98765432101", "ghp_abcdefgh1234", "x" * 40, "word " * 40):
    assert no(R.private, w), w
os.environ["USERNAME"] = "Somebody"; assert no(R.private, "somebody blood cell") and R.private("  red  blood cell 7.8 micrometre ") == "red blood cell 7.8 micrometre"
for l, w in {"CC0": "yes", "cc-zero": "yes", "Public domain": "yes", "CC BY 4.0": "yes", "cc-by-4.0": "yes", "CC-BY-4.0": "yes", "MIT": "yes", "mit-license": "yes", "Apache-2.0": "yes", "BSD-3-Clause": "yes", "CC BY-SA 4.0": "no", "CC BY-NC 4.0": "no", "cc-by-nc-nd-4.0": "no",
             "CC-BY-ND-4.0": "no", "GPL-3.0": "no", "AGPL-3.0": "no", "LGPL-2.1": "no", "NOASSERTION": "unknown", "": "unknown", "Fair use": "no"}.items():
    assert R.may(l) == w, (l, R.may(l))
assert R.may(None) == "unknown"
R.licence = lambda url, page=None: ("CC BY-NC 4.0", "x", url); assert no(R.get, "https://zenodo.org/records/1/files/a.png", "t", "w"), "wrong licence"
R.licence = lambda url, page=None: ("CC0", "x", url)
for f in ("a.exe", "a.blend", "a.ps1", "a.npy", "a.pkl", "a.bat", "a", "a.7z"):
    assert no(R.get, "https://zenodo.org/records/1/files/" + f, "t", "w"), f
assert no(R.room, R.FILE + 1)
z = os.path.join(T.name, "z.zip")
with zipfile.ZipFile(z, "w") as h:
    for n in ("../../out.txt", "ok/a.txt", "run.exe", "code.py", "C:/x.txt"):
        h.writestr(n, "x")
into = os.path.join(T.name, "in"); R.unpack(z, into); got = sorted(os.path.relpath(os.path.join(d, f), T.name).replace("\\", "/") for d, _, F in os.walk(T.name) for f in F)
assert not any(g.endswith((".exe", ".py")) for g in got) and "in/ok/a.txt" in got and all(g.startswith("in/") or g == "z.zip" for g in got) and not os.path.exists(os.path.join(T.name, "..", "out.txt")), got
R.write_log("get", "x", int(R.DAY)); assert no(R.room, 5), "one day is one day"
R.note("a b", "fact", ["https://a.org/1", "https://b.org/1"]); assert "two sources" in open(os.path.join(T.name, "a_b", "NOTES.md"), encoding="utf-8").read() and no(R.note, "a", "f", ["a book"])
print("research_test: all good")
