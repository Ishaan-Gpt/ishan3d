# Stuck by the nose: its code

32.7 seconds, 981 pictures, 720x1280. The film is `stuck_by_the_nose.mp4`, the story `SCRIPT.md`, every beat with its times, contacts and camera `BEATS.md`; how it came about: `../HOW_THEY_WERE_MADE.md`.

**For a new film start from `../the-last-pickle/`**, which is newer, simpler and about five times faster a picture. Look in here for what only this film has: the chair with its elastic net, the ring, the office, the van, the fire station, tools, seven people
holding and pulling each other.

> Picture 20 of the first take was drawn again from these files and matches the film, apart from the hair: its own movement was worked out strand by strand and saved (59 MB), which is not in here, so the hair keeps its shape and follows the head. The other takes were not drawn again.

```bash
python prepare.py ~/nose maya
```

makes the woman and lays everything out in `~/nose`. The other people of a take the same way: `maya,argyle,bald,pink` for the office, `maya,cutters,ladder,chief` for the station. Needs what `references/realistic-people.md` lists, and `opencv-python-headless`.

One picture, from inside `~/nose` (on Windows set the four variables first):

```bash
NOSE=$PWD F0=0 F1=30 ONLY=W python film/src2/draw.py s1 try --cast full --mode cy --list 20 --size 360x640 --spp 8 --blur .25
```

`F0`, `F1`: the pictures the net is worked out for, with a little run-up. `ONLY`: who is on stage. A rough grey version of any take: leave out `--cast full --mode cy`.

| Take | Pictures | Place | `ONLY` |
|---|---|---|---|
| `s1` | 0-82 | office | `W` |
| `s2` | 83-254, 255-431, 432-536 | office | `W`, then `WABP` |
| `s3` | 537-601 | van | |
| `s4` | 602-640 | fire station | |
| `s5` | 641-887 | fire station | |
| `s6` | 888-980 | office, standing desk | |

`W` the woman, `A` argyle, `B` bald, `P` pink, `C` cutters, `L` ladder, `H` chief. Motion blur: .25 for `s1`, `s2`; .17 for `s3`, `s6`; .2 for the rest. A finished picture was 720x1280 with 10 samples, about a minute.

When all pictures are drawn into one folder: `python film/src2/sound3.py`, then `python film/src2/final.py film.mp4 --dirs FOLDER`.

## Where things are

| In `src/` | In `~/nose` | What |
|---|---|---|
| `film/` | `film/src2/` | takes, camera, net and ring, light, grade, joins, captions, sound |
| `sets/` | `world/` | chair, ring, office, van, station, tools; how to use each: its `README.md` |
| `acting/` | `asrc/` | the solver that made people hold, pull and walk |
| `play/` | `perf/` | the finished acting, one file a beat and person |
| `audio/` | `audio/` | the voice and the time of every word |

## Loading a person
    d=np.load(f); rig=...; rig.location=(0,0,0)
    for i,f_ in enumerate(d['frames']):
        for b,q in zip(d['bones'],d['quat'][i]): pb=rig.pose.bones[b]; pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=f_)
        rig.pose.bones['mixamorig:Hips'].location=d['hips'][i]
    face_<shape>: ARKit shape values, blinks and lids included; the eye bones are in quat.
Extra: palmL/palmR (place of the palm), holdL/holdR (1 while that hand holds), plantedL/plantedR (1 while that foot stands).

## Chair, net and props: `<beat>_chair.npz`
frames, root (4x4 of the empty `chair`), hook (world place of the pulled net point = the ring), grip (1 caught, 0 free), prop_<name> (4x4, or a number per frame).
The chair and the bodies were solved together, so where bodies move the chair (b01, b06-b09, b11-b13, b15-b16, b19) the chair and the hook come from here. 
- pen b03-b05 (on the seat, back corner at picture left), butter b10-b11 (in P's right hand all the time), van b12-b14 (root at (0,1.35,-.60), turned half round: load floor is z 0, sill at y 1.35, street z -.60), belt_chair and belt_back (where the buckle in the hand is), cutters + cutters_open (degrees each blade turns out), ladder, pliers + pliers_open.
- b21: she stands at (0,.42), hands on a keyboard at about (0,.03,1.07); move the desk there or move everything together.

## Contacts (seconds), calm version
| Beat | Hand | On what | From - to |
|---|---|---|---|
| b01-b02, b06-b19 | maya both | the two sides of the chair's back, z .985 | b01-b02 all; b06 - 27.6 |
| b03-b05 | maya left | same place, left side | from 3.02 |
| b03-b05 | maya right | round the outside of the back, fingertips on the seat, pen 4.44, pushes 4.56-4.82; back on the side of the chair | 3.60-7.26; from 7.76 |
| b07-b11 | argyle right / left | edge of the back z .86 / behind it z .70 | 11.35 / 11.80 - end |
| b08-b11 | bald right / left | top / side of Maya's head | 12.42 / 12.46 - end |
| b10 | pink right | butter, small rubs on the nose | 14.98-15.55 |
| b12 | bald | left hand on the chair's edge | - 18.06 |
| b13 | argyle | right: lap belt 18.42-19.02; then both on the frame | from 19.46 / 19.20 |
| b15-b20 | cutters | rear and top handle | all |
| b15-b20 | ladder | ladder on the shoulder, both hands | all |
| b15-b20 | chief left | pliers; at the ring 26.94-27.32 | all |
| b17 | chief right | lifted calm hand, touches nothing | 25.12-25.40 |
| b20 | maya right | feels her nose | 28.56-29.10 |
| b21 | maya | keyboard to 31.6; right thumb and finger on her nose from 32.26, left on the desk from 31.96 | |

