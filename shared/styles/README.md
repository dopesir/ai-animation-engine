# Any story in any style

One tool: `python shared/any_style.py` (run it without words for all commands). `menu` shows all 34 styles with when to take which (`MENU.jpg` = the same as pictures), `pick crime map chase` names candidates for a story. Styles 1 to 9 are our own and have their own guide (the list says which).

## From an idea to a film
1. **Words first.** The story must be good before anything is drawn: `shared/story_test.py` (`--comedy` for a joke). Then choose the style that suits the story (`WHICH_STYLE.md`, five questions), never the other way round.
2. `any_style.py new NUMBER C:/engine_work/<name>` copies the style.
3. **Voice:** write the lines into `sound_scene.json` (the example in it shows every field; for real feeling take `act.py`, see the paper theatre HOWTO part 8), then `any_style.py sound FOLDER` (about 40 s).
4. **Plan:** `<name>_plan.json`, checked by `shared/shot_plan.py`.
5. **Draw:** `any_style.py parts FOLDER` lists the ready functions. Read `GUIDE.md` in the folder ("make another scene", "taste"). Replace the example's story completely. How to make it look professional: `CRAFT.md`.
6. `any_style.py stills FOLDER 0.5,1.8,3` after every change (10 s). Look at every picture before you make the film.
7. `any_style.py film FOLDER` (about 4 s per second of film), then `shared/quality_check.py` as it prints, then `shared/fresh_review.py`.

## Rules that hold in every style
- **Every moment hangs on a word:** `VOICE.at('nose')`, `VOICE.line(1).start`. A new voice then needs no new timing. An error "nobody says ..." means the word is not in your lines.
- **Same second, same picture.** No `Math.random()`, no clock, nothing that remembers the picture before. Four browsers draw at the same time.
- **Who speaks in the picture is drawn with** `actor()` (style 11), `speak()` (style 22) or `ACT.three()` (other 3D styles; `common/act.js` shows how, style 24 has `setMouth`). Then mouth, blinking and check data are right by themselves.
- **The camera stands still while somebody speaks.** It may move in the first half second of a shot and in shots without speech.
- **Feet stand.** Breathing is `squash` (from the feet up), never `y`. Give `walking: true` while somebody walks.
- **A hand that touches something is calculated** from the place of the thing (see the nose in `examples/11_cake/shots.js`), not guessed. Who touches is drawn after who is touched.
- **Nothing of the examples goes out:** not their sentences, not their story, not their signs. They belong to the makers of the templates. Games: no names, no logos, no known figures, no known sounds.
- A style without figures (map, graph, planets): `"no_people": "only a narrator, no figure in the picture"` in `style.json`.

## How ready is each style
- **Whole stories with people who speak:** 1, 2, 4, 11, 22, 33, 34. Tested with speech and passed the mouth check.
- **Whole stories, people need `ACT.three` first:** 21, 23, 24. Not yet tested with speech.
- **Toolbox, narrator only:** 10, 16, 35 (swords act), 36 (a brush paints any picture we own), 37 (watercolour: hands, letter, boat, river). **One small example, you draw your own things in the same look:** 12 to 15, 17 to 20, 25 to 32.
- 25 to 32 are wide (1920x1080). For a tall Short the arrangement must be drawn new.
- **Mixing:** `any_style.py mix`: a guest shot of another style, a material over everything (oil, watercolour, woodblock ...), or a print that opens into the real picture. At most two styles in one Short, and one must clearly lead.
- **Making a style better:** `any_style.py better NUMBER`: one change, old and new side by side, kept only if two blind judges prefer the new one. What was tried stands in `progress.json`.

`examples/11_cake` and `examples/22_cake`: the same three lines in two styles, to see what stays (words, timing) and what changes (drawing). `examples/34_night_ride`: one cat through five worlds of the ink book. To try one: `new`, copy the example's files over it, `sound`, `film`.

## Something is broken
`any_style.py test` opens all of them (about 60 s). "THE SCENE HAS A FAULT" names the first error of the page. "file missing" = a font or part that is not in `common/`.

## A new style
Copy a folder, give it the next free number in `styles.json`, make sure the page has `window.__renderAtTime = t => ...` that draws second t. Then every command works. Ideas for styles: AGENTS.md part 5.

## Licences
10 to 24: Artem Novitckii, MIT. 26: drawn-by-code by illodev, MIT. 33: our own. 34 to 37: ChetasLua, MIT. three.js: MIT. 25: Lottie player, MIT-style. Texts in `licences/`. 31 and 32 are built on code of Lemo-Opuscar by Lemomo (LemoLab), code MIT; a video made with them names it in its text: "Style based on Lemo-Opuscar by Lemomo (LemoLab)".
