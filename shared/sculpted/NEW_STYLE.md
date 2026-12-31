# A new style from a few pictures

You get one to six pictures (or a whole film: give the FILE to `learn`, it finds every world in it) and make films that look like the same family. **No picture AI, ever.** You measure, you look, you build it with our functions, you compare, you repair. Proven on 29 December: one picture of a neon street became the style `neon_night` (`examples/neon_night.py`, card `examples/neon_night.md`, open both next to this guide).

**Take:** light, material, shape, camera, craft. **Never take:** their people, names, logos, places, words, story. Ours are always new.

## "Impossible" is not an answer
Every style somebody hands over is tried, by you, with this engine. Nobody else does it for you.
1. **Check:** open the pictures big, `learn`, fill in the card, split the look into parts (material, light, shape, camera, movement).
2. For every part say: we have it / a function we can bend / missing. **Missing means: write it.** Look first in `stuff.py`, `moods.py`, `draw.py`, `sets.py`: almost every new thing is a mixture of two old ones. Then the Blender manual, then how other people do it (read, understand, write our own; no code without a licence, no picture AI).
3. **Make a real try:** the whole picture, not one ball on a table. Three rounds of `beside` at least, each time the three weakest things.
4. **Show it**, also when it is not there yet: `beside.jpg`, what is matched, what is not, what you would try next. the user decides, not you.
A try that failed is written down in the card under "Not matched", so that the next one starts there.

## One style, one day (31 December 2026)
A face was worked on for two days and everything else stood still. Therefore every style goes through `shared/loop.py`, and it has **24 hours**.
1. **Will it fit into a day?** Split the look into parts (step 1 and 2 above) and count what is really missing. Nothing or one thing: yes. Two: only if both are simple shapes or light. Three and more, or one of these: a face very close, fur, living things in the microscope, cloth that moves, two bodies that touch: **no.** Then take the ONE part it lives on and make that alone, today. Tomorrow the style is a day smaller.
2. `loop.py start FOLDER "what it shall become" --missing "part; part"`.
3. **The loop:** draw, look, judge, compare, then `loop.py next FOLDER`. It counts for you and says one of four things: go on from the best version; take another way (two tries without a gain); ask outside (four); stop (six, or the day is over). You go round by yourself, nobody has to push you.
4. **The person says something?** `loop.py said FOLDER "their words"`, at once. It stands above every judge until you have done it and shown it.
5. **Passed:** `loop.py done FOLDER "what the engine can do now"`, show it, and after the yes `make.py keep`. **Not passed:** it RESTS. `PARKED.md` holds how far it came, what helped, what did not. It is not built in, nobody polishes it, until the person wants it again. That is no shame and you say it plainly.
6. The AI plan has little limit left? Do not begin a style. Do something small, or wait for the refill.

## What a style IS
A style is not a colour filter. It is five decisions that never change inside one film:
1. **What is the world made of** (clay, cut paper, felt, ink lines, lacquer).
2. **Which lamp leads**, and which cold or warm colour stands against it.
3. **Where the camera stands** and how it moves.
4. **What the star is** and how much of the picture it takes.
5. **Which craft marks prove it was made by hand** (fibres, fingerprints, brush, printed dots, jerky 12 pictures a second).

Two styles that share four of these are the same style. That is why every style has its own people, its own place and its own story: **never pour one story into all styles.**

