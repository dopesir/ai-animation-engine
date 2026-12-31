# The doll's house: real 3D rooms (styles 2 and 3, Blender)

Two figures (Walter, small and round, and Slick, tall with the quiff), a cosy room, 43 body movements, hands that hold, faces that speak.

## The way
All commands from the engine folder.
1. `python room_3d/run.py new my_videos/NAME` copies a small whole scene: two people, three sentences, one card, four cameras. It passes every check.
2. Write your words into `sound_scene.json`, then `run.py sound FOLDER`. Listen: 100 % heard?
3. Write `plan.json` (times from `snd/timeline.json`), until `python shared/shot_plan.py FOLDER/plan.json` says DRAW IT.
4. Change the part SCENE in the `.py`. Every moment hangs on a word: `at(2, 'hand')`.
5. `run.py look FOLDER` (10 s) and look at every picture. Repair. Again.
6. `run.py film FOLDER 0.5` (quick), then without the number for full size. The check runs by itself.

## What is in the box
| File | For |
|---|---|
| `shots.py` | the camera finds its own place: `frame_on(cam, [walter], "close")`, `turn=`, `over=`; `faults()` finds cut heads before you render |
| `motions/motions.py` | `play(walter, "Idle_Talking_Loop", t, loc=, rot_z=, over={...})`. Checked ones: `GOOD`. Never: `SILLY`. Pictures: `motions/examples.jpg` |
| `acting.py` | `reach(figure, side, place)` after `play()`, `spot()` a place on the body, `hold_flat()` for cards and paper, `throw()`, `pierces()` |
| `drawn_face.py` | `drive_drawn_face(figure, talk, expr, blink)`; expr: happy, smug, shock, determined |
| `see_inside.py` | style 3: a line of light wipes the skin off a thing, a light runs along a wire. Long example: `examples/card_inside/card_inside.py` |
| `shorts_characters.py`, `mix_styles.py`, `shorts_sets.py` | figures, coins, card, phone, scissors, brush, table, small house |
| `shared/face_motion.py` | blinks, brows, head and gaze from the real voice |

## The standard. Every scene must reach it
- **Every sentence has one real action that shows its words.** Write it beside the sentence before you build. No action found? Change the sentence.
- **Hands really touch.** `hold_flat()` returns how many cm the arm is too short: over 3 cm means he only seems to hold it. Move the figure, do not hide it with the camera. Then `pierces()`: a thing that comes near the face soon cuts through nose or hat.
- **The one who listens reacts,** a little later than the speaker. Two people with the same movement start at different seconds.
- **The number or word that matters stands big in the picture** and is the one that is said.
- **A new camera with every action,** no picture longer than about 2 s. But **the camera stands still while somebody speaks** (`views()` in the starter finds each camera once).
- Nothing covers a speaker's face. Every action has its own sound at that moment.
- A thing goes into a pocket outside on the cloth, never through it.
- The box for the mouth check is exactly the drawn mouth, not the head (`record()` in the starter).

## Good to know
- Pictures are drawn on twos (15 a second): that is the look, and half the work.
- A Shorts scene of 6 s: about 35 s at half size, about 2 minutes at full size on a small NVIDIA card. Without one: many times slower.
- New figure: copy how `build_walter` is made, keep the names of the joints, then all movements work.
