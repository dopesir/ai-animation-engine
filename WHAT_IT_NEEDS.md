# Everything this engine uses

Nothing here has to be checked by hand: `python setup.py list` looks at this computer and says what is there and what is missing; the AI does it at every start and tells you. **In the big zip everything of part 1 that is a program or a model is already in `tools/`, only the acting voices are downloaded.** This page is for the person who wants to know, and for the AI that has to find a fault.

## 1. What is needed
| What | What for | Without it | Who gets it |
|---|---|---|---|
| Windows 10 or 11 | tested only here | the paths do not fit | you |
| an AI app with a strong model that can **see pictures** | it writes, draws and checks | bad films, however good the rest is | you, with your own account |
| Python 3.11 to 3.13 | runs everything | nothing works | `1 Set up.bat` offers it |
| ffmpeg | pictures and sound become one film | no film | set-up |
| Blender 5.1.2 | styles 2, 3 and all sculpted styles | only the drawn styles work | set-up |
| Microsoft Edge | paints the drawn styles | only the sculpted styles work | is part of Windows |
| Python parts, exact versions in `parts_exact.txt` | drawing, sound, listening, checking | nothing works | set-up, into this folder |
| simple voices (Kokoro) | clear voices, many languages | no voices | set-up (inside the big zip) |
| recorded places and sounds, `assets/sounds` | a market, rain, steps, doors, cups, clicks, jingles | bare voices | inside, nothing to install |
| 15 pieces of music, `assets/music` | under explaining films and montages | only calculated notes | inside, nothing to install |
| your own voice (phone, one recording) | the best voice there is, `shared/my_voice.py` | our voices speak | you |
| listening models (Whisper `small` and `base.en`) | captions; hears whether each word is clear | no captions, no check of the voices | set-up (inside the big zip) |
| acting voices (Chatterbox, Hindi and English), exact versions in `parts_exact_voices.txt` | anger, tiredness, whispering | the simple voices speak: clear, but flat | set-up, only with an NVIDIA card with 6 GB |
| Node.js | style 36 only | style 36 does not paint a new picture | set-up |
| NVIDIA card, 4 GB or more | sculpted pictures in seconds | minutes for one picture; the drawn styles do not mind | you |
| letters of Windows (Arial, Georgia, Impact, Segoe UI, Bahnschrift; Nirmala for Hindi) | signs and captions | another font, words may sit differently | part of Windows |
| 25 GB free on the disk, 10 GB of it for work | thousands of pictures while a film is made | it stops in the middle | you |

## 2. What is already in this folder
- **47 styles:** 34 in `shared/styles` (1 to 6 and 10 to 37) and 13 sculpted ones in `shared/sculpted` with finished examples. The numbers 7, 8 and 9 were only tries and are left out.
- **Figures, hands, faces, places, light, weather, materials** made by code: `shared/sculpted`, `paper_theatre`, `room_3d`.
- **Scanned materials and old things** (Poly Haven, CC0): `assets/polyhaven`. Fetching more needs internet: `python shared/sculpted/assets.py find WORD`.
- **Fonts and drawing libraries** (three.js, GSAP, Lottie and others) with their licences: `shared/styles/common`, `shared/styles/licences`. No style loads anything from the internet.
- **Mouth movement** from a voice: `shared/vendor/openfacefx`.
- **Two clip engines** for cutting streams and gameplay: `clips_general`, `clips_games`.
- **The free projects we learned from:** `sources/README.md`.

## 3. When it needs the internet
At the set-up. Later only for more Poly Haven things, for looking at videos on YouTube (`style_radar.py`, `stream_finder.py`, the clip engines) and for your AI app itself. Films are made on this computer.

## 4. Which style needs what
| Styles | Drawn by |
|---|---|
| 1, 4, 5, 6 (flat) and 10 to 37 | Microsoft Edge |
| 2, 3 (`room_3d`) | Blender |
| the 13 sculpted ones | Blender, a graphics card helps very much |
| 36 with a new picture | also Node.js |
| every film with voices | simple or acting voices, listening models, ffmpeg |

## 5. What the AI checks, and when
**Before anything:** `AGENTS.md`; `engine_state.json` (is everything set up?); free disk space; its own eyes (`shared/engine.py eyes`); what is realistic now (`engine.py level`); your taste and old faults (`my_videos/TASTE.md`, `LESSONS.md`); `WHICH_STYLE.md`, `CRAFT.md` and the guide of the style; the pictures of several styles, not only the first.

| Before | Check | Must say |
|---|---|---|
| the voices | `shared/story_test.py LINES.txt`: somebody who knows nothing reads the story once | CLEAR |
| the pictures | the voices: is every word heard clearly (`make.py sound`, `sound_sheet.py`) | no LISTEN left |
| the pictures | `shared/shot_plan.py PLAN.json` | DRAW IT |
| the film | `make.py check`: the whole length, heads cut off, hands through things, eyes, captions | nothing wrong found |
| the film | `make.py stills`, and LOOK: hands, ears, mouths, words, enlarged | nothing wrong, seen with its own eyes |
| every picture on the way | `shared/master_judge.py FOLDER`: a teacher who knows the craft (`guides/MASTER_EYE.md`) says what to keep and the one next step | no mark: it helps, it does not decide |
| every step from one picture to the next | `shared/sculpted/better.py FOLDER OLD NEW`: two strangers see both side by side, in opposite order | both the new one: keep; both the old one: take back; else: too small to see |
| the film | `make.py proof`: samples in full quality, one for every 12 seconds, at least four, judged by a stranger who does not know which are ours | PASSED, otherwise the film does not start |
| showing it | `shared/quality_check.py` | PASSED |
| showing it | `shared/fresh_review.py`: a stranger looks | PASS |
