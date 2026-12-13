# Moving Parts of Ships and Aircraft in the Two Exhibits

**English** | [中文](README.zh-CN.md)

The aircraft details below document an earlier edition. All five current Midway web aircraft use the [Sketchfab build](../akagi/README.md) with moving parts embedded in each model.

After a visitor picks an exhibit in the Midway exhibit, "Inspect part" moves the camera close to the hinge; drag the travel slider and select "Inspect part" again to restore the action of the scene that instance belongs to. The Nautilus is submerged by default; click "Surface view" to inspect the waterline, the fairing and the foredeck. The periscope slider travels from extended to retracted. In the harbour exhibit, pick "May reinforcements" first to inspect the crane hook and the boats separately. The Denmark Strait exhibit uses the same part selection and the same slider. When the system "Reduce motion" is enabled, both exhibits start paused.

## Nautilus

Two original photographs from Mare Island dated 15 April 1942 constrain the low afterdeck, the height of the bow above the water, the length of the fairing and the relative position of the openings. The model keeps the existing fore-and-aft drop of the upper edge of the fairing, adds the eyebrows of the lookouts, the feet of the ladders, the periscope heads and their fixed sleeves, and runs the outer bow plating back continuously into the round hull. Wet wood reflects more softly than the painted outer plating, and the optical glass and the exposed sleeve metal each use their own material. The colour values, the boat bottom that the photographs do not show, the section of the after rudder and the spacing of the shaft brackets are all appearance inferences. The surface view and the underwater view share this mesh and these parts; only the viewing environment, the camera position and the attitude of the hull in the waves change between them. The two originals are embedded with the single-file exhibit. [US Navy 19-N-29177](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/n20000/n29177c.htm) · [US Navy 19-N-29179](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/n20000/n29179c.htm)

## Ships and Aircraft

| Exhibit | Modelling and motion |
| --- | --- |
| Akagi, Yorktown | Both ships use the centre elevator, clear of the wheel-stopping positions. The deck is cut along the existing border, keeping the original planking, the tyre marks, the paint and the texture coordinates. The platform carries a floor and a thickness, and the well walls and rails are fixed to the hull. On a deck launch the platform returns flush. |
| Haruna, Arashi, Nowaki, Northampton, Hammann | Fixed brackets, shaft bosses, propellers and moving rudders are placed from the sternpost and the hull section of each exhibit mesh. Arashi and Nowaki keep the stern shape of their class. The blade form, the thickness of the rudder, the positions of the shaft brackets and the demonstration angles are inferred from the visual clearances. |
| Hood, Prince of Wales, Prinz Eugen, Bismarck | Each keeps its own stern shape, its bottom paint, its shafting and its number of rudders. The rudder blade and its turning axis are modelled separately, and the fixed bearing moves with the hull. In the replay the rudder angle follows the heading of the exhibit track. |
| LST-1, the cutters and the wooden boats | The two doors of the LST-1 first swing open about their own hinges, then a fixed-length ramp is lowered; the inner plating, the stiffeners, the sills and the ramp thickness of both doors can be inspected at the bow. The cutter hook and the rope length are linked, and the two boats rise and fall slightly in different phases. The May reinforcements and the December LST-1 belong to separate scenes. |
| The five Midway carrier types | Paint, fabric, canopies and sealing edges are separated. The ailerons and the elevators are cut out of the original wing and tail meshes. Each of the five keeps its own outline, its recognition markings and the corrugations of the TBD. The perforated panels of the SBD follow the wing when they are opened, revealing a dark red inner face and the walls of the holes. |
| Walrus, Ar 196 | The rudder, elevator and propeller use geometry from each Sketchfab source. The Walrus keeps its original textures. The Ar 196 uses three base colours and representative German markings. The comparison plates and timings below document the earlier locally built aircraft. |

The photo index of the ship and aircraft subtypes is kept with the original project. The elevator travel, the rudder angles, the propeller speeds and the crane hook motion are animation values set for close inspection. The deck wheel stops, the boat positions and the lighting belong to the exhibit staging. [Midway item-by-item historical record](../akagi/fleet-detail-refit/historical-review.md) ([中文](../akagi/fleet-detail-refit/historical-review.zh-CN.md)) · [Denmark Strait item-by-item historical record](../denmark/README.md) ([中文](../denmark/README.zh-CN.md)) · [LST-1 bow photographs](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/sh-usn/usnsh-l/lst1.htm)

## Editing and rebuilding

- The Midway moving parts project (`midway-moving-parts.blend`) is split into scenes per exhibit. Both the fixed reference shells and the selectable moving geometry are in the scenes. Selecting "sub" opens the separate rudder blade, propeller, periscope tube and lens of the Nautilus for editing. Frames 1 to 145 can be previewed. The wheel stops, the crew and the environment of the web page still come from the exhibit assembly.
- The harbour and landing ship project (`harbour-exhibits.blend`) holds the May reinforcements and the December LST-1. The LST-1 keeps segmented keyframes for the two doors and the ramp, plus three cameras.
- The Denmark Strait project (`../denmark/denmark-fleet.blend`) contains the four ships and the two aircraft. The rudder axes, the textures and the preview keyframes of each can be edited.

