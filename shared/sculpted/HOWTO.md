# Sculpted films: how to make one

Our own people, places and light, calculated in Blender. **No picture AI, ever**. Twelve styles and every style you teach it.

**Any agent can do all of this:** everything is a command or a Python file you change. A new style from somebody's pictures: `NEW_STYLE.md`. Nothing is refused as impossible: check, make a real try, show what came out.

## The way (all from the engine folder)
1. `python shared/sculpted/make.py styles` tells what makes each style itself. `new STYLE FOLDER` (FOLDER = `my_videos/<name>`) copies a finished little film of that style: `scene.py`, `sound_scene.json`, `style.json`.
2. **Every style is its own world.** Read the first lines of its `scene.py`: what makes it, which story. Keep what makes it, invent new people, a new place and a new story that NEEDS this style. Never one story in several styles.
3. `cast FOLDER`: design the people first, big, from three sides. Take them from `crowd.py` (19 people) or copy one and change numbers. Side view: the nose grows out of the face, the ear sits behind the jaw.
4. Change `sound_scene.json` (who says what, feeling, `"language": "hi"` for Hindi) -> `sound FOLDER`. Read what it says about sentences it could not hear clearly. It also says SOUND NOT FINISHED when the film has no place or nothing is heard happening for five seconds: `"place"` and `"cues"`, all names: `python paper_theatre/sound/places.py`. Two to five sounds in ten seconds, each for something one sees.
5. Change `scene.py`: `build()` = people, place, light; `pose(t, V, who)` = what they do at second t; `shots(V)` = where the camera stands.
5b. After the stills: `python shared/improve.py before FOLDER`: a stranger lays them beside our best pictures of this style. `film` waits for READY (or three rounds).
6. `check FOLDER` (about a minute) until "nothing wrong found" **and "acting: good"**. "nobody_acts" means: they only stand and talk. Then change the scene, not the check: somebody takes the cup, pulls the hand back, turns away, slams the counter, and the hand really holds the thing. The film costs half an hour, this costs a minute. Then `stills FOLDER` and LOOK at the sheet: the words of the film are on it. Enlarge one face and one hand. `"caption": .86` in `style.json` puts the words above when the star is below.
7. **`proof FOLDER`: samples in full quality before the film,** one for every 12 seconds, never fewer than four (2 minutes = 10): first, last, the rest out of the middle. It measures corners on round shapes, black and empty places and stillness, then a stranger judges them mixed with the reference. It must say PASSED, otherwise `film` does not start; after five honest rounds it starts, and you say openly what is still weak. **It says DROPPED? Leave that version and build a new one.** A weak version is not patched, and never rendered because it is there already.
8. `film FOLDER 720` = quick test. `film FOLDER` = the real one. If it stops, start the same command again: it goes on.

Stop after five rounds of repairs and show what you have, with the weakest point named.

## New people, places, things
- **People** (`people.py` face, `bodies.py` body, `crowd.py` finished ones): ONE big shape (long, round, square), ONE thing on the head, ONE strong colour that nobody else in the scene has, brows that say the character. You must know everybody by the shadow alone. Hats: crown cap wool officer captain chef straw beret. Hair: short spikes bob bun curls swept wild bald.
- **A hand that lies on something** (table, counter, book, knee): `bodies.rest(person, "L"/"R", x, y, top)`, top = the height of the surface. It lies flat, touches, never goes through. Only hands in the air and at things use `reach`. The check says "hand R is stuck ... deep" and "is in front of the mouth": repair it, or mark what is meant (`thing["may_touch"] = 1`, `person["drinks"] = 1`).
- `bodies.reach(person, "L"/"R", place)`: L and R as YOU see them when the person looks at the camera. `out=.12` keeps the elbow at the body. `fingers(person, side, [thumb, index, middle, ring, little], spread)`: 0 = straight, 1 = bent.
- `stage.act(...)`: feeling, look, blinking, talking. `show=.6` in pictures with two people: the face stays open to the audience, the eyes go to the other one.
- **Sizes:** a person is 1 high, the middle of the head at z 1.0, a counter at z .566, hands on it at about .60.
- **Light:** `moods.py` (eight moods, things in the air), `shop.evening()`, `sets.studio()`. **Materials:** `stuff.py`; `S.MAKE["all"] = "felt"` makes everybody of another material. Look at `examples/blocks.jpg`.
- **Drawn looks** (`draw.py`, `"look"` in `style.json`): comic paper pencil ink riso water chalk pixel. Look at `examples/looks.jpg`. **chalk is not ready:** the user finds it too grainy and unclear; make it calmer (`draw.chalk`, compare with real chalk drawings) and show him before anybody uses it. Patterns must be big: `B.CHECK.update(size=.056, thread=.080)`.
- **Places:** `shop.py` (little house, shelves, awning, lamp, skyline), `place.py` (street, houses, stones, water, signs, `lathe` `block` `tube` `sheet` for anything), `sets.py` (curtain, table from above, exploded thing, written paper, glass card with bars or curve, room from above, torn paper, mist). `icons.py`: cut-paper things. `clay.py`: any round shape.
- **Look here before you build a thing yourself.** Steam, smoke, breath: `sets.mist(name, ...)` and in `pose()` `sets.drift(name, t)` (example 24), never white balls. Pots, cups, lamps, stools, books, planks, plaster, cobbles, scanned and real: `assets.thing("brass_goblets")`, `assets.surface("worn_planks")`; the names are the folders in `polyhaven`. A hand that takes something: example 1 or 24. `grep -n "^def " shared/sculpted/*.py` shows every part in one look.
- What you need often and is not there becomes a function in the right file.

