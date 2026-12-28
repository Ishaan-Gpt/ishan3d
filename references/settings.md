# The settings file of one person

`people/NAME.json`. Leave out what you do not need. Everything is relative to an average adult; one file works for the body, the bones and muscles inside, the clothes and the hair.
Try a change without touching the file: `python new.py test --from maya --set body/weight=.7 --force`, then `python sheet.py test --quick`.

## body

| Word | Values | What it does |
|---|---|---|
| `sex` | 0 woman .. 1 man | anything between is allowed |
| `age` | 18 and up | build, posture of the flesh, face |
| `height_cm` | e.g. 168 | the finished height, whatever else is set |
| `muscle`, `weight` | 0..1, .5 average | over the whole body |
| `bust`, `firmness`, `proportions` | 0..1 | |
| `ancestry` | `{caucasian, african, asian}` | any mixture |
| `lengths` | 1 = as it is | along the bone: `neck spine upper_arm forearm hand thigh shin foot head` `thumb index middle ring little` `fingers toes` |
| `thickness` | 1 | across the bone, same names |
| `sizes` | 1 | that part and everything beyond it: `head`, `hand`, `foot`, single fingers |
| `eyes` | `size height width depth apart tight` | the socket grows with the eye. `tight` (0..1) keeps the room for it close to the eyes |
| `sliders` | -1..1 | see below |
| `left`, `right` | sliders | one side only, for a face that is not a mirror |
| `asymmetry` | 0..1 | natural unevenness of face and expression |
| `expressive` | 1 | how far the face moves |
| `expression` | `{smile: 1.4, ...}` | strength of single expressions for this person |
| `sculpt` | list | soft pulls anywhere, see below |

`left_` or `right_` before a name in `lengths`, `thickness`, `sizes` changes one side: `{"left_index": 1.1}`.

**Sliders in plain words**: `shoulders.width chest.width chest.depth chest.muscle back.muscle torso.v_shape waist.width hips.width hips.depth hips.round neck.width neck.length belly.fat
buttocks.fat upper_arm.fat forearm.fat thigh.fat calf.fat shoulder.muscle upper_arm.muscle forearm.muscle thigh.muscle calf.muscle wrist.width ankle.width fingers.spread
bust.size face.fat face.age chin.double`

**The face**, as `part.word`:
- `head`: age angle back-scale-depth fat scale-depth scale-horiz scale-vert, and shapes `oval round square rectangular triangular invertedtriangular diamond`
- `forehead`: nubian scale-vert temple · `eyebrows`: angle trans · `cheek`: bones inner volume trans · `chin`: bones cleft height jaw-drop prognathism prominent triangle width
- `nose`: base compression curve flaring greek hump nostrils-angle nostrils-width point point-width scale-depth scale-horiz scale-vert septumangle volume width1 width2 width3
- `mouth`: mouth-angles mouth-cupidsbow dimples laugh-lines lowerlip-height lowerlip-volume lowerlip-width philtrum-volume scale-depth scale-horiz scale-vert upperlip-height upperlip-volume upperlip-width
- `eyes`: eye-bag eye-corner1 eye-corner2 eye-epicanthus eye-eyefold eye-height1 eye-height2 eye-height3 eye-push1 eye-push2 eye-scale eye-trans
- `ears`: ear-flap ear-lobe ear-rot ear-scale ear-shape-pointed ear-shape-round ear-wing · `neck`: scale-depth scale-horiz scale-vert

A word that does not exist stops with the list of near ones.

**Sculpt**: `{"at": "nose_tip", "r": 1.2, "move": [0, .1, .2], "scale": 1.2, "mirror": true}`. Lengths are in distances between the eyes. Places:
`nose_tip nose_root lip_mid chin brow_mid crown forehead ear_l eye_out_l cheekbone_l jaw_corner_l mouth_l nostril_l heel_l toe_tip_l fingertip_l`, or `[x, y, z]` from the point between the eyes.
Bones, joints and clothes come along.

## look

- `kind`: `real` (skin with light under it), `cel` (drawn: flat tones and ink), `clay`. For the clean 3D and family-film looks use `real` with `skin.smooth` near 1 and few `pores`.
- `skin`: `tone lip scalp red pores oil under spots freckles:[strength, number, size] makeup:[cheeks, lids, lips, liner] smooth beard blush`; drawn also `shade rim rimK edge flush`.
- `eyes`: `color outer inner white iris pupil veins simple`; `simple` 1 is a clean painted iris. `teeth`, `evenTeeth`. `line`: the ink colour of a drawn person.

## hair

`kind`: `strands` (real hairs) or `locks` (solid tufts, for drawn and clay). `count guides seg width`; `length: {top, side, back, front}` in cm; `part` (place of the parting, null for none), `lift`, `clump`, `frizz`, `layers`,
`curl: {r, pitch, from, loose}` in mm, `puff`, `sweep: [x, y, z]`, `back` (combed back), `wind`, `stiff`, `root`, `tip`, `spec`. `faceFree` 0..1 keeps strays off the face, `faceWide` 1 the temples too.
Hair is `[..]` or one block. `brows` and `lashes`: `mode` `hairs` or `band` (one drawn shape), `thick tail raise root from peak to`; `null` for none.

## clothes

A list, inner pieces first. All are cut from this very body, so they fit any build.

| `kind` | Main words |
|---|---|
| `shell` | shirts, sweaters: `cover: {torso: [from, to], arm, neck, crew}` (arm 1 = elbow, 2 = wrist), `ease` mm off the skin, `loose: {torso, arm}`, `folds`, `drape`, `creases`, `tuck` |
| `trousers` | `waist`, `leg` (1 knee, 2 ankle), `loose: {torso, leg, flare}`, `creases` |
| `collar` | `profile`: list of [height, mm off the neck]; roll necks and neckbands |
| `coat` | `len`, `belt`, `button`, `creaseLine` |
| `scarf` | `len`, `width`, `stripe`; its end can be held (`pin` in a film) |
| `dungarees`, `shoes`, `hoops` | `shaft`, `sole`, `r` |

Every piece: `tone`, `tone2`, `fabric` (`cotton rib knit wool`), `scale`, `fuzz`, `rough`; drawn also `shade`. `clothRoom` (metres, on the person) keeps hands clear of loose clothes.

## way of moving

`style`: `lag` (delay along the body), `swing` (arms), `sway`, `blink`, `stance` (weight on one leg, -1..1), `shrug`, `slump`, `hold` (2 = moves on twos). `mood`: a face that is always there, `{"smile": .3}`. Clay is held on twos by itself.
