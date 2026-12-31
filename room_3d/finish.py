"""Pictures from Blender + sound -> film with burnt-in captions, subtitles and the data for the checks.
    python finish.py PICTURES SOUND_FOLDER FILM.mp4        PICTURES: 00000.jpg, 00002.jpg ... (on twos) and acts_*.json"""
import glob, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, next(p for p in (os.path.join(HERE, *up, "shared") for up in ([".."], ["..", "..", ".."])) if os.path.isdir(p)))
import any_style as A
from PIL import Image, ImageDraw, ImageFont


def main(pics, snd, out):
    pics, snd = os.path.abspath(pics), os.path.abspath(snd)
    data = A.voice(os.path.dirname(snd)) if os.path.basename(snd) == "snd" else None
    if data is None:
        sys.exit('name the sound folder "snd"')
    acts = {int(k): v for f in glob.glob(os.path.join(pics, "acts_*.json")) for k, v in json.load(open(f)).items()}
    n, W = round(data["total"] * A.FPS), None
    with A.scratch(os.path.basename(pics) + "_finish") as d:
        for f in range(n):
            im = Image.open(os.path.join(pics, f"{f // 2 * 2:05d}.jpg")).convert("RGB")
            im = im.resize((1080, im.height * 1080 // im.width), Image.LANCZOS) if im.width < 1080 else im      # small test pictures: the check measures in 1080 wide
            W = im.width
            c = next((c for c in data["captions"] if c["start"] <= f / A.FPS < c["end"]), None)
            if c:
                font, g = ImageFont.truetype(os.path.join(A.STYLES, "common", "fonts", "Poppins-Bold.ttf"), round(W * .078)), ImageDraw.Draw(im)
                g.text((W / 2, im.height * .84), c["text"], font=font, fill="white", stroke_width=round(W * .011), stroke_fill="#16101c", anchor="mm")
            im.save(os.path.join(d, f"{f:05d}.jpg"), quality=95)
        print("DONE", A.finish(os.path.dirname(snd), out, data, d, [acts.get(f // 2 * 2, {}) for f in range(n)]))
    record = os.path.splitext(os.path.abspath(out))[0] + "_acting.json"
    d = json.load(open(record, encoding="utf-8"))
    json.dump({**d, "on_twos": True}, open(record, "w", encoding="utf-8"))     # every picture stands twice on purpose, that is no stutter
    plan = os.path.join(os.path.dirname(snd), "plan.json")                   # the plan lies next to the sound folder
    if os.path.exists(plan):
        shutil.copy(plan, os.path.splitext(os.path.abspath(out))[0] + "_plan.json")
    A.follow(os.path.abspath(out))


if __name__ == "__main__":
    main(*sys.argv[1:]) if len(sys.argv) == 4 else sys.exit(__doc__)
