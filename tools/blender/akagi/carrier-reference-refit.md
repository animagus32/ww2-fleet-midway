# Midway Carrier Detail Revisions

**English** | [中文](carrier-reference-refit.zh-CN.md)

## Akagi's outboard masts

The topmost photograph on the NOAA page, taken in the summer of 1941 from above the starboard side, separates the silhouettes of the flight deck, the port island and the outboard fittings. The wreckage model further down the page confirms which side the island stood on; the remains after the damage serve only as corroboration of the position. The Japanese Navy photograph of April 1942, taken from an aircraft just off the deck looking aft, explains the change best: on the left of the frame are two lowered starboard masts, extending horizontally outboard from the deck edge, each with a short vertical post at its end. Plate 70 of the Hasegawa scale model adds the high oblique angle, where the tapered framework and the end stanchions can be seen. [NOAA Akagi survey](https://oceanexplorer.noaa.gov/photogrammetry/akagi/) · [Japanese Navy photograph, April 1942, page 24 of the Wu Naval & Maritime History Museum album](https://commons.wikimedia.org/wiki/File:AkagiDeckApril42.jpg) · [Hasegawa finished model, close-up from above](https://schizophonic9.com/re3/hasegawa_akagi_f070.jpg)

Each outboard mast of the original model already had two upper chords. This round adds a lower chord, diagonal braces on both sides and a short transverse frame at the end, between the same base and mast head, and keeps the open gaps between the truss members. The four masts on each side keep the fore-and-aft stations of the existing model. The distant photograph cannot place the eight outboard masts one by one; the number of bays at each station, the end dimensions and the symmetric treatment of the two sides are reconstruction inferences. The photographs are for comparison only; the web page does not embed them.

## Yorktown CV-5's lowered wind baffles

Figure 6 of the *Booklet of General Plans*, revised in February 1940, is a plan view of the flight deck. Two places on the plan are marked **WIND BAFFLE**, one immediately forward of the forward elevator and the other near the forward end of the island. Both baffles run across the deck, with narrow strips inside arranged fore and aft. They are positioned in the existing model by the forward elevator, the bow end and the deck edge line, leaving a clearance for the edge catwalk. 80-G-312018 of 4 June 1942 was taken beside the forward elevator, where the longitudinal seams of the lowered metal plates are visible nearby. The photograph can only check the forward appearance. The form of the second baffle at Midway follows the 1940 general plan; the number of baffle slats, their colour and the width of the joints are approximations at exhibit scale. [Ship general plans index, search CV-5](https://legacy.maritime.org/doc/plans/index.php) · [Scan of the same edition, page 6](https://www.navsource.net/archives/02/020574.pdf#page=6) · [US Navy 80-G-312018](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-312018.html)

## Viewing and rebuilding

The comparison images come from the GLB loader of the exhibit. Each row locks the orthographic camera, the materials, the lighting and the frame. The first row shows the head and the braces of Akagi's starboard outboard masts, the second the clearance between Yorktown's forward elevator and the wind baffle, and the third looks down on the position of both baffles on the whole flight deck. [Before-and-after comparison from the same camera position](fleet-detail-refit/carrier-reference-comparison.jpg)

Both detail sets use static local coordinates, and their root objects in the project are `Deck • gentle pitch and roll` and `USS Yorktown • CV-5`. Akagi keeps `detail_ship.glb`, Yorktown `detail_yorktown_island.glb`. The midships elevators of both ships keep the original moving-parts layer, and the wind baffles lie outside the elevator travel of Yorktown. Some static bridge objects in the old project predate the detail version used by the original web page; this round synchronised the current detail generators of both ships inside the project.

The old and new web files were checked one by one by material and triangle: the original 11,936 triangle vertices of Akagi match exactly, and 3,520 new ones are distributed over the outboard masts. All of Yorktown's original 15,452 triangles match, and after compression and requantisation the largest deviation of the corresponding vertices is 4.5 mm. 1,668 new triangles are distributed over the two wind baffles. The original material parameters of both runtime models are unchanged.

Run the following commands from the project root, writing to a separate directory. The second step compresses the original additional layer of Yorktown with the same parameters. Akagi publishes the uncompressed `detail_ship.glb` produced by the first step.

```sh
rtk blender -b tools/blender/akagi/fleet-detail-refit/midway-fleet.blend --python-exit-code 1 \
  -P tools/blender/akagi/fleet-detail-refit/refit_carriers.py -- /tmp/midway-carriers /tmp/midway-carriers/midway-fleet.blend
rtk gltfpack -i /tmp/midway-carriers/detail_yorktown_island.glb \
  -o /tmp/midway-carriers/detail_yorktown_island_packed.glb -cc -km -vp 19 -vn 12
```
