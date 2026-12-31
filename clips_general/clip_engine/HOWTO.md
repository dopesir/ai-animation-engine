# Clip engine (`clip_engine/`) — Quick Runbook

Autonomous 4-step pipeline for vertical gaming Shorts (`split`, `meme`, `film`, `spotlight`). Works in `C:/engine_work\clips_general\clip_engine\`; never downloads full 4–5 GB VODs. Requires **zero** hardcoded times, words, beeps, shot cuts, or face coordinates in code.

## First: which tool?
Read guides/STORY.md: how editing works. Then:
- **Only the game, or a voice without a face, or the story needs its own way of showing:** `free_edit.py`. It does what your plan says: follow, close, whole, two panels, slow motion, freeze, ring or arrow, sound before its picture, written lines. Example: `free_edit_example.json`.
- **A player with face and voice, and one of the four ready forms really is the best answer:** `cut.py`.
Never throw good play away because nobody talks in it.

**Before `find.py`: the whole video on a few pages (26 December, night)**
`python clips_general/clip_engine/overview.py LINK` (90 minutes = about 8 pages, 3 MB, 15 s). Every small picture has its time; red times mark black screens (death, loading), sudden new places and red flashes. Choose moments yourself and prepare only those: `find.py LINK --at 12:34,41:05,1:02:10`. Tested: two chosen boss moments had almost no sound (0.6 and 0.4) and would never have been found by listening.
After the clip: `style_book.py used CLIP_ID free`.

**How to work with `free_edit.py`**
1. `find.py` and `moment_check.py` as always (a moment without words is fine).
2. Look at the seconds yourself, two pictures a second: `ffmpeg -ss A -t 40 -i LINK_OR_FILE -vf fps=2,scale=300:-1,tile=8x10 sheet.jpg`. Read the game's own bars and numbers, the best stories hide there (the example: a "last" hit that leaves a hair of health).
3. Write the plan (JSON): the five answers of `story`, `payoff`, and the `shots`, each with `from`, `to` (seconds of the source) and its own `why`.
4. `python clips_general/clip_engine/free_edit.py PLAN.json --look` and open `_cuts.jpg`: every cut, before and after. Repair the plan. Bad plans are refused with the reason in words.
5. The same command without `--look`, then `check.py` as always, then `fresh_review.py`.

| Field of a shot | Meaning |
|---|---|
| `frame` | `"follow"` (stays on the action), `"whole"`, `"face"` (only with a camera), or a panel `{"show": "close", "at": [x, y], "zoom": 2}`, or a list of panels with `h` = share of the height |
| `zoom` | number, or `[1, 1.25]` = slowly closer |
| `above` | 0.76 = nothing below that height: keeps the game's own bars and names out |
| `speed` | 0.4 slow, 3 fast, `[1, 0.4]` slides from one to the other |
| `freeze` | seconds the last picture stands still, the sound falls away |
| `text`, `text_at` | line on the picture; `top`, `middle`, `low`. `text_from`: seconds after the start of the shot |
| `mark` | `{"kind": "ring" or "arrow", "at": [x, y], "size": 0.05, "panel": 0}` |
| `punch` | seconds of the shot at which the picture gets a hit |
| `sound` | `{"kind": "hit, whoosh, rise, drop, tick", "at": 0.6, "loud": 1}`, made by us, free to use |
| `game_sound`, `sound_lead` | loudness of the game; seconds the sound comes before its picture (negative: rings on) |
| `hold` | why this one shot may be long (up to 6.5 s) |
| `corner` | `"face"`: small camera picture in the corner |

Places `at` are 0 to 1 of the game picture. `"at": [[x, y], [x2, y2]]` glides from one place to the other: steer the picture yourself when `follow` runs after something bright instead of the one the story is about. **Begin with `follow` without `at`:** on 27 Dec nearly every shot had a place set by eye, and 4 of 4 clips were refused because the killing blow, the head or the threat stood beside it. The render measures it now and refuses a place that loses 18 % more of the action than following (`mark` on the shot if you mean something else on purpose). **A `whole` picture only as a panel** (`h` up to 0.45). `check.py` says "the sound jumps at the cut": lower `game_sound` of the louder shot. In the plan: `voice` = `none`, `player` (then `words` as in `cut.py`) or `game` (a voice of the game speaks). The style name for `style_book.py` is what it looks like in two words, for example `bar-story`.

## Step 1: `find` (Sound-first candidates + 2 transcripts + 3 frames)
```powershell
python clips_general/clip_engine/find.py "<URL_or_MP4>" --top 14
```
- Downloads **sound only** (`audio.m4a`) + YouTube replay heatmap + chat replay (when present) + YouTube English captions (when present).
- Ranks 12–15 loudness/chat/heatmap peaks, transcribes windows on CPU `int8` Whisper (`CUDA_VISIBLE_DEVICES=-1`), diffs against YouTube captions (or 2nd-pass Whisper) to flag disagreements, grabs **3 frames per candidate**, and locates the facecam with YuNet.
- Outputs in `C:/engine_work\clips_general\clip_engine\<id>\`: `candidates.html`, `candidates.md`, `candidates.json`, `facecam.json`.

- **Camera and black screens:** `Camera hidden` now means the face itself is not at its place; a flash or moving lights behind it are fine. `Black loading screen` gives the seconds to leave out of `seg`: cut before and after them, never through them.

## Step 1b: `judge` (one minute, saves an hour; since 25 December)
```powershell
python shared/moment_check.py --channel clips_general C:/engine_work\clips_general\clip_engine\<id>
```
A fresh conversation looks at all candidates of the stream and says YES or NO to each. **`cut.py` refuses everything without a YES,** and the second it names as the pay-off must be in your cut. `0 may be cut`: take another stream at once, do not argue and do not edit `moments.json`. Normal is one YES in two or three streams, so scan more streams and cut less. Write the hook from the `story` line: it must say what really happens.

## Step 2: `choose` (Agent picks from `candidates.html` / `candidates.md`)
Read `candidates.html` / `candidates.md` and write `picks.json`:
```json
{
  "source": "https://www.youtube.com/watch?v=...",
  "work": "C:/engine_work\\clips_general\\clip_engine\\<id>",
  "picks": [
    {
      "id": "clip1_split",
      "candidate_id": "c04",
      "style": "split",
      "hook": "IT HAS A CHAINSAW",
      "stranger_reason": "A stranger immediately gets why a shotgun shooting spinning chainsaws sends the streamer screaming.",
      "seg": [[1003.9, 1007.4], [1017.95, 1024.7]],
      "thump": [1017.95],
      "shots": [[1003.9, "g"], [1018.0, "f"]],
      "min_dur": 10,
      "max_dur": 60
    }
  ]
}
```
- **The picture is measured since 24 December (`picture.py`), because all four clips of that day had to be thrown away: loud, but nothing happened on screen.** `find` keeps only moments where the game itself moves (middle value 15 or more) and draws a strip per candidate. **Open the strip (`LOOK AT` in `candidates.md`) of every moment you want to use** and write `action_t` and `payoff_t` from what you SEE there. If the joke is about a thing (an anchor, a door, a boss), that thing must be visible in the cut. `cut` measures again and refuses a dull cut: take another moment, never argue with the number. `WEAK STREAM` means: other stream.
- **`candidates.md` names the seconds in which the streamer's camera is hidden.** Leave them out of `seg`; `cut` refuses them. The face is centred in every shot by itself; `check` fails a clip with a face at the edge or no face where one belongs.
- **The example to learn from:** `assets/example_yes_last_boss_pick.json`. A bright blast at once, only the two best seconds of the fight, the kill at 5 s, his laugh in the same second, the whole sentence, out before the black screen: 15 s. Copy the way of cutting, not the hook or the game. **It is one type among several:** take the style from `style_book.py next`, never two clips of the same type in a row, and try a new type every week.
- **From the kill straight to the joy.** Nobody stands around after the win, and the streamer's face comes in when he reacts, not to fill time. Aim for 12 to 20 s; the win within the first half. A clip without a reaction or an ending is not a clip.
- **Never a cut-off word from the game or the stream** ("den Beast"). In split shots set `"panel_y": [0.08, 0.775]` in the pick: the part of the game picture, top to bottom, that the lower half shows. In the `split` style, `"panel_y": [0.03, 0.965]` shows a wider picture, so a big banner like "GREAT ENEMY FELLED" stays whole.
- Any pick without `stranger_reason`, `action_t` (the second where something happens on screen), and `payoff_t` (the second of the payoff) is rejected by `cut.py`. No picture change in 3 s, or no payoff: do not cut it at all.
- For "Meet the game" clips (20-25 s): open with the strongest 2 s of play first (fight, big creature/place), then one fact on screen per shot with its picture, finished character once large, and >= 60% of the time showing play.
- **Hook rule (required):** Never put a game or character name in a hook unless everybody knows it (e.g., use `"He thinks this boss is from a different show"`, NOT `"He thinks V2 is from Indie Cross"`).
- **Start fast:** The first spoken word or the visual payoff promised by the hook must arrive within **2 seconds**; cut any idle wait before it, and end ~1 s after the biggest reaction.
- **No dead band & fixed caption height:** Keep captions at one locked vertical height for the whole clip. In face shots, keep the chin above the caption line over full height or live sharp game underneath — never a dark blurred empty strip.
- **Exact captions:** Never swap a spoken word for a nicer one; mask swears (`f***` / `[BLEEP]`) or cut the line cleanly.
- **Film pacing:** No single shot longer than ~3 s without a cut; keep gameplay on screen for at least 40 % of the clip and show what happened before the reaction.
- **Bright & clean frame:** Open on the brightest strong second (`luma >= 45`), never put dark doorway cuts in frames 1-3, avoid caption-over-title overlaps, cut BEFORE end-of-fight death/menu screens (`U ARE DEAD`, `[RESTART]`), and keep HUD/QTE bars clear of frame edges.
- **No filler or repeats:** Trim long silent gaps (> 1.5 s without speech or payoff), end right after the strongest line or reaction rather than repeating the same punchline, and rotate streamers across batches so every batch doesn't show one creator.
- Reconcile any `[DISAGREE]` caption words inside `"words"` if YouTube's transcript caught a name/term Whisper missed.

## Step 3: `cut` (Fetch needed seconds + render vertical clip)
```powershell
python clips_general/clip_engine/cut.py path\to\picks.json --out-dir clips_general/clip_engine_tests
```
- Fetches ONLY the segment seconds (`ffmpeg -ss X -i URL -t N -an`), trims dark opening frames, auto-bleeps & masks swear words, applies dynamic `split` / `meme` / `film` / `spotlight` (top-right PiP) framing, masters `-14 LUFS`, and outputs `<id>.mp4`, `<id>.srt`, `<id>_sheet.jpg`, `<id>_meta.json`.

## Step 4: `check` (Shared check + 5 automated clip_engine checks)
```powershell
python clips_general/clip_engine/check.py clips_general/clip_engine_tests --min-dur 10 --max-dur 60
```
Verifies `shared/quality_check.py --campaign-clip` (`PASS`), `bright_first_frame`, `duration_in_rule`, `no_caption_over_face` (YuNet), `no_profanity_audible` (fresh transcription of finished MP4 audio), and `no_clipped_edge_text`. Inspect `<id>_sheet.jpg` + first second and record the 8 rubric scores (`>= 4`) before any publishing. Delete `C:/engine_work\clips_general\clip_engine\` footage afterwards.

## Voice and mouth
The first God of War clips had the voice 3 and 12 seconds off. The sound file had no time index, so jumping in it was a guess.
- `find` and `cut` now repair such a file by themselves (`indexed_audio`). Never seek in a raw sound file.
- `cut` compares each piece with the picture's own sound and writes `sync` in the meta file. `check` fails above 0.08 s, or when it was not measured.
- A file named `wrong_times_candidates.json` means: those times are wrong. Run `find` again for that stream.

## New styles: they must change with time
the user likes `split`, `meme`, `film` and `spotlight`, and wants new ones as time goes by.
1. **Before choosing styles:** `python clips_general/clip_engine/style_book.py next 4` and use what it says. If the moment really needs another style, take it, but never the same style twice in a row.
2. **After a clip is approved or published:** `style_book.py used CLIP_ID STYLE`. After 48 hours again with `--views N`.
3. **When it prints NEW STYLE DUE:** look at what works now in clips with many views (`trend_radar.py`, the campaign boards). Take the idea, never the design. A new style changes at least three of these: layout, how captions move, rhythm of the cuts, how the hook appears, sound. Another colour or font alone is not a new style.
4. Write it as a plan for `free_edit.py` (no new code needed), make one clip, run every check, then `style_book.py add NAME "what is new"`. **Its first clip always goes to the user** through "Approve Videos", also when the channel uploads by itself.
5. **When it prints Tired:** `style_book.py rest NAME "why"`. Keep 4 to 6 active.


## Real edits: PAUSED, the user rejected the first one (2026-12-24)
When the footage has many strong hits and little worth saying, or edits are in demand: `edit_mode/HOWTO.md`. The music leads, every hit lands on a beat.

**What the engine does by itself since 26 December:**
- **Game framing:** the game picture follows faces and action (`framing.py`), in every layout, and jumps only where the game itself cuts. Leave `game_cx`, `seg_cx` and `panel_y` out of a pick. A `game_cx` that cuts the action off is ignored and the log says so. Only for a split-screen game (two players side by side): `game_cx` plus `"framing": "by hand"`.
- **Silence:** talking starts within 1.0 s and no pause is longer than 1.7 s. One pause up to 3.5 s is fine if the big action (`action_t` to `payoff_t`) is in it. `cut.py` refuses the pick before it downloads anything and names the seconds: leave them out of `seg`. Give all words of the seconds you cut.
- **Captions:** Windows reads the game's own words in the picture, and the captions of the whole clip go to the height that covers the fewest. If the log still shows `covered_now` above 3, use another layout for that second.
- **Cut-off words:** Windows reads the game picture before the render. If the left or right edge cuts through a word ("GREAT ENEMY FELLE"), `cut.py` stops after about 20 s and names the word and the second. Change only those seconds. Hair, armour or a bright thing at the edge is no fault any more: never zoom in or move the picture because of them.
- **Free-reuse streams:** the text names the licence, `publish_pack.py` asks for it. The first comment is written by itself once the video is public.

**Slow or dead downloads:** the engine asks YouTube for another server by itself, up to 6 times (`[net]` lines in the log). If one step shows no new line for 10 minutes, end it, start it again, and take another stream if it hangs twice. Never wait an hour on one download.

**The streamer only once:** if his camera lies inside the game picture, `cut.py` moves or shrinks the game picture by itself, and the check `streamer_only_once` fails a clip that shows him twice. In a split-screen game (two players side by side) set `game_cx` to the middle of the half where the joke happens: about 480 for the left player, 1440 for the right one.
**The payoff must be visible:** the thing the last line talks about ("Why did I get squished?") has to be seen, bright enough, and then his face. If the stream never shows it, take another moment.

**More framing (25 December, `film`):** `seg_panel_y` = one `[top, bottom]` per segment for the lower half; `[0.30, 0.72]` with `game_cx` 960 makes a banner such as "YOU DIED" big and readable. Shot `"c"` = his face over the full height. `cap_y` moves the captions of the whole clip. `"banner": [[from, to, 0.42, 0.60]]` makes dark red words of the game ("YOU DIED") glow between those two seconds; use it every time such a banner is the joke. `hook_s` keeps the hook longer (3.0). `game_zoom` 1.12 moves a health bar out from under the captions.
**The hook must be true.** Read his face and his next sentences first. "He celebrated too early" was invented: he knew he had died and was happy because he had nearly won. If two repairs still end in FIX, the hook or the story is usually wrong, not the framing: tell what really happens, or drop the clip. Never hand the user a clip whose last review says FIX.
