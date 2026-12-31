# Story, timing, sound: what makes somebody stay

Read this before you write the first word. It holds for every style.

## 1. What an editor does
An editor decides **what the viewer knows, sees, hears and feels in each second.** Cutting is only the hand movement. So the order is always:

1. **Watch all of it** and write down what happens, second by second. Not what is loud: what happens.
2. **Find the story** (part 2). No story: no clip. No effect saves it.
3. **Decide what the viewer must know** so that the turn hits him. Everything else goes out.
4. **Choose for each shot how to show it** (part 4), because of what that shot has to do.
5. **Sound** (part 5), **words** (part 6).
6. **Look at it as a stranger,** once without sound and once at every cut. Repair the worst thing first. At most three rounds, then take another moment.

A style (split screen, big words, corner camera) is what is left over when these six are done. **Never choose the style first.**

## Designing a video from nothing (animation, explainer, song)
In this order. Each step is one or two written sentences. Do not build before step 6 is done.
1. **One sentence:** what is it about, and why would a stranger care? Not clear in one sentence: another idea.
2. **What shall he feel at the end?** Laugh, "I did not know that", a lump in the throat. Everything serves this one feeling.
3. **The last picture first.** Then the first two seconds that make him want to get there.
4. **The way between** (then `shared/story_test.py`, it must say CLEAR): stakes with a time limit, question, false expectation, answer, next question (part 2).
5. **Sound before pictures:** speed of the voice, where it is silent, what is heard at the turn (part 5). Record the voice, then plan pictures on its real times.
6. **One action per sentence** that shows what is said, and a new view with it. `python shared/shot_plan.py PLAN.json` must say "DRAW IT".
7. **Look last:** one material, one light, at most three main colours, and one bright place for the eye. The look follows from the feeling.
8. **Four still pictures, then ten seconds, then all of it.** Look at hands, ears and mouth close up before rendering everything.

### The story card: five lines before any picture
Write them as `story.json` beside `LINES.txt`. `shared/story_test.py` asks nobody before all five are there. One line missing = no film.

| Line | What it says | Example: a fight over one blanket |
|---|---|---|
| `story` | the whole story in one sentence | Two people fight over a blanket all their lives, until one is alone with it. |
| `thing` | ONE everyday thing that carries it; the viewer has it at home | the blanket |
| `question` | what he asks himself in the first 2 seconds | Who gets the blanket tonight? |
| `turn` | what we believed, and what is true | We thought he wants the blanket; he wanted somebody to pull at it. |
| `last_picture` | the last picture, and how it leads back to the first | The same bed from the same place, half of it empty. |

**Four ways to build it.** Take the one that fits the story and say which. They are ways of building: people, words, story and song are always your own.
1. **The way out that grows:** a small problem, a clever trick, it fails, a bigger trick in a bigger place (bed, room, village, landscape), and at the end something silly and simple.
2. **The mistake first:** you do it wrong and see it through your own eyes, stop, back, the right way, the rule in 15 seconds, the end leads back to the start.
3. **The turn:** the helper was part of it. Colour tells the lie before the viewer knows it (cold = danger, gold = safe). It can work without one spoken word, with gentle music over a dark story.
4. **The promise:** "four steps", then one short sentence for each picture.

**What strong short films had in common** (nine looked at from the first to the last picture, 30 December 2026):
- **One place is enough.** Time passes in the window, in the hair, in the thing itself, not in new sets.
- **The words can be part of the world** (sewn into the blanket, written on the sign) instead of lying on top of it.
- **One sentence = one picture = one step further.** A face close up is the punch line.
- **The first joke gets its sad meaning at the end,** or the last picture is the first one again.
- **Sound follows the feeling:** it falls where it hurts and comes back with the warm light. Equally loud all the time tells nothing.

**The story chooses the style, never the other way round.** Not sure? One still in two styles, and the story shows which one carries it.
**Where stories come from:** your own days; old epics and folk tales (free to retell in your own words with your own figures; modern books and films of them are not; holy figures with respect and never as a joke, every scene checked against the old text); true cases with two sources; body and nature with a source.

## 2. The story: five answers
Write them down before the first cut (`story` in the plan). No answer: take another moment.

