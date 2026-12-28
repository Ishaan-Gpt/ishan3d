# Sources and licences

All of it may be used commercially and passed on. No scans of real people, no game assets, nothing from an image generator. Every person is made up and an adult.

| What | From | Licence | Used for |
|---|---|---|---|
| Bones, muscles, tendons, their joints, weights and limits | [human-muscle-rig](https://github.com/robin38n/human-muscle-rig), commit `133c81575283693d818cd37014358005193359bb`, itself adapted from [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/) | models CC BY 4.0, code MIT | `kit/base/` (fitted into the skin, thinned), the angle names and limit rules in `rig.js` |
| Skin, mouth, shape sliders, face units | [MakeHuman](https://github.com/makehumancommunity/makehuman): only `data/3dobjs/base.obj` and `data/targets` | CC0 1.0 (`LICENSE.ASSETS.md`); its program code is AGPL and none of it is here | `kit/base/human.hm.gz` |
| Voice model | [Kokoro-82M v1.0](https://huggingface.co/hexgrad/Kokoro-82M), ONNX version with timestamps | Apache 2.0 | fetched by `voice.py`, not in the repository; the lines of the film were made with it |
| Pronouncing dictionary | [misaki](https://pypi.org/project/misaki/) 0.9.4, `us_gold.json`, `us_silver.json` | Apache 2.0 | fetched by `voice.py` |
| Everything else: engine, hair, clothes, places, bee, music, sounds | made for this skill, from numbers | | |

## Credit to give

Whoever publishes a film or picture made from this body names, where the credits are:

> human-muscle-rig © 2026 Robin Neubauer, licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Adapted from BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International (https://dbarchive.biosciencedbc.jp/en/bodyparts3d/).

Changes made to it here: fitted to another skin, thinned, given to joints of any body, partly left out (eyes, hair, nails, skin).

Not a lawyer's opinion. Read the licences yourself before anything large.
