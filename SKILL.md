---
name: human-mesh
description: One anatomically correct, fully rigged 3D human that any character is made from by one settings file (realistic in Blender, hand-drawn anime, family film, clean explainer, clay), with real bones and muscles underneath, acting from a simple list of actions, lip-synced offline voices and films with sound. Use it when Ishaan wants a realistic face, a 3D human or character, a person who walks, talks or acts, a character for a YouTube video, a turntable or an anatomy view. Not for editing real footage and not for single pictures from photos.
---

# human-mesh

## Finished films to look at first

Two finished films, their scripts, stills and how each was made from script to final cut are in `films/` (start with `films/README.md`): *The last pickle* and *Stuck by the nose*. All eleven faces are on one sheet, `show/faces.jpg`. When somebody asks for a face or person "like the pickle film", that is the look they mean.

## Which way

| You want | Use |
|---|---|
| A realistic face or person, "like the pickle film", skin and hair up close, a film that looks like the two in `films/` | **The Blender way**, next section |
| Anime, family film, clay, a clean explainer, an anatomy view, something quick in the browser | **The browser kit**, from "The browser kit" on |

## Realistic people (the Blender way)

> **Not yet tested from a clean copy.** These tools were run where they were made and work there. A test on an empty machine, following only these pages, is under way; this note goes when it has passed.

Pictures of all eleven finished people, each with its settings and the exact command that makes it: `characters/README.md`. Read `references/realistic-people.md` before the first person: it goes from nothing to a finished one and holds every word.

```bash
python -m pip install bpy numpy scipy numba imageio pillow openexr
```

```bash
python <this skill's folder>/blender/make.py check
```

```bash
python <this skill's folder>/blender/make.py new nina --from zuri --set height=1.68 seed=2041 want/nose_width=.2 skin/melanin=.10
```

```bash
python <this skill's folder>/blender/make.py face nina
```

```bash
python <this skill's folder>/blender/make.py portrait nina --quick
```

Get the bare face right first (`face`, seconds a round), then skin, hair and clothes (`portrait`, a few minutes). `build` makes the file for filming, `move` puts one of 30 recorded moves on it. Work lands in
`human-work/` where you are, never in the skill. How a whole film is made: `films/HOW_THEY_WERE_MADE.md`; the code of one: `films/the-last-pickle/README.md`.

## The browser kit

One body. Every person is a file in `people/`, every film a file in `films/`. Nothing is a picture: it is all geometry, drawn in the browser
(WebGL2) or by a hidden browser from Python.

## Start

```bash
python <this skill's folder>/start.py my-film
```

Copies the kit into `my-film` and says what is missing. Work there, never in the skill. Needs Python 3.8+, `playwright`, `numpy`, `pillow`; `ffmpeg`
for films; Chrome or Edge is used if Playwright has no browser of its own.

## A new character

```bash
python new.py nina --from maya --set body/height_cm=181 body/age=41 look/skin/tone=#8a5a3c
```

```bash
python sheet.py nina --quick
```

Then change `people/nina.json` and look again. `python sheet.py nina` draws the full sheet: eight sides, four expressions from several
sides, hands, and skin, muscle and bone. All words: `references/settings.md`. Start from the nearest look: `maya` photoreal, `akane` drawn, `fern` family
film, `theo` clean explainer, `bruno` clay.

## A film

```bash
python film.py hello --preview
```

`films/hello.js` is the short one to copy; `films/bee.js` is a full one with five scenes, `films/inside.js` cuts from it with the skin dissolved. Actions,
faces, gestures, places, cameras and sound: `references/acting.md`. Voices are made offline: `python voice.py lines.json films/NAME`.
Drawing can be stopped and taken up again. After changing a scene give `--fresh`.

## How to get it good

- Look at every sheet at normal size, then at hands, armpits, mouth and eyes close up. Ask a fresh agent, told nothing, what gives it away.
- Intention first: who wants what in this shot. Then one thing at a time: eyes, head, body, hand.
- If a fault survives one change of numbers, change the method.
- Adults only, always dressed (or shown as muscle or clay).

## Honest limits (browser kit)

`references/scores.md` has the marks and what gives each person away. In short: clearly 3D people, not photographs; faces are the weakest part up close;
clothes follow the body and have no weight of their own; people do not push or hold each other; fingers do not feel the exact shape of a thing.

## Inside

| Where | What |
|---|---|
| `characters/` | the eleven film people: picture, settings, command |
| `blender/` | the Blender way: `make.py`, `src/`, `moves/`, `data/` |
| `kit/` | what `start.py` copies: `src/` the engine, `base/` body and anatomy, `people/`, `films/`, and the commands |
| `checks/` | `node checks/body.mjs`, `move.mjs`, `touch.mjs`: volumes, limits, feet, reach, skin through skin |
| `build/` | makes `base/` again from the sources; only needed to change the base itself |
| `references/` | `realistic-people.md` (Blender way), `how-the-rig-works.md`, `settings.md`, `acting.md`, `scores.md`, `sources.md` |
| `films/` | two finished films, stills, scripts, credits, how they were made |
| `show/` | the film, the clip, the sheets, the faces |

Bones and muscles are CC BY 4.0: whoever publishes something made with them gives the credit in `references/sources.md`.
