# 36 Painting paints itself
Brush and painter from "Mona Lisa, painted in pure JavaScript" by Chetas Lua (MIT, `licences/mona-lisa-js_MIT.txt`), changed: any picture, tall format.
**Take it when** the viewer should guess and stay for the finished picture: openings, endings, portraits of invented people. **Not for** quick action.

1. Choose a picture **we own**: a still of another style (`any_style.py stills`), our own drawing. Clear shapes, strong light. Never a photo or painting of somebody else.
2. Faces closer: `focus.json` in the folder, `[[x, y, half width, half height, 4], ...]` in a picture of 540 x 960.
3. `any_style.py paint PICTURE FOLDER` (about 90 s) writes `strokes.js`.
4. `PACE` in `index.html` says how many strokes lie there at second t. The secret must stay a secret until your word: `VOICE.at('...')` for the moment in which the face appears.

Strong use: the last picture of a story paints itself at the start of the next. Or the painting is finished, and `mix` opens it into the living scene.