Run from the repository root. Uses Blender 5.3, Node and gltfpack 0.24. The example below takes the absolute path of gltfpack from PATH.

```sh
rtk blender -b --factory-startup --python-exit-code 1 -P tools/blender/articulation/build.py -- "$(command -v gltfpack)"
rtk blender -b --factory-startup --python-exit-code 1 -P tools/blender/articulation/shore.py -- "$(command -v gltfpack)"
rtk blender -b --factory-startup --python-exit-code 1 -P tools/blender/denmark/build.py
rtk blender -b tools/blender/articulation/midway-moving-parts.blend --python-exit-code 1 -P tools/blender/articulation/verify_sterns.py
rtk make check
rtk make exhibits
```

The Midway rebuild takes the standard-scale GLB already in the repository and the airframe detail layer as its input. The reader decodes the indices, the metric coordinates, the split normals, the original textures and the UVs. Blender generates the fixed edges, the moving geometry and the replacement list for the original triangles. The publishing layer uses `-kn -km -ke` to keep the named nodes, the materials and the custom properties; the browser checks the original face count when it assembles the template and then replaces the matching indices. The Denmark Strait models are exported directly from each ship and aircraft source mesh. The dimensions are in metres, and the moving axes follow the Y-up convention in the GLB. [Midway rebuild script](build.py) · [Denmark stern surface split](../denmark/hinges.py) · [Web page attitude evaluation](../../../lib/exhibit-parts.mjs)

## Comparison plates

Each plate carries front, side and top views and close-ups of the parts before and after the change, plus frames of the web slider at 0%, 50% and 100% of the travel. The close-ups before and after use the same camera position, the same lighting and the same background. The old model of the Nautilus is also framed in the same surface environment so that the outlines can be compared directly.

| Category | Plate |
| --- | --- |
| Nautilus | [Surface profile, fairing and underwater stern](../../../runtime/fleet/exhibit/nautilus-comparison.jpg) · [Hull and five sets of motion](comparisons/sub.jpg) |
| Midway carriers | [Akagi](comparisons/ship.jpg) · [Yorktown](comparisons/yorktown.jpg) |
| The other Midway surface ships | [Haruna](comparisons/haruna.jpg) · [Arashi](comparisons/arashi.jpg) · [Nowaki](comparisons/nowaki.jpg) · [Northampton](comparisons/northampton.jpg) · [Hammann](comparisons/hammann.jpg) |
| Denmark Strait ships | [Hood](comparisons/hood.jpg) · [Prince of Wales](comparisons/wales.jpg) · [Prinz Eugen](comparisons/eugen.jpg) · [Bismarck](comparisons/bismarck.jpg) |
| Reinforcements and landing ships | [Cutters and the inshore boats](comparisons/midway.jpg) · [LST-1](comparisons/lst1.jpg) |
| Midway aircraft | [F4F-4](comparisons/wildcat.jpg) · [A6M2](comparisons/zero.jpg) · [D3A1](comparisons/val.jpg) · [SBD-3](comparisons/dauntless.jpg) · [TBD-1](comparisons/devastator.jpg) |
| Denmark Strait aircraft | [Walrus](comparisons/walrus.jpg) · [Ar 196](comparisons/arado.jpg) |

## Verification record

Twenty-one exhibits were switched through in a 1100 × 740 desktop viewport and a 390 × 844 emulated touch viewport in Chrome. Thirty-nine groups of parts were picked one by one, and the two ends and the midpoint of the slider were checked. The submarine view keeps its play, pause and sound switches. After a Midway match had finished, it was stepped from second 8 back to second 3 and again to second 8, and the positions and the quaternions of the instance parts matched. The Denmark replay was paused at minute 11.5, the speed was changed and it was jumped to minute 2 and returned, and the same poses resulted.

All three native projects were reopened and the timeline advanced. For the propellers and rudders of the Nautilus and of the five Midway surface ships, 73 poses were taken on the native timeline, and the propeller blades, the rudder blades and the fixed hull bottom were checked one by one with a mesh intersection test. Three offline HTML files were opened from local files in Chrome in offline mode, the parts could be operated, and the two Denmark pages could link to each other. The 10 images and 19 audio clips of the Midway information page, and the 12 information images and two exhibit audio clips of the Denmark exhibit, were all decoded. The project tests passed with 6 Python tests and 79 Node tests.

### Load time and frame cost on the same machine

Apple M5, Chrome desktop, Metal, 1100 × 740, pixel ratio 1. Both versions use the local HTTP static server, the same exhibit camera positions and the same angles. Each time the page was opened in a fresh browser context and the order of the versions was rotated. The load time is counted from the navigation to the moment the exhibit is usable. The frame cost includes the draw and a WebGL single-pixel synchronous readback; 4 frames are warmed up, the median of the next 12 frames is taken, and then the median of three measurements is taken. The figures fluctuate with the browser cache, the shader compilation and the system load. The phone interaction uses touch emulation, and all the timings in the table come from the desktop.

