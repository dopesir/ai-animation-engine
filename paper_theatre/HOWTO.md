# Paper theatre, flat comic, "you are ...", table from above (styles 1, 4, 5, 6)

Everything is drawn as SVG by code, filmed by Edge, and moves with the sound. All commands from the engine folder; `W` = your folder, for example `my_videos/NAME`.

| Step | Command | Good when |
|---|---|---|
| 1 Lines | `python shared/story_test.py LINES.txt` | CLEAR, and the stranger retells YOUR story |
| 2 Sound | copy `examples/first_scene/` to `W`, change `sound_scene.json`, then `python paper_theatre/episode.py sound W/sound_scene.json W/snd` | 100% heard |
| 3 Plan | `python shared/shot_plan.py W/NAME_plan.json` | DRAW IT |
| 4 Pictures | `python paper_theatre/episode.py stills W/scene.html W/snd W/stills.jpg 0.5,1.8,3` | you like every single one |
| 5 Film | `python paper_theatre/render_scene.py W/scene.html W/snd W/NAME.mp4` | DONE |
| 6 Check | `python paper_theatre/episode.py finish W/NAME.mp4 W/snd` | PASSED |
| 7 Other eyes | `python shared/fresh_review.py W/NAME.mp4 --script W/snd/script.txt` | PASS |

`episode.py sound` takes the names of people who only listen at the end, then their faces live too. Only some pictures again: `render_scene.py ... 90-140` (picture = second x 30).

**Voices.** `voices` mixes two or more Kokoro voices per person, that is a new person nobody else has. `text` is what stands in the caption, `say` only how it is spoken. `gap` = silence before the line, `speed` = pace, `hot` = the coloured word. Sounds in `cues` hang on words: `"on": "2.start"` or `"1.letter"`; all names: `python sound/places.py`, also the places (`"place": "market"`). Voices with real feeling: `sound/act.py` (optional, its first lines say what it needs).

## How `scene.html` is built (look at `examples/first_scene/scene.html` beside this)
- Empty `<script id="kit-js">` lines are filled by the tools: any `NAME.js` next to your scene or in this folder works the same way (`kit`, `stage`, `ours`, `places`, `scene_tools`, `moves`, `flat`).
- `initTimeline(data)` makes the table `T`: the second of every action, **always taken from a word,** never typed as a number. New voices then move everything by themselves.
- `renderFrame(f)` draws picture f. The same picture number always gives the same picture: no `Math.random()`, no clock.
- `keys(t, [[second, value, easing], ...])` moves anything. `faceLife`, `pickMouth`, `blinkAmount` (in `scene_tools.js`) make faces live from the voice. `metricsFor` gives the check the same numbers the figure is drawn with; never type them by hand.
- Positions are rounded with `r1`, sizes with `r3`, otherwise feet float.

## People (`kit.js`, `ours.js`)
1. Every person needs an outline nobody else has: hair or hat, collar, coat, one thing that belongs to them. Their shadow alone must say who it is.
2. New person: copy one, new colours, new hair, new clothes. Use `card()`, `curve()`, `eye()`, `earPiece()`, `brow()`, `mouth()`, `arm()`. Heads turn from -1 to 1.
3. `python paper_theatre/check_heads.py --sheet heads.jpg` must say PASS, then look at the sheet yourself: ears, eyes, hair from every side.
4. **Things are held, never glued in front of a hand:** `armR: { el, wr, hand: 'grip', item: heldGlass({ fill: .7 }), itemRot: -6, flip: -1 }`. Any drawing can be the `item`; its 0,0 is where it is held.

## Acting
- **Every sentence has one real action that shows its words.** Write it beside the sentence before you draw. No action found? Change the sentence.
- One thought, one pose, held with a little breathing. Eyes first, then head, body, hand last. Two movements per line, on two words, or the check says "stiff".
- **The camera stands still while somebody speaks** and changes with every action. No picture longer than about 2 s.
- The one who listens reacts a moment later. Not everybody in the same pose.
- **The secret plays as a shadow** (`truth()`): the person says one thing, the shadow does another. It needs a big bright place behind, and it is drawn from the side, large enough for a phone.
- What falls or pours keeps falling for the whole shot. Every action has its sound.
- At most 1.2 s after the last word.

## Places (`places.js`, `stage.js`): six things, or the picture looks empty
1. Three depths: something dark and near at the edge, the people, something far.
2. A light with a reason: candle, window, moon. Bright where the face is.
3. One big quiet area for the face or the shadow.
4. Things that tell the story without a word.
5. Something that always moves a little: flame, rain, waves.
6. Something that belongs only here. No bare wall over more than a quarter of the picture.
`par` moves layers at different speeds with the camera; `Follow` (end of `kit.js`) lets hair, cloth and tails swing after the body.

## First picture and story
- The first picture is the strangest moment of the story, as big as the screen.
- After 5 seconds a stranger can say: who, what is wrong, what could happen. One line, one new fact, and the picture shows it in the same second.
- When somebody is spoken about, show that person. All story rules: `guides/STORY.md`.

## Flat comic, "You are ..." and the table from above (`flat.js`, 27 December): for jokes, memes, riddles, small stories
Look first: `examples/flat_parts/sheet.jpg` (every part once; its code: `scene.html` beside it). A scene that speaks and acts: `examples/flat_scene/scene.html`. The steps stay the same, step 1 with `--comedy` for a joke.
- **A person:** `F.man(x, y, size, 'boxman', {mood, look, lean, tilt, armL, armR, open, blink, hold})`. Moods: calm, happy, sly, shock, angry, sad, doubt, deadpan, proud. New people: a new line in `CAST` (skin, clothes, hair, hat, glasses, belly). The four are examples; every story gets its own.
- **Acting:** `F.go(time, [[0, pose], [1.2, pose], ...])` moves from pose to pose. Two poses per sentence, or the check says "stiff". `F.squash` when somebody lands or gets a shock.
- **The joke:** pose `deadpan` and nothing moves for half a second, then `F.punch` (camera jumps closer) and `shock` within 0.14 s.
- **Mouth:** `open: F.talk(TL, who, f)`, and give `F.data(...)` back for the check, with the same numbers as `F.man`.
- **Words:** `F.strip('AN *EMPTY* BOX')`, at most 3 words, one red. `F.bill` writes a sum line by line, `F.tag` is a price.
- **You:** `F.depth([{z: 0, svg: far}, {z: .4, svg: person}, {z: 1, svg: F.ownHands(...)}], t, {walk})`. Near things move more than far ones; that is the whole trick.
- **From above:** everything lies in `F.lift(thing, x, y, height)`; the shadow shows how high it is held. `F.topArm(from, to, person)`: the sleeve tells who it is, thumbs are right by themselves. The camera never moves; the hands bring the change. `F.half` puts two places into one picture.
- One thing moves in each picture, everything else rests. A new picture every 2 to 4 seconds.
- Not good yet: walking to the side (use two poses and a cut), turning the head sideways.
