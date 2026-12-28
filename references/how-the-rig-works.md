# How the reference rig works, and what we do with it

Reference: `robin38n/human-muscle-rig` at commit `133c8157`. Code MIT, models CC BY 4.0, adapted from BodyParts3D (CC BY 4.0). Read in full
where it matters: decisions 04.2, 05, 09, 16, 17, 20, 22, 27, 43, 44, 45, `docs/INTEGRATION.md`, `rig/joints.yaml`, `rig/limits.yaml`,
the web viewer's `rig.ts` and `limits.ts`.

## Why it feels like a body

| Idea | What it does | Why it works |
|---|---|---|
| Joints are measured, not placed | Each centre comes from the bones themselves: the ball of the femur in its socket, the gap between two finger bones. Each axis is the line across the bone's own end. | A centre that is 1 cm off makes every bend shear the flesh. Measured ones never need repair. |
| Large bends happen in stages | Two in-between joints sit in the shoulder and hip, one in elbow and knee; each takes its share of the turn, and flesh is handed from one to the next. | Plain blending averages two far-apart turns and the limb collapses. Small steps cannot collapse. |
| Twist is handed along the limb | The forearm turns at the radius; flesh follows by where it lies between 10 % and 70 % of the way to the wrist. | That is what the two bones do. All the twist at the wrist gives the "sweet wrapper". |
| A raised arm moves the shoulder | Past 30 degrees the collarbone and blade take 36 % of the lift, in the directions bone pins measured, and the arm turns that much less. | Without it the shoulder tears or sinks when the arm goes up. |
| One field shares out the flesh | Weights spread from the bones through the whole volume, for all muscles together. | Neighbours get nearly the same weights, so they move together and do not cut through each other. |
| Limits are data, and they talk to each other | 20 rules: a straight knee holds the hip back, a hanging arm turns less, a fist takes away wrist bend. Sources are given for each. | A pose of allowed single angles can still be impossible. |
| Holds, and balance | Hands and feet are solved onto their places; the centre of mass must lie over the feet. | Weight is what the eye checks first. |
| Everything is measured | Each claim has a check over many poses. | A fix in one place cannot quietly break another. |

## What we keep

The joints and their measured centres, the in-between joints, the forearm twist, the shoulder chain, the riders that carry muscles across the
shoulder, the muscle and bone meshes with their weights, the limits with their rules, reaching by "the angles nearest to the pose's own",
centre of mass over the feet, and the habit of measuring. A pose is written in the same named angles, so its numbers mean the same here.

## What we change, and why

1. **The outside is a different skin.** We put both skins on the same joints in the same body and bent them. For keeping its volume theirs is just as good
   (worst case, both legs lifted 110 degrees: theirs -1.8 l of 62 l, MakeHuman's -2.1 l bare and -1.3 l with our corrections; elbows bent to 140: theirs -0.28 l,
   ours -0.34 l bare and -0.49 l corrected). What decided it: theirs is a shell of triangles, closed over lips and eyes with separate patches, so no mouth can open and no lid can
   close, and it has two fixed bodies. MakeHuman's CC0 body has clean four-sided faces with loops round eyes, mouth and joints, a mouth inside, and about 900 shape
   sliders. Under it lie the reference's real bones and muscles, fitted once.
2. **One smooth map for every body** (their decision 43, made general). The reference carries a man to a woman with one map without folds.
   Here every slider moves the skin; the same movement, continued smoothly through the inside, moves bones, muscles, teeth and joints. So a longer arm is a
   longer humerus with its joint, its biceps and its sleeve, and larger eyes get larger sockets.
3. **Lengths are turned at the real joints.** On top of the sliders each segment (every finger too) has a length and a thickness that stretch along the bone.
4. **Muscles push the skin.** Each muscle knows its path. Shorter path, thicker belly: the skin above rises by the same amount, less where fat lies between.
   Stretched tendons rise as ridges. The reference's strung muscles neither thicken nor thin, and it says so.
5. **Corrective shapes, judged again.** They rejected stored correction shapes because every app would need a driver and more data. We need close-ups, but stored
   shapes would be wrong for every new body. So we correct by rule instead: the skin's fine form is measured at rest and put back after bending, and the skin may not
   sink nearer to a bone than it lay. This costs a few milliseconds and holds for any proportions.
6. **A face that acts.** New joints for jaw, eyes, lids, brows, lips, cheeks and tongue, and facial actions named by what the muscle does.
7. **Toes, palm.** Each toe and the two outer hand bones get their own joints, so feet roll and hands cup.
8. **Movement, looks, hair, cloth, light, sound.** Not in the reference at all.