| Exhibit | Load before / after (ms) | Frame cost before / after (ms) |
| --- | ---: | ---: |
| Nautilus | 394 / 430 | 1.55 / 2.25 |
| Akagi | 1933 / 1959 | 6.70 / 12.75 |
| Yorktown | 1434 / 1386 | 7.85 / 7.10 |
| Haruna | 821 / 853 | 3.75 / 3.70 |
| Arashi | 728 / 771 | 4.25 / 3.20 |
| Nowaki | 758 / 737 | 2.60 / 2.65 |
| Northampton | 743 / 744 | 3.00 / 2.80 |
| Hammann | 731 / 715 | 2.70 / 2.65 |
| LST-1 | 354 / 297 | 3.25 / 3.15 |
| Harbour, May reinforcements | 812 / 813 | 2.40 / 2.85 |
| F4F-4 | 395 / 362 | 3.50 / 2.15 |
| A6M2 | 349 / 360 | 1.85 / 1.85 |
| D3A1 | 381 / 383 | 3.25 / 3.65 |
| SBD-3 | 384 / 358 | 1.90 / 2.00 |
| TBD-1 | 386 / 385 | 2.00 / 2.20 |
| Hood | 169 / 170 | 3.20 / 3.35 |
| Prince of Wales | 246 / 242 | 7.15 / 6.85 |
| Prinz Eugen | 215 / 256 | 6.50 / 6.05 |
| Bismarck | 209 / 221 | 6.65 / 6.70 |
| Ar 196 | 157 / 169 | 3.45 / 4.80 |
| Walrus | 177 / 176 | 3.50 / 3.50 |

The Akagi task force showed the largest spread over the three rounds. Repeated on its own for five rounds with the order alternated, the median load before and after the change was 2034 / 2148 ms and the median synchronous frame cost was 6.75 / 7.40 ms. The draw calls at the same camera position rose from 364 to 406. The table above keeps the results of the first three rounds.

### Akagi task force frame cost retest

This run took the version with the existing deck refinements and the moving elevator as the baseline. Both versions use the dusk lighting and keep the camera position of the previous run, aiming at the Akagi local coordinate `(0, 4, 0)`, with the camera offset from that point by the world coordinates `(167.04, 52.2, 234.9)` and a vertical field of view of 36°. Apple M5, Chrome 158, Metal, desktop viewport 1100 × 740, pixel ratio 1. After the refined parts had finished loading, six rounds were measured with the order alternated; each round warms up 24 frames and then takes the median of 48 frames, and the table lists the median of the six rounds. The sailing advances from second 0 in steps of 1/30 second with the camera following the ship, and the timing covers the attitude update, the shadow redraw, the render and the single-pixel synchronous readback. When paused, the same camera position is redrawn repeatedly.

| Metric at the same camera position | Before | After | Reduction |
| --- | ---: | ---: | ---: |
| Sailing frame cost | 7.55 ms | 6.43 ms | 14.9% |
| Paused frame cost | 6.28 ms | 5.23 ms | 16.7% |
| Draw calls in the main view while paused | 414 | 355 | 14.3% |
| Triangles in the main view while paused | 4,003,599 | 1,950,245 | 51.3% |

At this camera position the four ships each draw the distant watchstanders of their own ship and their station equipment with a single mesh, the faces are drawn in batches by material, and the arms of the signalmen keep moving on their own. When the camera comes closer the original meshes are restored by screen pixel count, and when it pulls back a lower switch threshold is used, so that the figures do not switch back and forth at the critical distance. The sea and the sky skip the pixels that are hidden by the already drawn hulls, using their depth. The two distant-view GLB files total about 396 KiB. The median local time from the first opening to the exhibit being usable was 1932 / 1931 ms.

At the same camera position the wood grain, the deck tyre marks, the elevator border and the well walls were checked. With the manual slider at 0%, 50%, 100% and on reset, the positions of the elevator nodes of the two versions matched item by item. The automatic demonstration gave the same positions at 0, 6.8, 13 and 26.2 seconds, over a total travel of 3.25 metres. In the three elevator close-ups, the central 840 × 440 pixel area that covers the elevator and the surrounding deck is identical pixel by pixel. [Task force panorama and elevator travel comparison](comparisons/akagi-frame.jpg)

Running the following commands from the repository root rebuilds the distant-view meshes. The retest script needs a Node that can load Playwright and a local Chrome installation. The two addresses point at the exhibit directories before and after the optimisation, served by the local HTTP server. [Same-camera retest script](../../../tools/benchmark_akagi.cjs)

```sh
python3 tools/blender/akagi/watch_distance.py runtime/fleet --gltfpack /path/to/gltfpack
node tools/benchmark_akagi.cjs http://127.0.0.1:8761 http://127.0.0.1:8764
```
