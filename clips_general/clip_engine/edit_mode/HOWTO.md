# Edit mode: the music leads

> **PAUSED. Do not make edits for the channel.** the user saw the first one (`example_plan.json`): "Not good, can't use this."
> The tool measures well, the result was not good. Edits are off until the user says yes to one. The example shows how a plan is written, not how an edit should look.

Use it when the footage has many strong hits and little worth saying, or when edits are in demand. Otherwise make a normal clip.
How an edit is tested: `guides/EDIT_TEST.md`. Work in `C:/engine_work\<job>\`; the tools read and write there.

1. `python find.py ...` as always, then `edit_mode/scan.py VIDEO_ID candidates.json`: the strongest hits with their times.
2. Look at them. Pick 20 to 25: different colours, places and enemies. No fog, no cut-off words, camera of the streamer outside the picture.
3. `edit_mode/fetch.py VIDEO_ID time time ...`, then `edit_mode/hit.py`: the exact picture of each hit. Look at `hitsheet.jpg`.
4. Music: CC0, CC BY or our own only, source written down. Never the game's soundtrack. `edit_mode/grid.py MUSIC 120 135` gives the beat, the drop and the end.
5. Write the plan like `example_plan.json`. Times are beats, 0 is the drop. `at` = the shot starts, `hit` = beats until its hit.
   Build-up with long shots, one quiet beat before the drop, then shots of 2 beats and pairs of 1 beat, the best hit last, on the last beat of the music.
   `top` / `bottom` cut off game text that would be sliced at the sides. `big` makes a hit stronger, `dim` starts a shot darker.
6. `python .../edit_mode/edit.py PLAN OUT.mp4` (about 1 minute).
7. `edit_mode/check_edit.py PLAN OUT.mp4`, then `shared/quality_check.py`, then `shared/fresh_review.py --kind clip`.

**Flash guard:** only planned hits may flash, never more than 3 in one second. This protects viewers with epilepsy. Never switch it off.
**Do not copy the example each time.** New music, new rhythm, new order, new colours: `style_book.py` counts edits like every other style.

## Learned from the first edit (24 December 2026, reviewer said FIX twice)
- **One idea first,** shown as text in the first 2 s ("5 bosses. 1 song."). Strong hits without a thread leave a stranger lost.
- **A big picture jump is not a good shot.** `scan.py` finds flashes, not beauty. Keep a shot only when the enemy is large, bright and in the middle at the hit. Throw out fog, empty rooms and dark walls.
- **The last shot must finish something:** the enemy falls, the player wins or dies. If the footage has no such moment, choose other footage.
- No part longer than 4 s with the same enemy and background.
- Not enough shots like that in the stream? Then make a normal clip, not an edit.