## The way
| | Do | Done when |
|---|---|---|
| 0 | **Is it a film? Look at ALL of it.** `make.py learn FOLDER FILM.mp4`, then `whole.jpg`, then fill in `WORLDS.md`: every moment, its star, how one flows into the next, where it rushes and where it holds its breath. Learned on 30 December: six pictures from the first 12 of 60 seconds, and for two days only red blood cells were made better, the star of no scene | no empty `->` in `WORLDS.md` |
| 1 | `make.py learn FOLDER PICTURE ...` measures light, colours, lines, texture and starts from our nearest style | `STYLE_CARD.md` is there |
| 2 | Open every picture big. Fill in the eleven `->` lines of the card. Only what you SEE, one line each | no empty `->`; line 11 names the three things without which it would not be this style |
| 3 | Is our nearest style also nearest in KIND (people? things? drawn?)? If not: `make.py new STYLE FOLDER`, the card stays | |
| 4 | Invent: who, where, four short sentences, one surprise at the end that you SEE. It must need this style | somebody understands it without sound |
| 5 | `scene.py`: write the card's line 11 into the docstring first. Then build in this order: camera and big shapes, light, star, people, second layer, small things | after each step one still |
| 5a | **ONE picture first.** Build only what the film shows at one second, then `make.py proof FOLDER one 1.0`: full quality, measured, judged blind beside the reference. Repair the worst thing, again. Learned on 29 December: three versions with six places each were dropped for faults that all showed in the first picture | "PASSED". Two tries that bring nothing: make the weakest thing in another way, not with other numbers. Then the other places out of the same materials, lamps and crowds; `proof` does not start before |
| 5a+ | **Ask the master, not only the judge.** The blind judge gives the mark, `python shared/master_judge.py FOLDER` shows the way: what must stay, the right mistakes with the biggest first, the cause, what to do. Ask both at the same time. **Then change ONE thing (what stands under DO FIRST) and what hangs on it,** nothing else; big things (feeling, shape, light) before skin, skin before hair. On 30 December ten changes at once made lips and skin better, brows and colour worse, and the mark stayed | the next try is better in exactly that point, and nothing good was lost |
| 5b | **Every star alone.** What the eye goes to in each world and what we cannot build yet gets its own small folder with its own reference pictures, and passes `proof FOLDER one` alone. The background made well and the star made badly is a bad film. Before each one write down what can go wrong with it, one line each, and test exactly that first, small and quick | every star "PASSED" |
| 5c | `make.py flow FOLDER`: a tiny moving preview of the whole film. Does every sentence HAPPEN in the picture, without sound? Does it move at least half as much as the reference? A film passed four beautiful stills and was then "plain still cuts": it moved 3, the reel 23 | PASSED. `film` does not start without it |
| 6 | `make.py cast FOLDER` for the people, `sound`, `stills` | "nothing wrong found" |
| 7 | `make.py beside FOLDER`: both side by side, the distance, what differs most and where to change it. LOOK, name the **three weakest things**, repair only those, again | distance under .5 (colour and light only! On 29 December the reference pictures were up to 1.24 apart from each other and a much weaker film got .33) AND your eye says the same family; at most 5 rounds, then show it |
| 8 | `make.py proof FOLDER`: **samples in full quality before the whole film**: one for every 12 seconds, never fewer than four (2 minutes = 10): the first picture, the last, the rest out of the middle. The program picks the seconds. Shapes and fullness are measured, then a stranger judges your samples mixed with the reference, without knowing which is which | PASSED. `film` does not start without it. Not passed: repair the named things in the WHOLE film, then again. **DROPPED: leave this version at once.** Do not polish or render it; build `scene.py` new with what the points taught you |
| 9 | Show the user `beside.jpg`. Yes: `make.py keep FOLDER NAME`; now it is a style like the others | `make.py styles` lists it |

**Squint test** (the tiny grey pictures at the bottom of `beside.jpg`): do you see at once who or what it is about? If not, repair light and dark first. No detail saves a picture that fails here.

## From the card to the functions
| Line of the card | Where it lives |
|---|---|
| Kind | people: `bodies.person`, `crowd.py` (19 ready). Only things: `icons.icon`, `CAST = {}`. Your own hands: example 5. Hands only: example 6 |
| Material of everybody | first line of `scene.py`: `import stuff as S; S.MAKE["all"] = "felt"` (clay, felt, porcelain, carved, plastic) |
| Material of things | `S.painted_wood paper cardboard stone ice felt porcelain carved plain(metal=1)` |
| Drawn or printed | `"look"` in `style.json`: comic, paper, pencil, ink, riso (three printing inks), water (watercolour), chalk, pixel. See `examples/looks.jpg`. Drawn looks want big shapes and no small patterns |
| Shape | round: `L.lathe`, `Clay().ball/limb`. Straight: `L.block`. Flat cut: `X._plate`, `X.torn`, `H.curve2d`. Bent: `L.tube` |
| Light | `moods.light("day golden moon candle neon snow underwater horror")`, `shop.evening()`, `sets.studio()`. See `examples/blocks.jpg`. More: `H.halo` (glow), `H.backlight` (edge), `L.area` (one lamp) |
| Colours | the measured colours of the card, as the paints of the BIG things. One strong colour belongs to the star alone |
| Camera | `shots(V)`: lens 28-40 = close and wild, 50-70 = normal, 85+ = calm and flat; `sets.camera_iso` = no perspective; `blur` 1.7-3 |
| Layers | three: something dark and cut off in front, the star, something pale far behind (`shop.skyline`, `sets.mist`) |
| In the air | `moods.falling("snow rain leaves sparks bubbles dust")` in `build()`, `moods.fall(t)` in `pose()` |
| Movement | `pose(t, V, who)`: `mix()` for things, `act()` for people. Always something that moves on the word that matters |

What is missing gets a new function in the right file (`place`, `sets`, `shop`, `stuff`, `moods`), with one line that says what it is. Then the next style has it too.

## Recipes for moods
- **Night** is contrast, not darkness. Dark houses, a bright face, many small warm windows, a cold edge on hair and shoulder. Lamps you can see lead; hidden ones only help. A wet road doubles every lamp.
- **Horror:** one hard bulb from above, eyes stay readable, sick green against skin, slow camera, much empty dark on ONE side.
- **Underwater:** light only from above, far things pale and blue-green, everything sways, bubbles.
- **Desert, golden hour:** low sun behind the people, long shadows, sky paler than the sand, dust.
- **Snow:** soft light from everywhere, so the star needs the one warm window; shadows blue.
- **Paper world:** no shine anywhere, a light edge toward the lamp and a dark one away from it, no two sheets of exactly the same tone, the ground paler than what stands on it.
- **Metal and glass** need something bright to mirror: `area(..., shine=True)` behind the camera.
- **Shadows have a colour**, taken from the sky, never grey.

