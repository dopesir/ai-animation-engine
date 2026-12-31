# Animation engine: start here

You say what video you want. The AI on your computer (Claude Code, Antigravity, Codex, Gemini or another one that can read files and run commands) writes, draws, films and checks it with the tools in this folder. No video is made in the cloud and nothing costs money per video.

**Your computer: Windows 10/11, or a Mac with an Apple chip (M1 or newer).** Older Intel Macs and Linux do not work. **On a Mac read the part "On a Mac" first.**

**See all styles first: double-click `START.html`.** Beside them stands what you must know before you start.

## You must know this first
1. **It is as good as your AI.** This is the main reason why the same engine makes good films in one place and bad ones in another. Choose the **strongest model** of your AI app, one that can see pictures, and switch long thinking on. A small or free model should only change words and colours in a ready scene.
2. **Start small:** 10 to 20 seconds, one style, two people. Let it copy a finished example and change it, not begin with nothing.
3. **Stills first.** Ask for the pictures before the film and say what is wrong: hands, eyes, light, words. Two or three rounds are normal, and they use the limit of your AI plan.
4. **It is made, not filmed.** It is not a machine that makes real-looking video from one sentence.
5. **You look last.** The checks find many faults, not all.

## The first time
**There are two zips.** The **big one** (`animation_engine_full.zip`, about 2 GB) has everything inside: Python, Blender, ffmpeg, voices, all parts. Nothing has to be downloaded; only the acting voices (9 GB, for a 6 GB NVIDIA card) come from the internet if you want them. The **small one** (about 120 MB) downloads its parts after your yes.

**Before you unpack:** right-click the zip, Properties, tick "Unblock" if it is there, OK. Otherwise Windows asks about every program.
1. **Unpack this folder to a short place,** for example `C:\engine`. Not inside OneDrive, Dropbox or Google Drive: thousands of pictures are written while a film is made.
2. **Double-click `1 Set up.bat`.** It shows the list below with what is already there, asks **one time** for your yes, and installs everything by itself (15 to 60 minutes, it depends on your internet). Type `small` instead of `yes` if you do not want the acting voices. At the end it makes a test film and four test pictures and opens them.
3. **Close your AI app and open it again,** open this folder in it and write: **"Read AGENTS.md and start."** It greets you, shows the styles and asks what you want to make.

## On a Mac (Apple chip)
1. **Take the engine from GitHub, not the big zip:** in the big zip lie Windows programs, they can not start on a Mac. Easiest: on the GitHub page the green button "Code", then "Open with GitHub Desktop" (a free app, desktop.github.com; it asks where to put the folder). As the place choose your home folder, not the Desktop, Documents or iCloud. You had an older folder? Copy your films out of its `my_videos` into the new one.
2. Open the folder and **double-click `2 Set up on a Mac.command`.** The Mac refuses? Right-click it, Open. No Python yet? It opens the right page. It shows the list, asks **one time** for your yes and installs everything into this folder: about 1.6 GB, with the acting voices about 8 GB (they need 16 GB memory).
3. Close your AI app with Cmd+Q, open it again, open this folder in it and write: **"Read AGENTS.md and start."**
4. **A film is there and you do not like it yet? Write "make it better",** or say what disturbs you. The AI looks at every shot large, tells you what is wrong, repairs it and shows you old and new. As often as you like. It only answers "done"? Write: "Read part 0 of AGENTS.md again."

What is different: 3D pictures take longer than with an NVIDIA card (MacBook Air: it has no fan, give it a table and the charger). A few letters look a little different, because the letters of Windows are not free. Big temporary pictures go to `engine_work` in your home folder. **Keep it fresh:** GitHub Desktop, "Fetch", then "Pull" brings what got better; your films stay.

