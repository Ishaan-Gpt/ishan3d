# Sets and props for the short (Blender 5.3 / bpy, Python 3.13, needs numpy + scipy)
Metres, Z up, 24 fps. All made in code here, nothing downloaded, so nothing needs a licence.
Use from Python (best, the chair needs it):

    import sys; sys.path.insert(0,'films/stuck-by-the-nose/src/sets')
    import wl, office, chair, ring
    s=wl.reset(); office.build(); ch=chair.build(); r=ring.build()

`wl.reset()` empties the file. With your own scene open, call `wl.setup()` for the render settings instead.

## chair.py  READY
- Root empty `chair` at the floor, middle of the seat. The seat faces -Y, the net back is at +Y. Move and turn the root only.
- Seat top z 0.51. Top rail z 1.075-1.09. Caught hole x 0, z 1.024, about 5 cm under the rail, so eyes sit just over the rail.
- Names: collection `chair`, root empty `chair`, groups `chair_back`, `chair_seat`, `chair_base` (empties with their parts under them), `chair_mesh` (the net), `wheel_1`..`wheel_5` (on the caster pivots), `anchor_nose` (outer +Y face of the net, on the caught hole).
- The net is six-sided cells 11 mm across, thread about 1.9 x 1.4 mm. Pale mint, dark frame. The top 5 cm sit 45-50 mm under the rail.
- Do not bend the net by hand: it is solved as real elastic, in any direction, and slides over the rail.
- `chair_hook` (empty) is the caught point. Move it, keyframe it or constrain it. `ch.hook['grip']`: 1 caught, 0 let go. Key with `ch.grip(frame, 1 or 0)`.
- `ch.pull(frame, (0,.8,.6), .10)` keys a 10 cm pull out from the back and up (she stands at +Y). (0,-.8,.6) is over the rail towards the seat. Good up to about 14 cm.
- After animating: `ch.bake(first, last)` solves the net (about 0.35 s a frame) and writes a cache in the folder for temporary files. Bake again on each machine and after every change. `ch.pose()` for one still.
- `chair.build(detail='hero')` for shots closer than about 25 cm, 'std' otherwise, 'lite' for background chairs.
## ring.py  READY
- `r.root` = centre of the open gold hoop, 11 mm across. The hoop lies in its own YZ plane: `RING_nose` end (-Y) goes in the edge of the nostril, `RING_catch` end (+Y) holds the thread.
- It is a side (nostril) hoop. With her standing at +Y turn `r.root` 180 degrees about Z. Parent `r.root` to the head bone, then `r.catch(ch)`: the chair's hook now follows the nose.
- `r.center_for(ch,(0,-.08,.05))` gives the ring position for that pull if the ring leads.
- Shape key `open` 0-1 = bent open by the pliers.
## office.py  READY
- 9 x 7.2 x 2.95 m, chair spot at the origin. `office.build()`, lights included.
- Purple panelled wall is at +Y (behind her), cream wall with pinboard and door at -Y, windows on -X, coffee corner on +X. Clear floor about 4 x 4 m in the middle.
- Hide the wall the camera stands behind: collections `office_wall_N` (+Y), `_S` (-Y), `_E` (+X), `_W` (-X). Also `office_ceiling`, `office_desks`, `office_lights`, `office_outside`.
- `standing_desk` is its own collection inside: parent empty `standdesk` at (2.75, 1.75), top z 1.05, user faces -Y. Move the empty.
## van.py  READY
- `v=van.build()`: origin on the ground under the rear bumper, nose to +Y, load floor z 0.60, 1.90 wide and about 1.70 high inside, bench across the front of the load space facing -Y (seat top about 0.47 above the floor, behind y 2.3). The chair fits standing at local (0, 0.95, 0.60) with the bench free for three.
- `v.doors(0..1)` turns both rear doors, or key the empties `van_door_L` / `van_door_R`. Move the empty `van`. Body is `van_body`, wheels are `van_wheel_*` (turn about X).
## station.py  READY
- `station.build()`: apron clear round the origin, building front at y=+6 facing -Y, one fire engine in the left bay, the right bay open with gear lockers. Street at y about -15, houses, trees and hills all round, so any camera direction works. Brings its own sky and sun (`station_lights`).
- Office and station each set the world light, so build only the one the shot needs.
## tools.py  READY
- `tools.pliers()`, `cutters()`, `ladder()`, `axe()`, `chainsaw()`, `helmet()`, `cap()`, `pen()`, `butter()`, `belt(path)`: one collection and one root empty each, same name. Origin at the hand.
- Pliers: 15 cm, jaws to +Y; turn `pliers_half_L` / `_R` about Z, 0 is shut. Cutters: 85 cm; same with `cutters_blade_L` / `_R`. Helmet and cap face -Y.
- `belt(path)` follows any list of points, so run it across her lap or the chair.
## Render cost
- 4 CPU cores, 432x768, 16 samples, denoised: office about 14 s a frame, net close-up about 6-10 s.
- Station wide with van, 432x768, 12 samples: 8 s. Van alone: 5 s. Chair in 'hero' detail: 14 s.