| | Question | Example, no voice, no face |
|---|---|---|
| want | What does the player try to do? | Get across a gap on a moving block |
| obstacle | What stands in the way? | The block is too short, the figure is drunk on its feet |
| turn | What changes, in one second you can SEE? | He hangs by one hand, and the block swings back |
| feeling | What shall the viewer feel then? | "No, no, no... oh, he made it" |
| promise | What do the first 2 seconds promise? | This will go wrong |

- **Loops keep people watching** (from a reel the user sent, 26 Dec 2026). One loop has four steps: 1. **Stakes:** somebody we like can lose something, and soon. 2. **The question:** show just enough that the viewer asks himself "will he...?" 3. **Head fake:** lead him to expect A, then B happens, and B was possible all along. 4. **Open the next question** in the same moment the last one is answered. A short clip has one loop, a long video one after the other. No fake questions: every one is answered.
- **What we had missed without the sound** (same reel): stakes are three things, a figure we root for, something at risk, **and a time limit**. They need not be life or death, only something the viewer knows from his own life. **Plant one thing early and say that it returns** ("remember that card, it comes back"), then keep that word: it holds people through the middle.
- The turn needs the wait before it. Show the danger first, then make the viewer wait for it a little, then let go. A hit without a build-up is only noise.
- After the turn comes one breath in which it can be felt: the fall, the silence, the empty arena, a face if there is one. Then stop.
- **Without a face the consequence is the reaction:** the health bar that is nearly empty, the body flying off, the second try, the number that jumps. If the game shows no consequence either, there is no moment.

### The base comes first
the user did not understand our best looking scene: "the person doesn't know what the story's context is literally". It began in the middle and hoped the viewer would guess. Rules from the repair:
1. **Tell it in the order it happened.** Who, what he did, what he got for it, what he needs now, whom he does it to. A riddle at the start is only good if it is one, not five.
2. **One line, one new fact, and the picture shows the same fact in the same second.** A line that needs an earlier explanation comes too early.
3. **Every person has a reason you can say with "because".** Two whys without an answer, and he swipes.
4. **The trap needs the base.** Only somebody who is sure ("the poor widow is his next victim") can be surprised ("I know. I was there.").
5. **The rule of the world in one sentence, right after it was seen for the first time** ("When people lie, their shadow shows me the truth"). Then use it once more for the end.
6. **Depth:** each person has a want, a fear, a lie he tells himself, a secret, and a habit that gives him away. Nobody is only good or only bad. Not explained, but shown: he straightens his flower before every lie.
7. **Between two scenes stands "but" or "so", never "and then".**
8. **No name he does not need.** At most three people speaking.
9. **Let a stranger read it before you draw:** `python shared/story_test.py LINES.txt`. Clear at least 8, exciting at least 7. He retells it: is that the story you meant?

