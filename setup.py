"""Gets this computer ready. It shows what is needed, what for and how big, asks ONE time, and then installs all of it by itself. Safe to run again: it goes on where it stopped.

    python setup.py            shows the list, asks for one yes, installs, tests
    python setup.py list       only shows the list and what you have to do yourself. Installs nothing
    python setup.py yes        for the AI, AFTER the person has seen the list and said yes: installs everything
    python setup.py missing    only says, in plain sentences, what is missing now. Quick. Nothing missing: exit 0
    python setup.py small      the same without the acting voices (about 12 GB less; the simple voices speak instead)
"""
import glob, json, os, platform, shutil, subprocess, sys, time, urllib.request
ROOT = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
VOICES, ACT = os.path.join(ROOT, "tools", "kokoro"), os.path.join(ROOT, "tools", "chatterbox")
TOOLS = os.path.join(ROOT, "tools")                     # in the big zip Python, Blender, ffmpeg, Node.js and all parts lie in here already
OWN, OWN311, WHEELS = os.path.join(TOOLS, "python", "python.exe"), os.path.join(TOOLS, "python311", "python.exe"), os.path.join(TOOLS, "wheels")
ACT_PY = os.path.join(ACT, ".venv", "Scripts", "python.exe")
FROM = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.int8.onnx": 92361271, "voices-v1.0.bin": 28214398}
STATE = os.path.join(ROOT, "engine_state.json")
MAC = sys.platform == "darwin"                          # a Mac with an Apple chip (M1 or newer). Everything of the Mac stands in the part "THE MAC" below; Windows is not touched by it
MAC_FINDS = '''"""Written by setup.py: on a Mac every program of the engine finds the tools, the letters, the browser and the place for big files here."""
import os
_root = os.path.abspath(__file__)
for _ in range(5):
    _root = os.path.dirname(_root)
os.environ["PATH"] = ":".join([os.path.join(_root, "tools", "bin"), os.environ.get("PATH", ""), "/opt/homebrew/bin"])
os.environ.setdefault("ENGINE_WORK", os.path.expanduser("~/engine_work"))
os.environ.setdefault("ENGINE_FONTS", os.path.join(_root, "tools", "fonts"))
os.environ.setdefault("ENGINE_BROWSER", "msedge" if os.path.isdir("/Applications/Microsoft Edge.app") else "chrome" if os.path.isdir("/Applications/Google Chrome.app") else "chromium")
os.environ.setdefault("ENGINE_ANGLE", "metal")
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
'''
FINDS = '''"""Written by setup.py: every program of the engine finds the ffmpeg, Blender and Node.js that lie in tools/."""
import os
_root = os.path.abspath(__file__)
for _ in range(4):
    _root = os.path.dirname(_root)
os.environ["PATH"] = "".join(p + ";" for p in (os.path.join(_root, "tools", "bin"), os.path.join(_root, "tools", "blender")) if os.path.isdir(p)) + os.environ.get("PATH", "")
'''
EARS = ("small", "base.en")                                                     # what the engine listens with: every language, English
FONTS = ("arial.ttf", "arialbd.ttf", "ariblk.ttf", "georgia.ttf", "georgiab.ttf", "georgiai.ttf", "impact.ttf", "segoeuib.ttf", "seguisb.ttf", "seguibl.ttf", "bahnschrift.ttf")
HELLO = """
  ANIMATION ENGINE
  You say what you want to see. Your AI writes, draws, speaks, films and checks it on this computer.
  All styles as pictures: START.html

  KNOW THIS FIRST
  1. It is as good as your AI. Take the strongest model of your AI app, one that can SEE pictures, with
     long thinking switched on. A small model makes bad films here, however good the engine is.
  2. Start small: 10 to 20 seconds, one style, two people. Look at the still pictures before anything is filmed.
  3. It is drawn and sculpted, not real: no famous figures, voices or songs.
  4. The first try has faults. Two or three rounds of repairs are normal, they use your AI plan's limit.
  5. You look last. The checks find many faults, not all of them.
"""
MAC_YOURS = """
  WHAT ONLY YOU CAN DO
  - When the Mac asks whether a program may be opened or may use a folder, read its name and allow it.
  - Have an AI app that can read files and run commands (Claude Code, Antigravity, Codex ...), with your own
    account. Sign in yourself. Never give your password to the AI or to this program.
  - Choose the strongest model there, one that can see pictures.
  - Keep this folder in your home folder, for example ~/engine, not on the Desktop, in Documents or in iCloud.
  - When this is finished: close your AI app completely (Cmd+Q) and open it again.
  - Then open this folder in it and write:  Read AGENTS.md and start.
  - Look at the stills and say what is wrong. Your eyes decide. Uploading a film anywhere is your step too.
"""
YOURS = """
  WHAT ONLY YOU CAN DO
  - When Windows asks "Do you want to allow this app to make changes?", check the name and click Yes.
  - Have an AI app that can read files and run commands (Claude Code, Antigravity, Codex ...), with your own
    account. Sign in yourself. Never give your password to the AI or to this program.
  - Choose the strongest model there, one that can see pictures.
  - Keep this folder in a short place such as C:\\engine, not inside OneDrive, Dropbox or Google Drive.
  - When this is finished: close your AI app completely and open it again, so that it finds the new programs.
  - Then open this folder in it and write:  Read AGENTS.md and start.
  - Look at the stills and say what is wrong. Your eyes decide. Uploading a film anywhere is your step too.
"""


