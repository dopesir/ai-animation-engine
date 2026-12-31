# How a real edit is tested

"not just these styles, we should be able to do real edits too". An **edit** is a
video where the music leads and the pictures follow it. A **clip** is one moment told by a voice. Both exist
side by side; an edit is used when the footage has many strong hits and little worth saying.

The first test edit is made by the director. After that the clip agent makes edits itself and tests them this way.

## A. Measured (numbers, no opinion)

| Nr | What | Passes when |
|---|---|---|
| 1 | Hits on the beat | at least 90 % of the planned hits are within 0.05 s of a beat, measured in the FINISHED video, not in the plan |
| 2 | Cuts on the beat | at least 80 % of the cuts are within 0.05 s of a beat; the others have a written reason |
| 3 | Speed changes | no frozen or doubled pictures (`shared/editor_eye.py`: frozen, stutter) |
| 4 | White flashes | at most 3 added flashes, and never more than 3 flashes in one second in total, the game's own included |
| 5 | Sound | -14 LUFS (1 either way), peak at most -1 dB, no click or hole |
| 6 | Music | licence that allows paid use, written in `_meta.json` with its source; the game's own soundtrack is not used |
| 7 | Picture | 1080x1920, 60 pictures a second, no black picture at the start or end |
| 8 | Variety | no moment used twice, neighbouring shots at least 4 seconds apart in the recording (no picture is seen twice) |

## B. Judged (by eye and ear, 1 to 5, every one at least 4)

0. **One idea:** a stranger can say in one sentence what the edit is about ("five bosses, one song"). Say it as text in the first 2 s.
1. **First second:** action at once, nobody waits for the edit to begin.
2. **Build:** it grows. Calm, tension, one quiet moment, then the biggest hit. Not everything equally loud.
3. **Flow:** the movement of one shot carries into the next (direction, colour or shape).
4. **Readable:** you see what is happening in every shot; effects support the hit and do not hide it.
5. **Ending:** the best hit is last or loops back into the first shot.
6. **Would you send it to a friend?** If no: say why, then change that.

## C. The test of the test

A check only counts when it catches a planted fault. For every number in A, spoil a good edit on purpose
(music shifted by 0.15 s, a doubled shot, a frozen picture, music too loud) and see that the check says no.

## D. Where the ideas come from

Read on 24 December 2026, all MIT licence, kept in `C:/engine_work\edit_repos` for reading only:
`kmilo93sd/agent-video-editor` (editing judgement, 128 CC0 sounds and tracks),
`Romeoonchain/recut` (beat finder, "hype beat" style), `ZiadAbdelkarim/beat-synced-edit` (strong shots on
strong music), `blixvip/easyedit` (order of shots from calm to intense; it uses film footage we may not use).
