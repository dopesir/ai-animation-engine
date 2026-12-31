# The craft of good pictures (for every style, first of all 3D)

Learned from professional films made only of code (among them "The Tea Ride", "Finish the Wing" and "Three Swords" by ChetasLua). Ideas were studied; code was taken only where a licence allows it (`licences/`). `common/craft.js` is our own toolbox for it: `CRAFT.*` is there in every page.

## Eleven things that separate a film from a demo
1. **One light, one palette.** Decide where the sun stands and choose five or six colours before the first object. A new object takes a colour that is already there.
2. **Real surfaces.** Nothing is smooth plastic: `CRAFT.surface(THREE, material, 'plaster')`, also wood, stone, cloth, felt, clay, skin, leaf, paper. Small and quiet; when you notice the grain first, it is too strong.
3. **One body, not a pile of balls.** Faces, animals, hands, cups: `CRAFT.sculpt()` melts simple shapes into one surface.
4. **Shadows touch.** Sharp where a foot stands, soft further away: `CRAFT.softShadows()` before the first material. A thing without a shadow under it floats.
5. **Sound moves the picture.** One list of notes and sounds drives both: `VOICE.hit(t, 'music')` or `VOICE.hit(t, 'door')` lets a lantern swing, a light jump, dust rise. Nobody notices it, everybody feels it.
6. **A shot list.** `CRAFT.shots([...])`: every shot has one reason and one slow move that never stops dead. Cut on a word or a bar, never in between. Three sizes: wide (where), middle (who does what), close (what he feels).
7. **Focus tells where to look.** The background soft, the face sharp. Not more than needed: when the hands act, they are sharp too.
8. **One wind.** `CRAFT.wind(t, x, z)` for flags, trees, hair, smoke. A world in which nothing moves behind the speaker is dead.
9. **The camera is held by somebody.** `CRAFT.breathe()`, tiny. Not in close-ups with speech: the mouth check needs a still camera.
10. **Depth in three layers.** Something small and soft in front, the people in the middle, the world behind.
11. **Somebody acts every 2 seconds.** A hand, the head or the body goes at least 10 % of the body height; `shared/acting_check.py` measures it. A small move the other way first, the move in 2 to 4 pictures, then hold.

## In what order to work
Words, then grey simple shapes with the right camera, then the acting, then light, then surfaces, then small life (wind, dust, people in the background). Look at stills after every step. Beauty on a wrong composition is lost work.

## Mistakes that already cost us time
- A skirt, sleeve or cup made on a lathe looks inside out when its points run from top to bottom: from below to above.
- White lines around figures come from the ambient shadow pass: sample both sides evenly.
- Heavy sculpting once per page, in the beginning; never inside `renderAt`.
- A pose looks right from the front and wrong from the camera: judge only the finished picture.
- A pencil, letter or cup in front of a face hides the acting: use the hand away from the camera.
- A figure below a third of the height of a phone picture cannot act. Go closer.
