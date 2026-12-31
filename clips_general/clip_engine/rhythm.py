"""Two rules from counting why clips were refused: silence, and captions on the game's own words. Uses no AI limit.

Silence: talking starts within 1.0 s, no pause over 1.7 s. ONE pause up to 3.5 s is fine when the big action happens in it: the
squirrel kick (3.4 s without a word, right on the kick) passed the strict check and the user said yes. Counted on 15 clips: this
stops 9 of 11 refused ones and none of the 4 good ones.
Captions: Windows reads the words in the picture before ours are drawn, and the whole clip gets the one height that covers the fewest.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np

START_S, PAUSE_S, ACTION_PAUSE_S = 1.0, 1.7, 3.5


def silences(spans: list[tuple[float, float]], action: tuple[float, float] | None) -> list[dict]:
    """spans: [(from, to)] of talking in clip seconds, in order. Returns what breaks the rule: [{from, to, why}]."""
    if not spans:
        return [{"from": 0.0, "to": 0.0, "why": "nobody says a word, and this form needs a voice. Play without a voice is told with free_edit.py (guides/STORY.md)"}]
    bad = []
    if spans[0][0] > START_S:
        bad.append({"from": 0.0, "to": round(spans[0][0], 2), "why": f"the first word comes after {spans[0][0]:.1f} s (at most {START_S})"})
    used, end = False, spans[0][1]
    for a, b in spans[1:]:
        gap = a - end
        if gap > PAUSE_S + .05:
            on_action = action is not None and action[0] <= a and action[1] >= end
            if on_action and not used and gap <= ACTION_PAUSE_S + .05:
                used = True
            else:
                bad.append({"from": round(end, 2), "to": round(a, 2), "why": f"{gap:.1f} s without a word (at most {PAUSE_S}; one of up to {ACTION_PAUSE_S} only where the action happens)"})
        end = max(end, b)
    return bad


def srt_spans(path: Path) -> list[tuple[float, float]]:
    sec = lambda h, m, s: int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))
    return [(sec(*x[:3]), sec(*x[3:])) for x in re.findall(r"(\d+):(\d+):([\d,.]+) --> (\d+):(\d+):([\d,.]+)", path.read_text(encoding="utf-8", errors="replace"))]


_READ = r"""
param([string]$Dir, [string]$Out)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, $type) { $t = $asTask.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$all = @{}
foreach ($f in Get-ChildItem $Dir -Filter *.png) {
  $sf = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
  $st = Wait-Op ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($st)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $r = Wait-Op ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
  $w = @(); foreach ($l in $r.Lines) { foreach ($x in $l.Words) { $b = $x.BoundingRect; $w += ,@($x.Text, [int]$b.X, [int]$b.Y, [int]($b.X + $b.Width), [int]($b.Y + $b.Height)) } }
  $all[$f.BaseName] = $w; $st.Dispose()
}
$all | ConvertTo-Json -Depth 5 -Compress | Out-File $Out -Encoding utf8
"""


def read_words(folder: Path) -> dict[str, list]:
    """Every word Windows can read in the PNG pictures of a folder: {name: [[word, x0, y0, x1, y1]]}. Empty when it does not work."""
    ps, out = folder / "read.ps1", folder / "words.json"
    ps.write_text(_READ, encoding="utf-8-sig")
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps), str(folder.resolve()), str(out.resolve())],
                       capture_output=True, stdin=subprocess.DEVNULL, timeout=150, check=True)
        data = json.loads(out.read_text(encoding="utf-8-sig"))
    except (subprocess.SubprocessError, OSError, ValueError) as err:
        print(f"[captions] Windows could not read the pictures ({type(err).__name__}): usual height kept", flush=True)
        return {}
    return {k: [x for x in (v or []) if isinstance(x, list)] for k, v in data.items()}


def _ink_to_the_edge(im: np.ndarray, w: list, left: bool) -> bool:
    """Windows leaves half a letter out ("REAT ENEMY"): does ink in the colour of this word run up to the edge beside it?"""
    row = im[max(0, w[2]):w[4]].astype(int)
    box = row[:, max(0, w[1]):w[3]]
    if box.size == 0:
        return False
    light = box.sum(axis=2)
    ink, back = np.median(box[light >= np.percentile(light, 88)], axis=0), np.median(box[light <= np.percentile(light, 40)], axis=0)
    if np.abs(ink - back).max() < 60:
        return False
    border = row[:, :4] if left else row[:, -4:]
    like = (np.abs(border - ink).max(axis=2) < 45).any(axis=1).mean()
    return .08 <= like <= .9


def words_cut(seen: dict[str, list], ours: dict[str, tuple[int, int]] | None = None, folder: Path | None = None) -> list[dict]:
    """Words of the game or the stream that the left or right edge cuts through, in two neighbouring pictures: [{t, word, side}].

    ours: from/to height of our own caption per picture, left out. Before 26 Dec bright stripes at the edge counted as letters: on finished
    clips all 9 alarms were hair, armour, teeth or a shelf (45 minutes of new renders for one clip), and of 57 words cut on purpose it
    found 6. Reading finds 32 of the 57 and raises no alarm on the 4 good clips."""
    letters = lambda s: re.sub(r"[^a-z]", "", s.lower())
    names, edge = sorted(seen, key=float), {}

    def side(w: list) -> str:
        return "left" if w[1] < 1080 - w[3] else "right"

    def at_edge(w: list, n: str, pics: dict = {}) -> bool:
        gap = min(w[1], 1080 - w[3])
        if gap <= 16:
            return True
        if folder is None or gap > 1.1 * (w[4] - w[2]):
            return False
        if (folder, n) not in pics:
            pics.clear()
            pics[folder, n] = cv2.imread(str(folder / f"{n}.png"))
        im = pics[folder, n]
        return im is not None and _ink_to_the_edge(im, w, side(w) == "left")

    def a_word(w: list, n: str) -> bool:
        """Three letters or more; or the one or two letters left over from a word, on one line with a whole word of the same size ("ENEMY F")."""
        if len(letters(w[0])) >= 3:
            return True
        h = w[4] - w[2]
        return len(letters(w[0])) >= 1 and h >= 40 and any(
            len(letters(v[0])) >= 3 and .6 <= (v[4] - v[2]) / h <= 1.6 and abs(v[2] + v[4] - w[2] - w[4]) < .8 * h
            and max(v[1] - w[3], w[1] - v[3]) < 1.5 * h for v in seen[n])

    def same(a: str, b: str) -> bool:
        a, b = letters(a), letters(b)
        return a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= .5

    for n in names:
        lo, hi = (ours or {}).get(n) or (0, 0)
        # Below 1760 lies YouTube's own text: there only a whole sentence of the game counts (26 Dec: "ems you've claimed the squirrel's territory")
        edge[n] = [w for w in seen[n] if w[4] - w[2] >= 22 and (40 < w[2] < 1760 or 1760 <= w[2] < 1880 and sum(
                       len(letters(v[0])) >= 3 and abs(v[2] + v[4] - w[2] - w[4]) < w[4] - w[2] for v in seen[n]) >= 4)
                   and not (w[2] < hi and w[4] > lo) and a_word(w, n) and at_edge(w, n)]
    out = []
    for i, n in enumerate(names):
        for w in edge[n]:
            if any(abs(v[2] - w[2]) < 40 and side(v) == side(w)
                   and same(v[0], w[0])
                   for m in names[max(0, i - 1):i] + names[i + 1:i + 2] for v in edge[m]):
                out.append({"t": float(n), "word": w[0], "side": side(w)})
    return out


def caption_height(seen: dict[str, list], faces: dict[str, list], usual: int, half: int = 75) -> dict:
    """seen: words per picture, faces: face boxes per picture. The one height for the whole clip that covers the least."""
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    names = sorted(seen, key=float)
    keep: dict[str, list] = {n: [] for n in names}
    for i, n in enumerate(names):                        # a real word stays for two pictures; leaves and stones that look like letters do not
        for w in seen[n]:
            q = norm(w[0])
            if len(q) < 4:
                continue
            for m in names[max(0, i - 1):i] + names[i + 1:i + 2]:
                if any(abs(v[2] - w[2]) < 60 and difflib.SequenceMatcher(None, q, norm(v[0])).ratio() >= .7 for v in seen[m]):
                    keep[n].append(w)
                    break
    def under(y: int) -> list[str]:
        return [n for n in names if any(w[1] < 970 and w[3] > 110 and w[2] < y + half and w[4] > y - half for w in keep[n])]
    def on_face(y: int) -> int:
        return sum(any(f[0] < 900 and f[2] > 180 and f[1] < y + half and f[3] > y - half for f in faces.get(n, [])) for n in names)
    now = under(usual)
    best = usual
    if len(now) >= 2:
        rate = lambda y: (len(under(y)) + 3 * on_face(y), abs(y - usual))
        y = min(range(1240, 1641, 20), key=rate)
        if rate(y)[0] <= .5 * rate(usual)[0]:
            best = y
    words = sorted({w[0] for n in under(best) for w in keep[n] if w[2] < best + half and w[4] > best - half})
    return {"y": best, "usual": usual, "pictures": len(names), "covered_at_usual": len(now), "covered_now": len(under(best)), "words_covered": words[:8]}
