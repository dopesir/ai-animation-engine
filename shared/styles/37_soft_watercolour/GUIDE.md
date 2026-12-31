# 37 Soft watercolour
Paint box, plants and hands from "Aero Sings Scarborough Fair" by ChetasLua (MIT, `licences/aero-scarborough-fair_MIT.txt`), made for tall pictures; letter, boat, river, moon, birds, captions and flow are ours. **Never rebuild that film's shirt, figures or song.**
**Take it when** a quiet voice tells a feeling, a memory, a goodbye. **Not for** jokes, action, facts, dialogue: there are hands, but nobody who speaks.

## How a picture is made
From far to near: `sky(mood)`, `hills`, `river`, then the ONE thing, then plants in two corners, then `driftingLeaves`. `paint.js` is the paint box (`E.watercolorPolygon`, `E.watercolorBloom`, `pencil(...)`, `chalk(...)`), `things.js` has the ready things with one line of help each. `shot(from, to, fn)`: washes flow into each other by themselves.
- **A new thing:** outline as points, then `wash(points, colour, alpha)`, three to six inner lines with `pencil`, ONE bright edge with `chalk` where the light comes from. Never a black outline all around.
- **Hands** touch what they hold: `handRight` gives back where the finger tips are. Put the hand there first, then the thing (or the thing first when the fingers lie on it).
- Corners of paper and wood: edge by edge, a closed soft line makes them round.

## Taste
One thing in the middle, half of the paper empty. Three grey colours and one warm light behind the main thing. Slow: one movement for each sentence, nothing jumps. Two to four seconds a picture, at most 40 seconds of this style alone. Voice slow (`speed` 0.85 to 0.9), long pauses, few notes. The colour changes with the feeling: dusk, rose, sea.
