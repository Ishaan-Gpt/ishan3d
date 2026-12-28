# The last pickle: how to make it again

> **Not yet tested from a clean copy.** These tools were run where they were made and work there. A test on an empty machine, following only these pages, is under way; this note goes when it has passed.

33.6 seconds, 720x1280, 30 pictures a second, about 11 seconds a picture on one machine with 4 processors and no graphics card. The film is `the_last_pickle.mp4`, the story
`SCRIPT.md`; how it came about, step by step: `../HOW_THEY_WERE_MADE.md`.

First everything in "Once per machine" of `references/realistic-people.md`, `opencv-python-headless` as well, and `ffmpeg`.

```bash
python prepare.py ~/pickle
```

copies `src/` there and makes the four people from their settings (`dev`, `rosa`, `zuri`, `bell`; about three minutes each). For a quick try, only the man:
`python prepare.py ~/pickle dev`. All commands after this are run inside that folder.

One picture, to see that it works:

```bash
python draw.py try --list 30 --size 360x640
```

The whole film:

| Step | Command | What it does |
|---|---|---|
| 1 | `python narrate.py VOICE SPEED audio` | speaks `script.json`. The finished voice and its word times are in `audio/` already; only needed for new words. Voices and model: see the top of the file |
| 2 | `python acts.py` | solves the acting, second by second, into `play/` (there already; needed after changes) |
| 3 | `python store.py bake 110` | works out the light of the shop once and stores it in `shop.blend` (there already) |
| 4 | `python make.py raw --seg S1` and so on to `S9` | draws a shot. Finished pictures are skipped, so it can be stopped |
| 5 | `python patch_glass.py raw --seg S1 --lo 64 --hi 128`, then `--seg S3`, `S4 --oil`, `S8 --oil`, `S2` | mends the rim of the jar |
| 6 | `python repair.py raw --seg S6 --oil`, then `S4`, `S8`, and `S7 --to 660 --oil` | calms the grain in the oil |
| 7 | `python captions.py`, `python sound.py` | captions from the word times; effects and music from numbers |
| 8 | `python steady.py`, `python even.py` | takes the last flicker out |
| 9 | `python final.py film.mp4 --raw steady` | colours, motion blur, joins, grain, captions, sound |

## A film of your own from it

| Change | File |
|---|---|
| words | `script.json` |
| who does what, when | `acts.py` (read its first shot, copy it) |
| camera | `cam.py` |
| place | `deli.py`, things in it `props.py` |
| people | `human-work/people/`, made as in `references/realistic-people.md`; names in `draw_who.py` |
| mouths | `mouth.py` |

Why it is fast: the light of the room is worked out once; only every fourth picture is drawn whole; the ones between are looked up from their neighbours along the exact motion, and only
where the neighbours disagree is anything drawn again (`fill.py`, `make.py`).