## How we got close to the reference (do the same with every new scene)
Put your still **beside** the reference, both the same height, and name three things that are weaker. Repair those three, draw again. After that enlarge mouth, hands, words. What made the big difference, in this order:
1. **Light:** one warm lamp that really glows (`halo`), a cold violet evening behind it, dark room in the middle. Never even light from everywhere.
2. **Things with a past:** worn paint, flaking wall, tiles, rafters, full shelves. An empty clean wall looks like a toy.
3. **Cloth you can feel:** woven check, fringes, dark collar.
4. **Big hands, big brows, small smile.** Hands 1.24 times (`HAND`), brows heavy.
5. **The picture is full:** heads reach the upper third, the frame cuts through roof and counter.

## What went wrong on the first day (look for exactly this)
| Fault | Rule |
|---|---|
| Fingers grown together into one block | model them fanned out; `fingers()` closes the fan |
| Thumb on the outside | the build stops by itself now; palm down = thumbs inside |
| Skin hanging in the open mouth | cut out in `_open_mouth`; teeth and tongue must be seen when it opens |
| Arm folded up like a wing | the hand's place is too near: move it 10 cm away or `out=.12` |
| Face in profile, pupil gone | turn the body 15 degrees, `show=.6` |
| Brown on brown, nothing stands out | dark calm background, warm light on faces, one cold colour beside it (blue posts) |
| Pink plastic skin | matte golden skin with fine grain (`stuff.skin`) |
| Weak look | big dark eyebrows (`brow` 1.3 to 1.8) that turn with the feeling |
| One face soft | `blur` 1.7 or more when two faces count |
| Text under a line, sign cut off | look at every word on the sheet |
| Hindi letters not joined in captions | `ass=...:shaping=complex`, never the `subtitles` filter; read the caption on a real picture |
| Ragged corner of the mouth | the edge of the lips is smoothed in `_open_mouth`; look at it enlarged with the mouth open |
| Words sink into their board | `check` measures it and says it; `deep=` in `sign()` |
| Paper edges as dashes | an edge is drawn whole or not at all (`draw.paper`) |
| Pencil picture grey and dirty | in the dark the hatching speaks, not the scratches of the wood; the drawing ends before the page does |
| Room from above: empty street below | the thing in front stands nearer and bigger, the cards point to the people |
| Blender stops in the middle | too many programs at once: `make.py` tries again by itself, nothing else may render |
| A black hole in the picture | first ask what is missing there (a wall that ends too early), then the light |
| Two people look past the thing the film is about | in 3 and 6 both look at the thing, one glances up only while talking |
| Black metal in a dark room | `area(..., shine=True)` |
| Nose like a stuck-on ball | it needs a bridge that starts between the brows; judge it from the SIDE in `cast` |
| Beard like a bib, hair like a helmet | strands in front, the edge broken up, skin visible at the temple |
| All twelve styles looked like one film | one story had been poured into all of them: every style has its own file, people, place and story |
| Black spots on paper icons | a thin part lay inside the one below: `icons.part()` puts every part in front of the last one |
| Words cover the star | captions are on the stills now: look, then `"caption"` in `style.json` |
| Person cut off at chest height behind a table with nothing below | the camera must not see under the edge |
| Fog and glow in a drawn look | ink, pencil and print do not know them: leave them out |
| Round thing looks like a cut stone | too few faces: `proof` finds it without rendering; a thing that shall look cut gets `thing["corners_ok"] = 1` |
| "Same family" measured, still weak beside the reference | numbers see colour and light only: `proof`, and `NEW_STYLE.md`, "When it shall look REAL" |
| Porcelain or ice looks like rubber | it needs lamps it can mirror; `stuff` switches that on by itself, another lamp behind the camera helps |


A new fault becomes a line here and, if it can be measured, a check in `stage.seen()`.
