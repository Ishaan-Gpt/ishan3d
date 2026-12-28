# Sources and licences

The parts below that come from others may be used commercially and passed on, each under its own terms. No scans of real people, no game models, nothing from an image generator. Every person is made up and an adult.

| What | From | Licence | Used for |
|---|---|---|---|
| Bones, muscles, tendons, their joints, weights and limits | [human-muscle-rig](https://github.com/robin38n/human-muscle-rig), commit `133c81575283693d818cd37014358005193359bb`, itself adapted from [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/) | models CC BY 4.0, code MIT | `kit/base/` (fitted into the skin, thinned), the angle names and limit rules in `rig.js` |
| Skin, mouth, shape sliders, face units | [MakeHuman](https://github.com/makehumancommunity/makehuman): only `data/3dobjs/base.obj` and `data/targets` | CC0 1.0 (`LICENSE.ASSETS.md`); its program code is AGPL and none of it is here | `kit/base/human.hm.gz` |
| Voice model | [Kokoro-82M v1.0](https://huggingface.co/hexgrad/Kokoro-82M), ONNX version with timestamps | Apache 2.0 | fetched by `voice.py`, not in the repository; the lines of the film were made with it |
| Pronouncing dictionary | [misaki](https://pypi.org/project/misaki/) 0.9.4, `us_gold.json`, `us_silver.json` | Apache 2.0 | fetched by `voice.py` |
| Face shape, skin layout and expressions of the realistic people | [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit), its light version | MIT (`films/licences/ICT-FaceKit-MIT.txt`) | `blender/data/` |
| 30 recorded moves | CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu | free for all uses, may not be resold on its own (`blender/moves/SOURCES.md`) | `blender/moves/` |
| Letters in the films | Patrick Hand, Inter | SIL Open Font License | `films/` |
| Everything else: engine, hair, clothes, places, bee, music, sounds | made for this skill, from numbers | code MIT (`LICENSE`), see `README.md` | |

One thing to know: the finished faces of the eleven film people (`blender/data/faces.npz`) were shaped with the help of one measurement, the average difference between women's and men's faces, taken from
seven heads of Microsoft Rocketbox (MIT). No Rocketbox model, texture or measurement file is in here, and new faces do not use it. More: `films/CREDITS.md`.

## Credit to give

Whoever publishes a film or picture made from this body names, where the credits are:

> human-muscle-rig © 2026 Robin Neubauer, licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Adapted from BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International (https://dbarchive.biosciencedbc.jp/en/bodyparts3d/).

For a film with the realistic people or the recorded moves also: "Face model: ICT-FaceKit, © 2020 USC Institute for Creative Technologies, MIT." and "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."

Changes made to it here: fitted to another skin, thinned, given to joints of any body, partly left out (eyes, hair, nails, skin).

Not a lawyer's opinion. Read the licences yourself before anything large.
