# Joint ranges

The mesh already held a full and a normal range for 72 joints and 21 rules that tie joints together (straight knee holds the hip back, shoulder blade goes with the arm, a fist takes away wrist bend). The films never read them. rules.py now does, for every move, by default. Inside the normal range nothing changes. Past it the turn is softened and never passes the full range.

Degrees. "Mesh" is full (normal). CDC is the measured mean of healthy adults aged 20 to 44, men / women (Soucie et al.). AAOS and the Australian DVA table are clinical reference values.

| Joint | Mesh | CDC | AAOS | DVA | Used here |
|---|---|---|---|---|---|
| Wrist back | 115 (60) | - | 60 to 70 | 60 | 85 (65), the mesh's 115 was too loose |
| Wrist forward | 90 (70) | - | 60 to 80 | 70 | 90 (75) |
| Wrist sideways, little finger / thumb side | 40 / 25 (30 / 15) | - | 30 / 20 | 30 / 20 | 40 / 25 (30 / 20) |
| Forearm turn, whole | 180 (150) | 162 / 173 | 160 to 180 | 160 | 180 (150) |
| Elbow bend | 150 (140) | 145 / 150 | 140 to 150 | 150 | 150 (145) |
| Arm lifted | 180 (165) | 169 / 172 | 180 | 150 | 180 (165) |
| Hip bend | 150 (120) | 130 / 134 | 120 | 100 | 150 (120) |
| Hip back | 30 (15), as the linked rule sets it | 17 / 18 | 20 | 30 | the mesh's |
| Knee bend | 160 (140) | 138 / 142 | 135 | 150 | 155 (140) |
| Foot up / down | 40 / 60 (20 / 45) | 13 / 55, 14 / 62 | 20 / 50 | 20 / 40 | 40 / 70 (20 / 50): mean women reach 62, standing weight bends an ankle further up |
| Neck turn, each side | 84 (61) | - | - | 80 | the mesh's |
| Back turn, each side | 45 (30) | - | - | 30 | the mesh's |

Age: arm lift loses 5 (men) or 6 (women) degrees every ten years after 55 and hip bend 6 or 7 (Stathokostas et al. 2013, 436 people aged 55 to 86). Knee, ankle, elbow and forearm lose what CDC measured between 20 to 44 and 45 to 69, carried on for older people. Neck and back: a quarter less at 85 is my own setting, no measured table was used. Body weight does not change the ranges yet.

Which joints are linked in rules.py: thigh with knee, hip turn with hip bend, ankle with knee, elbow with lifted arm, wrist with fist and wrist bend with wrist tilt, arm turn with arm lift, collarbone and shoulder with arm lift. The turn of the forearm is shared along its length by the film's own twist bones. Fingers: ranges are listed and measured but not enforced, because the hand shapes are set by hand.

Sources: archive.cdc.gov/www_cdc_gov/ncbddd/jointrom, physio-pedia.com/Range_of_Motion_Normative_Values (AAOS), clik.dva.gov.au table 3.5.1, pmc.ncbi.nlm.nih.gov/articles/PMC3703899.
