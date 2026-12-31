# 34 Living ink book
Drawing engine from "Finish the Wing" by ChetasLua (MIT, `licences/finish-the-wing_MIT.txt`), changed for tall videos; the people, moods and scenes are ours. **Never rebuild that film's figures or story.**
**Take it when** an empty page fills: a wish, a dream, a beginning. **Not for** machines or real crimes.

## How a picture is made
Layers, from below: `L.A` watercolour, `L.P` pencil and ink lines, `L.C` people and things, `L.M` wet black ink, `L.S` on top. `shot(from, to, fn)` draws one shot; inside it `cam({x, y, z, r})` places the page. `U.*` are the lights of the page: `uHT` halftone dots, `uWetOn` wet ink, `uSky`, `uGobo` window light, `uDof` softness.
- Helpers in `ink.js`: `cloudLine tuft treeInk treeWash houseInk houseWash gull fish speed rays burst panelBox`, `pen` for a line that gets thick and thin, `writeOn` for writing that writes itself.
- `person(g, who, T, o)` in `people.js`: feet, hands, mood, glasses, scarf, and `ink` 0 (pencil only) to 1 (painted). Hair and coat swing on springs (`dyn`).

- **Five worlds in `worlds.js`** (example: `examples/34_night_ride`): `dotWorld` printed dots with `wordRoad` (letters as big as houses), `inkMonster` and `inkWave` wet black ink with eyes, `lightBloom` the ink opens into every colour, `paintedSky` thick paint with clouds and sea (`brushIn` sweeps the paper away), `onTheTable` the drawing lies on a wooden table. One figure rides through them: `cat` on its bicycle, or a `person`.

## Taste
**Worlds:** one sentence = one world, two or three in a Short. Change the world when the FEELING changes: hurry = dots, danger = ink, relief = colour or sky, ending = table. The same figure, colour and scarf everywhere, or nobody understands that it is one story.
Leave paper empty. One strong colour that means something. Lines a little off the colour. Lines live: they are drawn anew twelve times a second, not thirty. The strongest moment is the one in which colour arrives: use it once, on a word.