## When it shall look REAL (filmed, medical, microscope, nature)
Learned on 29 December from a journey through a blood vessel that was measured as "the same family" and was still clearly weaker than its reference. In this order:
1. **Full before fine.** Count the things in one reference picture: near, middle, far. Yours needs as many. One shape, many times: the same mesh, 80 to 300 objects, each turned and sized a little differently; big soft dark ones cut off right at the lens, sharp ones in the middle, tiny ones in the haze. A black or plain background is a fault, not a mood.
2. **Every surface has three sizes of structure:** the shape itself, soft dents and folds, and a very fine bump (`Noise` into `Bump`, strength .05 to .2). And the shine changes across it (`Noise` into `Roughness`, for example .12 to .35). One even shine means plastic.
3. **Living things let light through.** `Subsurface Weight` .6 to 1, `Radius` red much further than green and blue (1, .25, .1), `Scale` about a fifth of the thickness, closed shapes only. Then put the lamp BEHIND them: the edges glow, the middle stays deep. A lamp from the front makes rubber.
4. **Glow is light in something, not a painted disc.** A lamp inside haze (`sets.mist`, or a thin `Volume Scatter`, anisotropy .6 to .8) with things in front of it that cut it up. A smooth round disc behind everything looks like a computer.
5. **Colours at three heights.** Read off the reference: the darkest, the middle, the lightest colour, and put your paints there. Warm yellow light on a dark wall turns brown or olive: make the wall redder, not the lamp yellower. Very strong light turns pale: for a rich glow lower the strength and make the colour stronger.
6. **Thin things end thin and grow out of something.** Arms, threads, roots: many (30 and more), different lengths, branching, thick and soft at the root. The same tube six times is wire.
7. **Sharp in ONE place.** `focus` on the star, `blur` 1.4 to 2.8, near and far soft. Round shapes: smooth and at least 48 parts around, or `proof` names them. Fine and wet things: `"samples": 192` in `style.json`; with too few the cleaning of the noise wipes the detail away.
8. **It moves like the real thing:** `"pps": 24` in `style.json` (12 is for puppets). Everything drifts at its own speed, near things pass faster, the camera never stops dead. Costs twice the time: therefore first the proof.
9. **Never paint a glow on the outline** (Layer Weight or Fresnel into Emission). Four versions looked like biscuits in an X-ray because of it. `living.py` has what works: wet material, deep lamp in haze, cells, threads. Use it for every living thing, also with other paints.
10. **Real shapes come from real data or from forces, never from noise** (`python shared/research.py find ...`, `guides/RESEARCHER.md`). Dents out of noise look forced. Look first for a scan with a free licence (Zenodo, OpenOrganelle, NIH 3D: note licence and maker in `sources/`), else let something push the shape (`cell_press.py`).
11. **A wet or shiny thing shows what stands in FRONT of it.** Nothing bright beside the lens = only the rims shine and the face stays dead. Put large bright sheets beside the lens, seen by reflections only (`visible_diffuse = False`, also transmission and volume), and let them travel with the camera. **Is there a wall, a tunnel, a room? Then check with a ray that no lamp stands outside it** (`scene.ray_cast` from the lamp to the star): on 29 December two front lamps shone at the back of a wall and nobody, no judge either, said why the picture was dead.
12. **See-through things carry their colour INSIDE, not on the skin.** Jelly, cells, fruit, wax, deep water: skin nearly white with `Transmission` 1 and roughness .2 to .35, the colour as `Volume Absorption` plus a little `Volume Scatter`. Then thin glows and thick is dark, by itself. Divide the density by the size of the thing, otherwise small things stay pale. A lamp behind them: `visible_glossy = False`, or it draws a thin bright line round everything. Fine grain (noise 30 to 40 as bump on the clear coat) breaks the reflection.
13. **Real pictures beside you.** For a real thing look at three real photographs or microscope films first and write down what surprises you. Science wrong is also ugly.

## Rules every style keeps
- One colour means one thing in the whole film.
- The idea is acted, not labelled. Words live on signs in the world; captions only for speech.
- The craft must be seen on a phone: make fibres, brush and stitches bigger than real.
- Wide, middle and close pictures take turns; no two shots with the same head size.
- Faces, hands, words inside the safe middle: 6 % free left and right, 13 % above, 22 % below.
- Something always moves, even when nobody speaks: blinking, steam, a sign in the wind.

## Before you show it
[ ] squint test  [ ] every face enlarged, front and side  [ ] every hand enlarged, five fingers, thumb inside  [ ] every word read  [ ] feet and things stand ON something  [ ] nothing floats, nothing cut off by accident  [ ] beside the reference: which of its five decisions is still missing? Write that honestly under "Not matched" in the card.
