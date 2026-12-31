# 35 Epic swords
Engine and swords from "Three Swords" by ChetasLua (MIT, `licences/three-swords_MIT.txt`). **Always our own cut, camera, words and music; never the original film from start to end.** In the text of the video: "Swords engine: Three Swords by ChetasLua (MIT)".
**Take it when** one strong object carries the picture and the music is big. **Not for** talking people.

## Another scene
`MOMENTS` in `index.html`: each line says until which second it lasts (`to`: use `VOICE.at('word')`), which seconds of the swords' fight are seen (`film`), and if you like your own `camera`. Slower than real = a long `to` with a short `film`.
What happens when (film seconds): 0 calm under the moon, 2 the blue one mocks, 4 three attacks, 6 the great one falls and the sun goes dark, 9 fear, then fire, 12 broken, 14.5 the killing blow, 17 it burns again, 18.5 three portraits, 20.5 seven clashes before the moon, 24 the moon breaks, 25.6 peace.
Wide (1920x1080): `"size": [1920, 1080]` in `style.json`.

## Going further
`film/acting.js` moves the swords, `film/fx.js` fire, sparks and lightning, `film/sky.js` skies, `film/swords.js` shapes. Another object (a key, a crown, a pen) can take the place of a sword: build it like `great()` in `swords.js`.
`EXPOSURES`: 10 for tests, 24 for the final film (soft motion blur; slower).