## 3. When to cut
Ask of every cut, in this order (Walter Murch's six questions, the first weighs more than the other five together):

1. **Feeling:** does it make the viewer feel the right thing now?
2. **Story:** does he learn something new?
3. **Rhythm:** does it come at the moment at which he has understood the last picture?
4. **Eye:** where is he looking? The important thing of the next picture stands in the same place, or something moves his eye there. On a phone and at our speed this counts more than Murch gave it.
5. **Direction:** what ran to the right goes on running to the right.
6. **Place:** he still knows where he is.

If you must give one up, give up the last one first.

- **Cut in the middle of a movement,** not before and not after it: the movement hides the cut.
- **A cut needs a reason, and so does not cutting.** Is the shot still telling something new? Leave it. Three seconds is not a law: a fall in one piece is stronger than the same fall in four pieces.
- Quick cuts make it hectic, long shots make it heavy. A clip in which every shot has the same length is a machine. Go shorter towards the turn, then hold.
- **One hold per clip:** the wait in which nobody dares to breathe. It works only because the rest is quick.
- Two pictures that look nearly the same must not follow each other. Change the size clearly, or do not cut.
- Never cut a word, a hit or a landing in half.

## 4. How to show it
Each tool answers a need. No need: do not use it.

| The viewer needs | Show it with |
|---|---|
| to know where we are and what is big | `whole`: the full game picture as a panel, with the action in the other one. Alone it leaves the phone empty |
| to be in the action | `follow`: fills the phone and stays on what moves. Begin without `at`. Only when the story needs somebody else, steer it with `at`: on 27 Dec 4 of 4 clips were refused because the killing blow stood beside a crop set by eye. The render measures it now |
| to notice one small thing (a bar, an enemy, a button) | `close` with `at`, or a `mark` (ring, arrow) |
| to see two things at the same time | two panels: action above, detail below; or the first try above, the second below |
| to feel that somebody is really playing | `face`, only if there is a camera and it shows something |
| to grasp something too fast | slow down: `speed` [1, 0.4]; or freeze the picture for under a second |
| to get past the boring way there | speed up: `speed` 3, or leave it out. Leaving out is better |
| to feel a hit | `punch` on that very picture, with a sound |
| tension | a slow `zoom` [1, 1.25], longer shot, less sound |

- At most one trick per shot, and most shots have none. Effects are like shouting.
- Slow motion once, on the one second that deserves it.
- Nothing in the picture may move at one even speed: it starts and stops softly (the tool does this).
- Turns, circles, flashes, shaking and glitches because "it looks edited" are what makes a video look cheap.

## 5. Sound is half of it
Without a voice, sound tells the story.
- **The game's own sound stays,** that is the place and the weight. Loudest at the turn.
- **Silence is the strongest sound.** Take it away just before the turn (`game_sound` 0.2, or a frozen picture), then let the hit come.
- **Let sound come before its picture** (`sound_lead` 0.3): you hear the roar, then you see the beast. Or let it ring on into the next picture (`sound_lead` -0.3). That is what makes cuts disappear.
- A sound we add needs something in the picture that makes it. Quiet, at most one every few seconds.
- A voice, if there is one, is never cut in a word and always sits on the mouth.
- Music only if we may use it. It carries the feeling and never covers the game.

**Measured on the user's seven reels (26 Dec 2026, measured with `shared/sound_sheet.py`, and an Antigravity agent listened to them):**
- **The first word comes in the first tenth of a second** in all five that tell or explain something. No breath, no music intro.
- **Speed:** a gag 207 words a minute, a lesson 248, an explainer 181, a film scene with feeling 83. Fast explains, slow moves the heart. Choose it before the voice is recorded.
- **After a question: 0.8 s without a word** (the cow reel), then the answer. Between two facts 0.3 to 0.6 s.
- **Full silence once, for 0.4 s,** right before the thing that was promised begins (valley reel, 5.5 s). It costs nothing and everybody listens up.
- **A gag is quiet and bouncy until the last word, then it explodes** (cow reel): small plucked sounds for 11 seconds, at 12 s the voice turns into a scream with an engine and rock guitar under it, and it stops at once, not faded out. The quiet before makes the hit.
- **Feeling needs a place without words:** in "One loyal brother" nobody speaks for 11 of 30 seconds, only a flute over soft strings under the silent face. Then one sentence, and the music dies away slowly.
- **Every new step gets its own small sound** (story reel: a whoosh at each of the four steps, a card flick when he says "card", a whip at the twist). One quiet bass under all of it. The sound marks the thought, so a voice alone holds nearly two minutes.
- **Let work be heard:** in one nobody speaks for about three seconds, only fast typing, ticking and one "ding" when it is done. The waiting becomes the fun.
- **An old song needs no effects at all.** The two song reels use nothing but the song. It starts free and slow, then the rhythm sets in (at 10 s in one, the full band at 23 s in the other): that is the place for the picture to get going. (Such songs belong to somebody. We need our own or a licensed one.)

## 6. Words on the picture
- Only what the picture cannot say: the rule, the stakes, the count ("third try"), a dry remark. Not what everybody sees anyway.
- At most 9 words, one thought, long enough to read twice: half a second plus a quarter per word.
- Written the way a friend talks. No "WAIT FOR IT", no "INSANE", nothing that is not true.
- Never on the action, on a face or on the game's own words.
- **With no voice, 2 to 5 short lines tell the story:** what he wants, what is wrong, then silence at the turn, perhaps one line after it.

## 6b. Comedy and memes
**A joke is a small lie about what comes next.** The viewer is sure of A, then B happens, and B was logical all along. No expectation, no joke: so the first line must make him sure of something.
1. **One joke, one sentence.** Write it as "He thinks ..., but ...". Not possible in one sentence: another joke.
2. **The start is serious and short.** At most 3 seconds, one place, one person, one wish. Nobody in it knows that it is funny, and nobody laughs at his own joke.
3. **Three steps:** normal, normal, wrong. Or make it worse three times: popcorn, butter, motor oil. Never a fourth step.
4. **The wait.** Right before the hit nothing moves for 0.4 to 0.8 seconds and the music stops. Then the hit comes in 2 pictures, not slowly (`Flat.punch`, `Flat.pop`). Most jokes die because this wait is missing.
5. **The funny word is the last word.** "He bought a coffin for his dog's birthday" dies; "For the dog's birthday he bought a coffin" lives. Nothing is explained afterwards.
6. **After the hit one look, then stop.** The straight face of the one it happened to, 0.5 to 1 second, then the end, best straight into the first picture again.
7. **Bring something back.** A small thing from second 2 returns in the last second. That is the laugh people share.
8. **Out of life:** the boss, mum, the wifi, "I am five minutes away". People send what is like their friend. Ask: *whom would he send it to?* No name comes to mind: not good enough.
9. **We laugh at** plans, pride, greed, machines, ourselves. **Never at** poor or sick people, bodies, accents, religion, countries, or somebody real.
10. **Test it:** `python shared/story_test.py --comedy LINES.txt`. The stranger must name the word where he laughed.

**Memes.** The FORM belongs to nobody: "nobody: / me:", expectation and reality, "me at 3 in the morning", the wrong answer said with full confidence. The PICTURE belongs to somebody: no film stills, no famous meme faces, no songs, no screenshots of other people's posts. So: take the form, put our own figures into it. Somebody else's meme uploaded again earns nothing on YouTube and can cost the channel. A meme is old after about two weeks: make it within three days or not at all, and only when it is also funny to somebody who has never seen it.

**Three story forms from the user's reels of 27 December** (cards 8 to 10 in AGENTS.md part 5)
- **You are ...** The viewer is the hero from the first line ("You are five metres behind them"). Each line has at most 6 words, a new fact, and one picture seen through his eyes. The last line changes the number or the feeling: "fewer than a hundred and fifty. Plus two."
- **The sum that cannot be right.** He pays for something worthless, every day, and grows rich. Show the sum on a bill, line by line, then somebody clever who grows suspicious, then a test ("she gave him a NEW box, he refused it"), then the clue. The viewer solves it himself: that is why he comments. Our rule: the answer comes in the same video. A second part may only open the next question.
- **A small question with a big heart.** "How much water for the rice?" "One finger." "Whose finger?" A true everyday puzzle, a proud wrong answer, a funny disaster, the real reason, and at the end the question means something else. One sentence comes back three times and is worth more each time ("Have you eaten?"). Every number in it is true and has its source.

## 7. The first 2 seconds and the end
- Begin inside the action, with the promise visible. No greeting, no way there, no logo.
- Showing the turn first and then telling how it came to it is allowed only if the first look raises a question and does not answer it.
- The end comes right after the feeling. Best is an end whose last picture leads into the first one.

**Learned from the strict reviewer on our own test clip (26 December, `one_more_hit`):**
- When the story hangs on something small (a health bar, a timer), show it in the SAME picture as the action (game above, bar below) for 1.5 to 2 seconds at the moment it counts, and only then. Seven seconds of two panels are too much, one second is too short.
- After the payoff stay on ONE full picture that shows the consequence: he stands, the enemy falls. Do not cut back to two panels, do not repeat what was already shown.
- All our words stand at one height through the whole clip, in empty space, never over a head or the hit.
- **Choose a moment that fits a standing phone picture.** Four rounds of editing did not save this clip: the enemy is a giant, the game camera sits right behind the player, and an upright crop shows only brown cloth in every hit. Before you write a plan, look at the hit itself in the upright crop (`--look`): are both fighters and the hit visible? If not, take another moment. No editing repairs that.
- Slow motion is smooth now: `speed` below 1 draws real pictures in between. Do not go below 0.4, thin fast things smear.