## What is installed after your yes (the sizes are those of Windows)
| What | What for | Download (big zip: nothing, it is inside) | Who installs it |
|---|---|---|---|
| Python 3.11 to 3.13 | runs the engine | 30 MB | the set-up asks you, or python.org (tick "Add to PATH") |
| ffmpeg | puts pictures and sound into one film file | 110 MB | the set-up |
| Blender 5.1 | sculpted people, places, light | 380 MB | the set-up |
| Python parts | drawing, listening, checking; they stay inside this folder | 260 MB | the set-up |
| simple voices (Kokoro) | clear voices, also Hindi | 120 MB | the set-up |
| acting voices (Chatterbox) | anger, tiredness, whispering, in Hindi and English | 9 GB | the set-up, only with an NVIDIA card with 6 GB |
| listening models (Whisper) | captions, and hearing whether every word is clear | 610 MB | the set-up |
| Node.js | only for style 36, a painting that paints itself | 30 MB | the set-up |

All of it is free. Together about 10 GB to download and 16 GB on the disk, and 10 GB more must stay free. Without the acting voices (`small`): under 2 GB. **Everything the engine uses, which style needs what, and what is checked before each step: [WHAT_IT_NEEDS.md](WHAT_IT_NEEDS.md).**

## What only you can do
- Click **Yes** when Windows asks whether a program may be installed. Read the name first.
- Have an AI app with your own account and sign in yourself. Never give your password to the AI.
- Choose its strongest model, and allow it to run commands in this folder.
- Update the driver of the graphics card once (nvidia.com) if 3D pictures are very slow. Without an NVIDIA card the sculpted films take minutes for one picture; the drawn styles run everywhere.
- Look at the stills and at the film, say what you do not like, say yes when it is right.
- Upload the film yourself.

It was made on Windows. On 31 December 2026 the whole set-up, the voices, the test film, the 3D pictures and all styles ran on a real Mac with an Apple chip. If something does not work there, show the whole message to your AI, it can repair it, and tell the person who gave you the engine.

## What you can say to it
- "What can you do on my computer, and what not? Let me hear the voices." It tells you honestly what will look or sound weak.
- **"I want to speak it myself."** You get a page to read from, record everything once on your phone and give it the file. It cuts the sentences out by itself, and the mouths follow your voice. This is the biggest step to a better film.
- "What is wrong with this film?" It must tell you all it knows, also its own mistakes.
- "Make a style like these pictures", with one to six pictures. It measures them, builds, compares side by side and shows you. It never says "impossible" before it has really tried.
- "Make a 20 second joke about a man who is always late, you choose the style."
- "Which style suits a true story about a bank robbery? Show me two, one picture each."
- "Same story, but like an old newspaper." (a material over the picture)
- "Begin as a painting and let it become real."
- "The hands look wrong at second 4." (it repairs only that shot)
- "Make style 22 better: the light is flat." (it changes one thing and compares old and new)
- "I never want sad endings. Remember that."
- "The last change was worse. Go back."
- "I like this video, can we do something like it?" with a link or a file. It says honestly what is possible.

## What it can not do
- No real people's faces or voices, no film clips, no known game or film figures, no songs that belong to somebody.
- Walking sideways and fights with many people are still weak in the flat styles. The AI should say so before it starts, not after.

## Making it yours, as long as you like
- The AI writes down what you like and what went wrong (`my_videos/TASTE.md`, `LESSONS.md`) and reads it before every film. The AI model itself is not trained by this; its instructions, examples and tools get better.
- It may change styles and tools. Before that a safe copy is made, afterwards everything that was changed is tested, and only a working version stays. **"Go back" always works,** and your films are never touched.

## Good to know
- Close games and big programs while a film is drawn. A 3D film needs the graphics card alone.
- Your videos and notes are in `my_videos/`. Big temporary pictures go to `C:\engine_work`; you may empty that folder whenever nothing is running.
- **Your films, stories and notes stay with you.** Nothing from `my_videos/` goes to the internet by itself.
- The example figures and stories (also those of the paper theatre) are there to learn from: give your films their own people and stories.
