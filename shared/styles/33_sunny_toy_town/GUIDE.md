# 33 Sunny toy town (our own code)
**Take it when** a warm place full of life surrounds two people who talk. **Not for** horror or hard facts.

## Another scene
1. `const stage = makeStage()`, then `stage.time(0)` day, `1` sunset, `2` night, everything in between too. Lanterns light up by themselves.
2. Put what never moves into `P = pile()`: `house`, `stall`, `tree`, `hills`, your own boxes. `P.kind = 'wood'` chooses the surface for what follows.
3. Alive: `flags`, `lanterns`, `petals`, `crowd`, `balloon`, `cat`. Each gives back a function; call it with t.
4. People: `person({...})`, then in `renderAt`: `pose(K, {...})` for the body, `stage.look(...)` for the camera, `speak(K, 'who', t, stage, 'happy')` last.
5. Shots with `CRAFT.shots`. The camera stands still while somebody speaks in close-up.

## Taste
Two people, one thing they talk about in a hand, one small animal that knows better. Houses in three colours. Sun from one side. Hands do something in every sentence. Nothing in front of a face.

## Good to know
A page needs about 18 s to start (it sculpts the people), then it is fast: a 6 s film in about half a minute. A new costume or face goes into `person()`; a new animal is a list of shapes for `sculpted()`. For the opening as an old print: `any_style.py mix`, material woodblock, `reveal`.
