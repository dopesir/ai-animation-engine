# Which style, and when (read before the first picture)

The story chooses, not the taste of the day. `any_style.py menu` shows all styles with "take it when" and "not for"; `any_style.py pick WORD WORD ...` gives candidates for the words of a story. `MENU.jpg` shows them as pictures.

## First: sculpted or drawn?
**A story with people who speak: take a sculpted style** (`python shared/sculpted/make.py styles`). They look best, and their finished examples are the safest beginning. 1 legend and theatre, 2 warm shop at night, 3 a secret inside a thing, 4 a loud joke, 5 the viewer is the hero, 6 a deal, only hands, 22 toys and children, 23 money and daily life, 24 a true question of science, 25 how something travels, without people, 26 a country road, light comedy, 27 a quiet memory, drawn by hand. Pictures of a style nobody has: `shared/sculpted/NEW_STYLE.md`. **The numbers below are the drawn styles of `any_style.py`; the two lists are separate.**

## Five questions, in this order. Write the answer as one sentence into the plan
1. **What must the viewer feel or understand?** That gives two or three candidates.
2. **What must be seen?** If a style cannot show the most important action clearly on a phone, it is out.
3. **Can it carry the length?** "Whole stories" carry a story with people who speak. "Narrator" carries a film without them. "Short shots" are 2 to 6 seconds inside another film, never the whole one.
4. **Does it fit the series?** A series keeps its look. Another style needs a reason the story gives, and the user's yes.
5. **Two still equal?** One still picture of each, the same moment, seen small like on a phone. The clearer one wins.

## The short way
| The video wants to | First choice | Also good | Bad choice |
|---|---|---|---|
| tell a secret, guilt, a dark love | 1 | 9 with own pictures, 34 with pencil only | 12, 25 |
| show a crime step by step | 2 | 19 for the way, 31 for the proof | 29 alone |
| tell a joke, a dialogue | 4, 11, 22 | 33 when it is warm | 1, 16 |
| warm story, a town, food, travel, a feast | 33 | 34, 26 | 21 |
| a wish, a dream, something begins | 34 | 36 as opening | 17 |
| a memory, a goodbye, a letter, a poem | 37 | 34 with pencil only, 15 | 22, 25 |
| one figure, many worlds, wild and funny | 34 with `worlds.js` | 33 | 24 |
| explain how a thing works | 3, 24 | 17, 27 | 16 |
| why is the world like that | 10 | 13, 19 | 22 |
| a legend, a duel, a game trailer | 35 | 29 for the title | 11 |
| who is it, what is it | 36 | 15 | 25 |
| the viewer is the hero | 5 | 21, 23 | 10 |
| size, nature, silence | 16 | 12, 18 | 22 |

## Mixing (`any_style.py mix`, explained in `shared/style_mix.py`)
- **A guest:** 3 seconds of another style where the story gives a reason (she imagines it, he looks at a screen, something is explained). At most two styles, one leads.
- **A material over everything:** oil, watercolour, woodblock, paper, newsprint, ink, pixels, cloth, lantern. `any_style.py mix look FOLDER` shows one picture in all of them. Newsprint for old crimes, watercolour for memories, woodblock for the first seconds of a fairy tale, lantern for night.
- **The drawing becomes real:** the film begins as a print, a ring of light opens it (`reveal` in mix.json). Strong first second. Once per video.

## What makes any style look professional: `CRAFT.md`. What makes the story good: the words first, always.