def path_again():
    """Programs that were just installed are found without a new window."""
    if MAC:
        os.environ["PATH"] = ":".join([os.path.join(TOOLS, "bin"), os.environ.get("PATH", ""), "/opt/homebrew/bin"]); return
    import winreg
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"), (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(root, key) as k:
                new = os.path.expandvars(winreg.QueryValueEx(k, "Path")[0])
        except OSError:
            continue
        have = os.environ["PATH"].lower().split(";")
        os.environ["PATH"] += "".join(";" + p for p in new.split(";") if p and p.lower() not in have)
    os.environ["PATH"] = "".join(p + ";" for p in (os.path.join(TOOLS, "bin"), os.path.join(TOOLS, "blender")) if os.path.isdir(p)) + os.environ["PATH"]


def blender():
    if MAC:
        return next((f for f in (os.path.join(TOOLS, "bin", "blender"),) if os.path.exists(f)), None)
    own = os.path.join(TOOLS, "blender", "blender.exe")
    return own if os.path.exists(own) else shutil.which("blender") or next(iter(sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"), reverse=True)), None)


def card():
    if MAC:                                             # one memory for everything: about half of it can serve the graphics
        try:
            ask = lambda n: subprocess.run(["sysctl", "-n", n], capture_output=True, text=True, timeout=20).stdout.strip()
            return ask("machdep.cpu.brand_string"), int(ask("hw.memsize")) // 2 ** 21
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return "", 0
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0].rsplit(",", 1)
        return q[0].strip(), int(q[1])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return "", 0


def python311():
    """The acting voices need Python 3.11, beside the one you have."""
    if MAC:                                             # uv brings one of its own into tools/, the Mac's Python stays as it is
        uv = os.path.join(ROOT, ".venv", "bin", "uv"); env = dict(os.environ, UV_PYTHON_INSTALL_DIR=os.path.join(TOOLS, "python311"))
        subprocess.run([PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "uv"], check=True); subprocess.run([uv, "python", "install", "3.11"], env=env, check=True)
        return [subprocess.run([uv, "python", "find", "--managed-python", "3.11"], env=env, capture_output=True, text=True, check=True).stdout.strip()]
    for c in ([OWN311], ["py", "-3.11"], [os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python311\python.exe")]):
        try:
            if subprocess.run([*c, "-c", "pass"], capture_output=True, timeout=30).returncode == 0:
                return c
        except (OSError, subprocess.TimeoutExpired):
            pass


def parts_there():
    try:
        return subprocess.run([PY, "-c", "import numpy, scipy, PIL, cv2, playwright, faster_whisper, kokoro_onnx, soundfile, OpenEXR, yt_dlp"], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def acting_there():
    return os.path.exists(os.path.join(ACT, "ready.txt")) and os.path.exists(ACT_PY)


def hub():
    return os.environ.get("HF_HUB_CACHE") or os.path.join(os.environ.get("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface"), "hub")


def ear_there(name):
    return bool(glob.glob(os.path.join(hub(), "models--Systran--faster-whisper-" + name, "snapshots", "*", "model.bin")))


def ears():
    """Whisper writes down what a voice really said: without it no caption and no check of a voice. In the big zip it lies in tools/listening."""
    for n in EARS:
        packed = os.path.join(ROOT, "tools", "listening", "models--Systran--faster-whisper-" + n)
        if ear_there(n):
            continue
        if os.path.isdir(packed):
            shutil.copytree(packed, os.path.join(hub(), os.path.basename(packed)), dirs_exist_ok=True)
        else:
            subprocess.run([PY, "-c", f"from faster_whisper import download_model; download_model('{n}')"], check=True)


def voices_there():
    return all(os.path.exists(os.path.join(VOICES, n)) and os.path.getsize(os.path.join(VOICES, n)) == s for n, s in FILES.items())


def needs():
    """name, what for, MB to download, GB on the disk, from whom, is it there, how it is installed"""
    b, vram = blender(), card()[1]
    if MAC:
        rows = [("Python parts", "drawing, listening, checking (stay inside this folder)", 260, 1.2, "pypi.org, free", parts_there(), parts),
                ("ffmpeg", "puts pictures and sound together into one film file", 60, .2, "ffmpeg.martin-riedl.de, free", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), mac_ffmpeg),
                ("Blender 5.1", "builds the sculpted people, places and light", 340, 1.2, "blender.org, free", bool(b), mac_blender)]
    else:
        rows = []
    rows += [] if MAC else [("ffmpeg", "puts pictures and sound together into one film file", 110, .4, "ffmpeg.org, free", bool(shutil.which("ffmpeg")), ffmpeg),
            ("Blender 5.1", "builds the sculpted people, places and light", 380, 1.2, "blender.org, free", bool(b), get_blender),
            ("Python parts", "drawing, listening, checking (stay inside this folder)", 0 if os.path.isdir(WHEELS) else 260, 1.2, "pypi.org, free", parts_there(), parts)]
    rows += [("simple voices", "clear voices, English and Hindi among others", 120, .2, "Kokoro, free", voices_there(), fetch),
            ("listening", "hears what a voice really said: captions, and the check of every voice", 0 if os.path.isdir(os.path.join(ROOT, "tools", "listening")) else 610, .7, "Whisper, free (MIT)", all(map(ear_there, EARS)), ears)]
    rows.append(("Node.js", "only for style 36, a painting that paints itself", 30, .1, "nodejs.org, free", bool(shutil.which("node")), mac_node if MAC else node))
    if vram >= 5500 or "acting" in sys.argv:
        rows.append(("acting voices", "voices with feeling, Hindi and English: angry, tired, whispering", 6700 if MAC else 9200, 8 if MAC else 12.5, "Chatterbox, free (MIT)", acting_there(), acting))
    return rows


def machine_rows():
    if MAC:
        name, mem = card(); cloud = next((c for c in ("OneDrive", "Dropbox", "Google Drive", "Mobile Documents", "/Desktop/", "/Documents/") if c.lower() in (ROOT + "/").lower()), "")
        return [("Mac with an Apple chip (M1 or newer)", platform.machine() == "arm64", "Older Macs with an Intel chip can not run Blender 5.1. Is this an Apple chip? Then the Python is the wrong one: take the one from python.org.", True),
                (f"Python {platform.python_version()}", (3, 11) <= sys.version_info[:2] <= (3, 13), "Get Python 3.13 from python.org/downloads/macos, open the file, then start this again.", True),
                ("a folder that is not synchronised", not cloud, f"This folder is inside {cloud.strip('/')}. iCloud may move files away while a film is made. Move it, for example to ~/engine.", False),
                (f"{name}, {round(mem / 512)} GB memory", mem >= 7000, "With 8 GB: close everything else while a 3D film is drawn; the simple voices speak instead of the acting ones.", False)], name, mem
    edge = any(os.path.exists(os.path.join(os.environ.get(v, "?"), "Microsoft", "Edge", "Application", "msedge.exe")) for v in ("ProgramFiles", "ProgramFiles(x86)"))
    name, vram = card(); cloud = next((c for c in ("OneDrive", "Dropbox", "Google Drive") if c.lower() in ROOT.lower()), "")
    no_font = [f for f in FONTS if not os.path.exists("C:/Windows/Fonts/" + f)]
    rows = [("Windows 10 or 11", platform.system() == "Windows", "This engine was only tested on Windows.", True),
            (f"Python {platform.python_version()}", (3, 11) <= sys.version_info[:2] <= (3, 13), "Get Python 3.13 from python.org and tick 'Add to PATH', then start this again.", True),
            ("Microsoft Edge (draws the flat styles)", edge, "microsoft.com/edge", True),
            ("Hindi letters (Nirmala UI)", os.path.exists("C:/Windows/Fonts/Nirmala.ttf") or os.path.exists("C:/Windows/Fonts/Nirmala.ttc"), "Only for Hindi films: Windows Settings, Optional features, 'Devanagari'.", False),
            ("the letters of Windows", not no_font, f"Not there: {', '.join(no_font)}. Signs and captions in some examples need them; the AI may take another font.", False),
            ("a folder that is not synchronised", not cloud, f"This folder is inside {cloud}. Move it, for example to C:\\engine.", False),
            (f"graphics card: {name or 'no NVIDIA card found'}" + (f", {round(vram / 1024)} GB" if vram else ""), vram >= 3500, "The sculpted films become slow (minutes for one picture). The drawn styles do not mind.", False)]
    return rows, name, vram


def machine():
    rows, name, vram = machine_rows()
    print("\n  THIS COMPUTER")
    for n, ok, help_, must in rows:
        print(("    ok       " if ok else "    MISSING  " if must else "    careful  ") + n + ("" if ok else "\n               " + help_))
    if 0 < vram < 5500:
        print("    note     the acting voices need a card with 6 GB; here the simple voices speak")
    return all(ok for _, ok, _, must in rows if must), name


def missing():
    """Plain sentences for the AI to pass on. Nothing is installed."""
    out = [f"{'MUST' if must else 'GOOD TO KNOW'}, not right yet: {n}. {help_}" for n, ok, help_, must in machine_rows()[0] if not ok]
    for n, why, mb, gb, who, ok, _ in needs():
        if not ok:
            size = f"{mb / 1000:.1f} GB to download" if mb > 900 else f"{mb} MB to download" if mb else "it lies in this folder already, it only has to be unpacked"
            out.append(f"{'GOOD TO HAVE' if n in ('Node.js', 'acting voices') else 'MUST'}: {n} is not there ({why}; {size}, {who}). I can install it: python setup.py yes")
    if not os.path.exists(STATE):
        out.append("MUST: the set-up has not run to its end yet: python setup.py list, the person's yes, then python setup.py yes")
    print("\n".join(["TELL THE PERSON, in their language, what is missing and what happens without it, and ask for one yes:", *out]) if out else "Everything is there.")
    return any(x.startswith("MUST") for x in out)


def show(rows):
    print("\n  WHAT THE ENGINE NEEDS")
    for n, why, mb, gb, who, ok, _ in rows:
        print(f"    {'is there' if ok else 'to get  '}  {n:15s} {'' if ok else f'{mb / 1000:.1f} GB download, ' if mb > 900 else f'{mb} MB download, '}{why} ({who})")
    todo = [r for r in rows if not r[5]]; mb, gb = sum(r[2] for r in todo), sum(r[3] for r in todo); free = shutil.disk_usage(ROOT).free / 1e9
    print(f"\n    Together: {mb / 1000:.1f} GB to download, {gb:.0f} GB on the disk, and 10 GB must stay free for making films. Free now: {free:.0f} GB")
    print("    With your yes all of it is installed, and you accept the free licences of these programs. Nothing is bought, nothing is sent anywhere.")
    return todo, free - gb >= 10


def winget(name, *more):
    if not shutil.which("winget"):
        raise OSError(f"{name}: this Windows has no 'winget'. Get 'App Installer' from the Microsoft Store and run this again")
    return subprocess.run(["winget", "install", "--id", name, "-e", "--source", "winget", "--silent", "--accept-package-agreements", "--accept-source-agreements", *more], stdin=subprocess.DEVNULL).returncode


# ---------------------------------------------------------------- THE MAC
def mac_get(url, to):
    """curl, because the Python from python.org has no certificates at first."""
    os.makedirs(os.path.dirname(to), exist_ok=True); subprocess.run(["curl", "-fL", "--retry", "3", "-s", "-S", "-o", to, url], check=True); return to


def mac_bin(name, text=None, link=None):
    """One program in tools/bin: a small start file or a link."""
    f = os.path.join(TOOLS, "bin", name); os.makedirs(os.path.dirname(f), exist_ok=True)
    if os.path.lexists(f):
        os.remove(f)
    if link:
        os.symlink(link, f)
    else:
        with open(f, "w") as h:
            h.write(text)
        os.chmod(f, 0o755)


def mac_ffmpeg():
    for n in ("ffmpeg", "ffprobe"):
        z = mac_get(f"https://ffmpeg.martin-riedl.de/redirect/latest/macos/arm64/release/{n}.zip", os.path.join(TOOLS, "bin", n + ".zip"))
        subprocess.run(["ditto", "-x", "-k", z, os.path.join(TOOLS, "bin")], check=True); os.remove(z); os.chmod(os.path.join(TOOLS, "bin", n), 0o755)
        subprocess.run([os.path.join(TOOLS, "bin", n), "-version"], check=True, capture_output=True)


def mac_blender():
    app, there = os.path.join(TOOLS, "Blender.app"), "/Applications/Blender.app"
    if not os.path.isdir(app):
        z, at = mac_get("https://download.blender.org/release/Blender5.1/blender-5.1.2-macos-arm64.dmg", os.path.join(TOOLS, "blender.dmg")), os.path.join(TOOLS, "blender_disk")
        os.makedirs(at, exist_ok=True); subprocess.run(["hdiutil", "attach", z, "-nobrowse", "-readonly", "-quiet", "-mountpoint", at], check=True, stdin=subprocess.DEVNULL)
        try:
            subprocess.run(["ditto", os.path.join(at, "Blender.app"), app], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", at, "-quiet"], stdin=subprocess.DEVNULL)
        os.remove(z)
    mac_bin("blender", '#!/bin/sh\nhere="$(cd "$(dirname "$0")/.." && pwd)"\nexport ENGINE_WORK="${ENGINE_WORK:-$HOME/engine_work}" ENGINE_FONTS="${ENGINE_FONTS:-$here/fonts}"\n[ -f "$here/draw_with_the_processor" ] && export ENGINE_GPU=CPU\nexec "$here/Blender.app/Contents/MacOS/Blender" "$@"\n')
    subprocess.run([os.path.join(TOOLS, "bin", "blender"), "--version"], check=True, capture_output=True)


def mac_node():
    subprocess.run([PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "nodejs-wheel-binaries"], check=True)
    f = subprocess.run([PY, "-c", "import nodejs_wheel, os; print(os.path.join(os.path.dirname(nodejs_wheel.__file__), 'bin', 'node'))"], capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run([f, "--version"], check=True, capture_output=True); mac_bin("node", link=f)


def mac_letters():
    """The scenes ask for the letters of Windows by their file names. Here stands under every name the closest letter this Mac or the engine has."""
    to, own = os.path.join(TOOLS, "fonts"), os.path.join(ROOT, "shared", "styles", "common", "fonts", "Poppins-Bold.ttf"); os.makedirs(to, exist_ok=True)
    S = "/System/Library/Fonts/"; P = S + "Supplemental/"; hindi = [S + "Kohinoor.ttc", P + "Devanagari Sangam MN.ttc", P + "DevanagariMT.ttc"]
    for name, choice in {"arial.ttf": [P + "Arial.ttf"], "arialbd.ttf": [P + "Arial Bold.ttf"], "ariblk.ttf": [P + "Arial Black.ttf"], "georgia.ttf": [P + "Georgia.ttf"], "georgiab.ttf": [P + "Georgia Bold.ttf"], "georgiai.ttf": [P + "Georgia Italic.ttf"],
                         "impact.ttf": [P + "Impact.ttf"], "segoeuib.ttf": [P + "Arial Bold.ttf"], "seguisb.ttf": [P + "Arial Bold.ttf"], "seguibl.ttf": [P + "Arial Black.ttf"], "bahnschrift.ttf": [P + "DIN Condensed Bold.ttf", P + "Arial Bold.ttf"],
                         "Nirmala.ttf": hindi, "Nirmala.ttc": hindi, "nirmalab.ttf": hindi}.items():
        shutil.copyfile(next((f for f in choice if os.path.exists(f)), own), os.path.join(to, name))


def mac_folder(venv):
    """The rules and tools say .venv/Scripts/python.exe. On a Mac that name leads to the same Python."""
    if not os.path.lexists(os.path.join(venv, "Scripts")):
        os.symlink("bin", os.path.join(venv, "Scripts"))
    if not os.path.lexists(os.path.join(venv, "bin", "python.exe")):
        os.symlink("python", os.path.join(venv, "bin", "python.exe"))


def show_file(f):
    subprocess.run(["open", f]) if MAC else os.startfile(f)


# ---------------------------------------------------------------- WINDOWS
def ffmpeg():
    winget("Gyan.FFmpeg"); path_again()
    if not shutil.which("ffmpeg"):
        raise OSError("ffmpeg could not be installed. By hand: winget install Gyan.FFmpeg, then a new window")


def get_blender():
    winget("BlenderFoundation.Blender", "--version", "5.1.2")                 # the version this engine was made with
    if not blender():
        winget("BlenderFoundation.Blender")
    if not blender():
        raise OSError("Blender could not be installed. By hand: blender.org/download, then run this again")


def node():
    winget("OpenJS.NodeJS.LTS"); path_again()
    if not shutil.which("node"):
        raise OSError("Node.js could not be installed. By hand: nodejs.org")


def parts():
    try:
        alive = subprocess.run([PY, "-c", "pass"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        alive = False
    if not alive:                                            # new, or the folder was moved: then its Python points to the old place
        subprocess.run([sys.executable, "-m", "venv", "--clear", os.path.join(ROOT, ".venv")], check=True)
        if MAC:
            mac_folder(os.path.join(ROOT, ".venv"))
    with open(glob.glob(os.path.join(ROOT, ".venv", *(("lib", "python3*") if MAC else ("Lib",)), "site-packages"))[0] + "/sitecustomize.py", "w", encoding="utf-8") as h:
        h.write(MAC_FINDS if MAC else FINDS)
    pip = [PY, "-m", "pip", "install", "-q", "--no-cache-dir", "--disable-pip-version-check", "-r"]
    if os.path.isdir(WHEELS) and subprocess.run([*pip, os.path.join(ROOT, "parts_exact.txt"), "--no-index", "--find-links", WHEELS]).returncode == 0:
        return                                               # all from this folder, no internet needed
    if subprocess.run([*pip, os.path.join(ROOT, "parts_exact.txt")]).returncode:       # exactly the versions this engine was made with; newer ones only if those do not fit this Python
        subprocess.run([*pip, os.path.join(ROOT, "requirements.txt")], check=True)
    if MAC:
        mac_letters()
        if not any(os.path.isdir(f"/Applications/{n}.app") for n in ("Microsoft Edge", "Google Chrome")):
            subprocess.run([PY, "-m", "playwright", "install", "chromium"], check=True)       # draws the flat styles when neither Edge nor Chrome is there


def fetch():
    os.makedirs(VOICES, exist_ok=True)
    for name, size in FILES.items():
        f = os.path.join(VOICES, name)
        if os.path.exists(f) and os.path.getsize(f) == size:
            continue
        mac_get(FROM + name, f + ".part") if MAC else urllib.request.urlretrieve(FROM + name, f + ".part")
        if os.path.getsize(f + ".part") != size:
            raise OSError("the download of the voices is not complete")
        os.replace(f + ".part", f)


def acting():
    """Its own Python 3.11 with its own parts, so that it can never disturb the rest."""
    p = python311()
    if not p:
        winget("Python.Python.3.11"); p = python311()
    if not p:
        raise OSError("Python 3.11 could not be installed (python.org has it too)")
    if not os.path.exists(ACT_PY):
        subprocess.run([*p, "-m", "venv", os.path.join(ACT, ".venv")], check=True)
        if MAC:
            mac_folder(os.path.join(ACT, ".venv"))
    pip = [ACT_PY, "-m", "pip", "install", "-q", "--no-cache-dir", "--disable-pip-version-check"]
    subprocess.run([*pip, "torch==2.6.0", "torchaudio==2.6.0", *([] if MAC else ["--index-url", "https://download.pytorch.org/whl/cu124"])], check=True)
    if subprocess.run([*pip, "chatterbox-tts==0.1.7", "-c", os.path.join(ROOT, "parts_exact_voices.txt")]).returncode:
        subprocess.run([*pip, "chatterbox-tts==0.1.7"], check=True)
    job = os.path.join(ACT, "test.json")                        # the first sentence of a language also loads its voice model
    for lang, voice, long, short in (("hi", "hm_omega", "मैं इस घर में बहुत सालों से रहता हूँ। यहाँ इंसान सुनना सीख जाता है।", "नमस्ते, मैं तैयार हूँ।"),
                                     ("en-gb", "bm_george", "I have lived in this house for many years. You learn to listen here.", "Hello there, I am ready now.")):
        sample, out = os.path.join(ACT, f"sample_{lang[:2]}.wav"), os.path.join(ACT, f"test_{lang[:2]}.wav")
        with open(job, "w", encoding="utf-8") as h:
            json.dump([{"lang": lang, "say": long, "voice": {voice: 1.0}, "speed": 1.0, "out": sample}], h)
        subprocess.run([PY, os.path.join(ROOT, "paper_theatre", "sound", "say.py"), job], check=True)
        with open(job, "w", encoding="utf-8") as h:
            json.dump([{"lang": lang[:2], "say": short, "sample": sample, "feeling": .6, "pace": .4, "temperature": .8, "seed": 7, "out": out}], h)
        subprocess.run([ACT_PY, os.path.join(ROOT, "paper_theatre", "sound", "act.py"), "--model", job], check=True, env=dict(os.environ, HF_HOME=os.path.join(ACT, "models"), PYTHONWARNINGS="ignore"))
        if not os.path.exists(out) or os.path.getsize(out) < 20000:
            raise OSError("the acting voice said nothing")
    with open(os.path.join(ACT, "ready.txt"), "w") as h:
        h.write("ok")


def test_film(work, quiet=False):
    """Seven seconds of paper theatre with voices: the whole way from words to film once."""
    ex, how = os.path.join(ROOT, "paper_theatre", "examples", "first_scene"), {"check": True, "stdin": subprocess.DEVNULL, **({"capture_output": True} if quiet else {})}
    subprocess.run([PY, os.path.join(ROOT, "paper_theatre", "episode.py"), "sound", os.path.join(ex, "sound_scene.json"), os.path.join(work, "snd")], **how)
    film = os.path.join(work, "first_test.mp4")
    subprocess.run([PY, os.path.join(ROOT, "paper_theatre", "render_scene.py"), os.path.join(ex, "scene.html"), os.path.join(work, "snd"), film], **how)
    if not os.path.exists(film):
        raise OSError("no film came out")
    return film


def test_sculpted(work):
    """The ready doll's house scene: voices, then four pictures. They must look like shared/sculpted/examples/02_1.jpg to 02_4.jpg."""
    make = [PY, os.path.join(ROOT, "shared", "sculpted", "make.py")]
    if not os.path.exists(os.path.join(work, "scene.py")):
        subprocess.run([*make, "new", "2", work], check=True)
    subprocess.run([*make, "sound", work], check=True)
    slow = os.path.join(TOOLS, "draw_with_the_processor")
    if MAC and not os.path.exists(slow):                 # a graphics chip that hangs says nothing: the first picture must come within ten minutes
        import signal
        first, end = os.path.join(work, "stills", "00.png"), time.time() + float(os.environ.get("ENGINE_GPU_WAIT", 600))
        p = subprocess.Popen([*make, "stills", work], start_new_session=True)
        while p.poll() is None and (os.path.exists(first) or time.time() < end):
            time.sleep(2)
        if p.poll() == 0:
            return os.path.join(work, "stills.jpg")
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL); p.wait()
        open(slow, "w").close(); print("The graphics chip gave no picture. From now on the processor draws: the same pictures, slower.", flush=True)
    subprocess.run([*make, "stills", work], check=True)
    return os.path.join(work, "stills.jpg")


def main():
    how, person = (sys.argv[1:] or [""])[0], sys.stdin.isatty() and sys.stdout.isatty()
    if how not in ("", "list", "check", "missing", "yes", "small"):
        sys.exit(__doc__)
    if not MAC and os.path.exists(OWN) and os.path.normcase(os.path.realpath(sys.executable)) != os.path.normcase(os.path.realpath(OWN)):
        sys.exit(subprocess.call([OWN, os.path.abspath(__file__), *sys.argv[1:]]))      # always the Python that belongs to the packed parts
    path_again()
    if how == "missing":
        sys.exit(missing())
    print(HELLO); good, gpu = machine(); rows = needs()
    if how == "small":
        rows = [r for r in rows if r[0] != "acting voices"]
    todo, room = show(rows); print(MAC_YOURS if MAC else YOURS)
    if not good:
        sys.exit("  Please repair what is MISSING first, then start this again. Nothing was installed.")
    if not room:
        sys.exit("  Not enough free space. Make room, or take the small way: python setup.py small. Nothing was installed.")
    if how in ("list", "check"):
        return
    if how == "":
        if not person:
            sys.exit("  Nothing was installed. AI: show the person this list in simple words and ask for ONE yes. Then: python setup.py yes")
        a = input("  May I install all of this now?  yes = everything   small = without the acting voices   no = nothing:  ").strip().lower()
        if a not in ("yes", "y", "small"):
            sys.exit("  Nothing was installed. Come back whenever you like.")
        todo = [r for r in todo if a != "small" or r[0] != "acting voices"]
    without = []
    for i, r in enumerate(todo, 1):
        print(f"\n[{i} of {len(todo)}] {r[0]}, {r[2]} MB. This can take a while and stay quiet.", flush=True)
        try:
            r[6]()
        except (subprocess.CalledProcessError, OSError) as e:
            if r[0] == "Node.js":
                without.append("Node.js did not come: only style 36 needs it (nodejs.org).")
            elif r[0] == "acting voices":
                without.append(f"The acting voices did not work ({str(e)[:200]}). The simple voices speak instead; run setup again to try once more.")
            else:
                raise
            print("    DID NOT WORK: " + without[-1], flush=True); continue
        print("    done", flush=True)
    print("\nTest 1: seven seconds of paper theatre ", flush=True)
    t0, videos = time.time(), os.path.join(ROOT, "my_videos"); film = test_film(os.path.join(videos, "first_test"))
    print("\nTest 2: four sculpted pictures (the first time Blender prepares the graphics card, up to 10 minutes)", flush=True)
    still = test_sculpted(os.path.join(videos, "first_sculpted"))
    old = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    json.dump({**old, "blender": blender(), "gpu": gpu, "node": bool(shutil.which("node")), "acting_voices": acting_there(), "python": PY, "set_up": time.strftime("%Y-%m-%d"), "test_seconds": round(time.time() - t0)}, open(STATE, "w", encoding="utf-8"), indent=1)
    if not os.path.exists(os.path.join(ROOT, "safe", "1.zip")):
        print("\nA safe copy, so that tuning can never break it for good", flush=True)
        subprocess.run([PY, os.path.join(ROOT, "shared", "engine.py"), "save", "as it was delivered"], check=True)
    print("\nREADY." + "".join("\n  " + w for w in without) + f"\n  Test film:      {film}\n  Test pictures:  {still}\n  Put the pictures beside shared/sculpted/examples/02_1.jpg to 02_4.jpg: they must look the same. If they do, this computer can do\n  everything this engine can do, and from now on only the AI model and the story decide how good it gets.\n\n  NOW YOU: close your AI app and open it again, open this folder in it, choose its strongest model, and write:\n  Read AGENTS.md and start.")
    if person:
        for f in (os.path.join(ROOT, "START.html"), film, still):
            show_file(f)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    try:
        main()
    except (subprocess.CalledProcessError, OSError) as e:
        sys.exit(f"\nSOMETHING DID NOT WORK: {str(e)[:600]}\nNo internet? Try again. Otherwise show this whole window to your AI, it can repair it. Starting this again goes on where it stopped.")
