# Akagi · The Indian Ocean and Midway in 1942

**English** | [中文](README.zh-CN.md)

The Indian Ocean scene is set in the spring of 1942. Open `akagi-1942.blend` to orbit and edit the whole ship. The main camera looks down from ahead of the port bow; `akagi-underway.png` is the Cycles still of that camera position. `views` also holds a low waterline camera, the starboard stern, close-ups of the bridge and the aft deck, and the four-sided inspection views with the sea hidden.

## Midway carrier aircraft on the web

The exhibit, deck launches, Fleet Duel and the model library share adaptations of these Sketchfab models. Download the original GLBs into `参考模型/Sketchfab-中途岛/` at the repository root under the file names below.

| File | Model and artist | License |
| --- | --- | --- |
| `zero.glb` | [A6M2](https://sketchfab.com/3d-models/mitsubishi-a6m2-zero-zeke-d701787b75fa4c979792b0c0c14221e2) · Savinien B. | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `val.glb` | [D3A1](https://sketchfab.com/3d-models/aichi-d3a1-type-99-carrier-bomber-ai-208-de101e23e4e044b2909135416d8755d8) · mgg8 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `wildcat.glb` | [F4F](https://sketchfab.com/3d-models/grumman-f4f-wildcat-airplane-ac26b8bf6be44ba7b903ca7fbdedf7e4) · Kohl 3D | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `dauntless.glb` | [SBD-3](https://sketchfab.com/3d-models/douglas-sbd-3-685c95ec16a94c1b8d500615e5d3ec0f) · PaintedTarget | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `devastator.glb` | [TBD-1](https://sketchfab.com/3d-models/douglas-tbd-1-devastator-1512-69294e0095454229970945e947161a0e) · mgg8 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

The [build script](sketchfab_aircraft.py) preserves the artists’ shapes and UVs, normalizes scale and orientation, and separates the propellers and control surfaces. The F4F and SBD-3 stars follow the curvature of the wings and fuselage. The Wildcat artist does not specify the subvariant. The A6M2 retains its green livery. Paint, aircraft codes and deck assignments illustrate the scene and do not establish the identity of a particular aircraft in June 1942. [US Navy carrier photographs](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/ac-usn22/t-types/tbd-sb.htm)

The [seated aircrew](flight_crew.py) use the deck crew’s CC0 MakeHuman HM08 head. Each aircraft has a pilot. The D3A1, SBD-3 and TBD-1 also have a rear observer. The poses, colours and occupied seats are illustrative. [U.S. Navy photographs](https://www.history.navy.mil/our-collections/photography/us-people/t/thach-john-s.html) informed the seating and flight gear. The [Smithsonian’s Japanese flying helmet](https://postalmuseum.si.edu/object/nasm_A19772512000) provided a reference for the panel seams and ear pads. The A6M2 and SBD-3 retain the original canopy frames with transparent panes. Select **Cockpit** in the exhibit to inspect the figures.

Run from the root with Blender 5.3, Node.js, npm and cwebp. Append `-- zero` to rebuild a single aircraft. Older Blender scenes and the comparison plates below preserve earlier designs. The current web models include their own pivots and omit the previous surface overlays and cut lists.

```sh
rtk blender -b --factory-startup --python-exit-code 1 -P tools/blender/akagi/sketchfab_aircraft.py
rtk make fleet-exhibit model-library
```

### Akagi Miniature Display Model

Editable model (`miniature/akagi-miniature.blend`) · [Full-ship render](miniature/akagi-miniature.png)

The model reuses the native hull, the aged materials and the eight parked Type 99 dive bombers of the April 1942 sortie version. The basis for the island and the deck markings is given under "Photographic basis" below. The resin sea, the walnut base, the brass nameplate and the studio lighting are part of the display design. "Ink strength" in the compositor controls the outline strength on the hull, the deck edge, the island and the funnels.

With Blender 5.3, run `blender -b --factory-startup --python-exit-code 1 -P miniature/build.py` from this directory to rebuild the model. Open the model and press F12 to render the full-ship view.

[Same-view style comparison](miniature/akagi-style-comparison.jpg) · [At-sea realistic render](miniature/akagi-at-sea.png) · At-sea realistic project (`miniature/akagi-at-sea.blend`)

The at-sea version uses the same port-bow camera, the same ship and the same eight parked aircraft, and shows natural daylight, an open sea and a wake astern. The light, the sea state and the foam distribution are composed for display. With the miniature model in place, run `blender -b --factory-startup --python-exit-code 1 -P miniature/build_at_sea.py` to rebuild the at-sea version.

[At-sea realistic film](miniature/akagi-at-sea.mp4) · [Miniature outline film](miniature/akagi-miniature.mp4). Both run for 6 seconds, swinging from the comparison image's port-bow camera along the same arc towards the ship's side. Using Blender and FFmpeg, run `blender -b miniature/akagi-at-sea.blend --python-exit-code 1 -P miniature/render_style_film.py` from this directory to re-render the at-sea version; replace the input with `miniature/akagi-miniature.blend` to re-render the miniature version.

### Midway · Akagi and Yorktown

[Midway Fleet Exhibit](https://animagus32.github.io/ww2-fleet-midway/) · Editable Blender project (`fleet-detail-refit/midway-fleet.blend`) · [Four Japanese ships, close-up comparison](fleet-detail-refit/japanese-comparison.jpg) · [Four American ships, close-up comparison](fleet-detail-refit/us-comparison.jpg) · [Sea state, before and after](fleet-detail-refit/water-comparison.jpg)

The exhibit home page keeps Akagi's dusk wallpaper. Select "Explore the models" to enter Yorktown's dawn view, or pick a ship or an aircraft directly below. Choosing "Deck operations" or "Bow protection" shows the men by the wheel chocks and the mattresses on the lifeline; the other ships are reached through "Close-up" to see their own revisions. With "Ambient sound" on, the aircraft that fly past change the direction and pitch of the sound with the viewpoint. The hull rises and falls on the long swell, and the crossing short waves leave broken foam on the crests. The historical photographs and the inferred notes on every shape are collected under "Model notes".

In the "Bow spray" close-ups of the seven surface ships, port and starboard roll up sheets of water according to the way each side meets the sea, and the spray gradually disperses as the bow lifts. The "Flag in the wind" close-up shows the gusts travelling from the halyard to the fly. The five single-aircraft pages switch between flight and an inspection of the shape, with the propellers turning in flight and the engine sound changing with the viewing distance and direction. When the system setting "Reduce motion" is on, select "Enter flight" to take off. The water running along the hull and the movement of the cloth are visual approximations of the sea state.

Clicking a gun mount or a barrel on a surface ship demonstrates the firing on its own. "Naval gun demonstration" brings the visitor close to one mount, and the "Fire" button inside it triggers the shot. The barrel recoils briefly and returns, and the flash comes from the muzzle of the model. The smoke cloud falls behind as the ship moves on, and the gun sound is controlled by the "Ambient sound" switch. The Yorktown mount corresponds to the gallery model in `yorktown.py`, and the other six ships read the gun-mount vertex groups that the GLB already has. The light and sound intensity and the time the smoke takes to disperse are set for the exhibit presentation.

The single-aircraft models can also start and stop the blades by clicking a blade or the hub. At rest the solid blades and the tips can be examined, and once they run a rotational blur appears. The live materials follow the models and the reference data of the five aircraft below. The cockpit glass is more transparent head-on, and the sky reflection is stronger at grazing angles. The fabric keeps its matt finish, while the bare metal skin reflects more tightly. The glass reflections, the coating roughness and the wet paint transition at the waterline are all visual inferences under the exhibit lighting.

The live exhibit layers two directions of wind wave and fine ripples over the long swell. The distant reflections converge gradually, and the near foam appears in segments along the crests. The bow motion and the water curtains on both sides sample the same set of long swells.

The refinement of the five aircraft is based on the photographs and the models of each subtype. The Wildcat is checked against the exposed wheel faces after retraction, the wing-fold pivots and the short cockpit canopy. The Zero Model 21 gets the intake at the lower edge of the cowling and the fold line of the short wingtip. The Type 99 dive bomber is adjusted from the photographs in the wheel-fairing seams, the wing-root joints and the long cockpit rails. The Dauntless gets the cowling intakes and the cockpit rails, and the edges of the perforated flaps. The Devastator gets the side-window details of the cockpit, the fold lines and the ripple of the lower wing surface. Fasteners and seams that the photographs cannot resolve are inferred from the proportions of the model. [Eduard Wildcat gallery](https://www.eduard.com/eduard/plastic-kits/profipack/aircraft/1-48/f4f-4-wildcat-early-1-48.html) · [Tamiya Zero Model 21 gallery](https://www.tamiya.com/english/products/60317/index.html) · [Airfix build and original photograph of takeoff from Akagi](https://uk.airfix.com/community/blog-and-news/workbench/eastern-bloc-attacker-update-and-vintage-pearl-harbor-classic) · [Dauntless at Midway that day](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-312000.html) · [Full-scale Devastator restoration model](https://www.midway.org/visit/our-exhibits/tbd-devastator-exhibit)

Running `blender -b fleet-detail-refit/midway-fleet.blend --python-exit-code 1 -P refine_exhibit_aircraft.py -- /tmp/midway-airframes` from the refined project rebuilds these local meshes. The output includes the editable project and the seven GLB files in `airframe-details/`, covering five single aircraft and the parked aircraft of the two carriers. After compressing them with gltfpack's `-cc -km -mi -vp 16 -vn 12`, update `runtime/fleet/exhibit/airframe-details/` and run `make fleet-exhibit`.

The surface treatment of the eight ships is compared against the service marks of the different areas. The hull plating adds the ribbed undulation (oil-canning), the highlights and shadows of the lapped plate seams and the layered weed and salt crust at the waterline, and the superstructure and funnel areas add the butt seams, the drip bands and the downwind soot. Akagi gets the spray cooling pipes of the downturned funnels and the rubber marks of the arresting aircraft on the hinoki deck, Haruna the windbreak canvas on each level of the tower bridge, the inclined ladder and the 10-metre rangefinder, Arashi and Nowaki the bridge window panes, the funnel steam pipes and the stern depth-charge tracks, Northampton the early SC radar and the life rafts, and Hammann the Mk 37 director, the Mk 4 radar and the depth-charge tracks. Yorktown completes the fore and aft Mk 37 directors, the Mk 4 fire-control radar, the funnel steam pipes and the spark arresting screens, the ammunition boxes on the starboard catwalk and the folded antennae, and strengthens the worn wood grain under the 20-B blue paint of the transverse planking, the oil grime on the mooring tracks and the wear on the elevator edges. Nautilus completes the deck bollards, the handwheels of the escape hatches, the anti-splash edge of the fairwater and the SD radar antenna, and the submerged hull keeps the wet paint and the streaks below the scuppers. The service marks and the positions of the small fittings are referred to the archival records of the real ships and to 1:350 models and include visual inferences. [Yorktown under way on 4 June 1942](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-21627.html) · [Nautilus after her April 1942 refit](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29177.html)

Entering the atoll from the "Midway" section below the exhibit, then switching to the Sand Island seaplane base, the East Island runway and the Sand Island defences. The runway, the hangars, the docks and the bunkers are based on aerial photographs from 1941 and on remains and photographs from 1942. The distances between the islands, the spacing of the buildings and the position of a little vegetation are simplified for display. The Nautilus page has its own stereo synthesised audio, synchronised with playback, pause, mute and the stern close-up. The browser needs one user interaction before the audio can play; when the submarine link is opened directly, select "Enable submarine audio". [National Park Service site notes](https://www.nps.gov/articles/world-war-ii-facilities-at-midway.htm) · [Aerial photograph of Midway, 1941](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-451086.html)

Using Python with NumPy and Pillow, run `python3 surface_maps.py /tmp/midway-finish`. Then use `blender -b fleet-detail-refit/midway-fleet.blend --python-exit-code 1 -P refresh_historical_exhibit.py -- /tmp/midway-finish /tmp/midway-historical.blend` to update the hull textures, the aircraft finishes and the atoll in the project. The web atoll is exported with `blender -b --factory-startup --python-exit-code 1 -P watch_atoll.py -- /tmp/midway-atoll.glb`, keeping the vertex colours and compressed with gltfpack into the shared asset directory.

The workbench pages `/midway-fleet.html` and `/fleet.html` use the models, the surface materials and the sea textures registered in `runtime/fleet/catalog.json` at the repository root. The refined parts such as the bow and the deck keep the local coordinates of their own hull, and the camera positions of the model close-ups are kept in `lib/fleet-lenses.mjs`. The chapters, the people and the recordings of the exhibit come from `lib/fleet-exhibit/` and `runtime/fleet/exhibit.json`.

The web sea layers two wind waves of different speed and scale. The textures record the slope of several wavelengths and directions, as well as the square of the slope used to soften the reflections when reduced. The long swell still shares its phase with the motion of the hull, and the wake moves with the position and the heading of each ship. In the repository root, run `python3 tools/blender/akagi/fleet-detail-refit/wind_sea.py` with Python that has NumPy and Pillow to rebuild the wind-wave textures. [Akagi formation sea, same-view comparison](fleet-detail-refit/web-sea-comparison.jpg)

Yorktown can be switched to the island, the starboard catwalk and the aircraft in flight. The island is completed with the band of bridge windows, the signal-platform bulkheads, the mast fittings and the outboard aircraft supports. "Aircraft in flight" tracks two SBD-3s. Under "Midway → Sand Island · May reinforcements" you can see the Kitty Hawk APV-1 that arrived on 26 May, and "Harbor launch" shows two wooden boats of the same period. The boat layout, the berthing positions and the flight paths are arranged for the exhibit composition. [Yorktown dry dock original photograph](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-13065.html) · [SBD-3 archival photograph](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-32235.html) · [Kitty Hawk ship history](https://www.history.navy.mil/research/histories/ship-histories/danfs/k/kitty-hawk-apv-1-i.html)

The "LST-1 landing ship" at the foot of the exhibit opens a ship-type exhibit of late 1942, with the whole ship, the bow doors and ramp opening in turn, and the stern bridge. The type is based on this ship's own underway photograph of December 1942 and a broadside of the same year, and the appearance of the open doors follows a 1943 photograph of this ship. The colours and the underwater profile are approximate. [US Navy NH 97857](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-97000/NH-97857.html) · [Broadside and bow-door photographs of the same ship](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/sh-usn/usnsh-l/lst1.htm)

The native project can run `blender -b fleet-detail-refit/midway-fleet.blend --python-exit-code 1 -P refresh_yorktown_views.py -- /tmp/midway-exhibit.blend` to rebuild the exhibit. The Yorktown close-up and the aircraft in flight use separate cameras in the main scene. The May reinforcements and the December LST-1 each have their own Blender scene. The 144-frame timeline of the LST-1 contains the opening of both doors, the lowering and the recovery of the ramp; the cameras for the whole ship, the bow doors and the stern bridge are placed at frames 1, 36 and 144. The rebuild steps, the comparison images and the inferences for the moving parts of the two exhibits are in the [modelling notes](../articulation/README.md) · [中文](../articulation/README.zh-CN.md).

The exhibit only maintains `midway-fleet.html`, `lib/fleet-exhibit/` and the shared assets at the repository root. In daily use, run `make fleet-exhibit` from the repository root to generate `dist/midway-fleet.html`, the only file used for offline opening and single-file sharing. The "Clouds and mist" control in the weather bar adds high and low cloud layers. The mist near the sea drifts as it plays, and the close-ups of the bridge, the deck and the boats fade the near-sea mist out automatically. The main Blender scene keeps the volumetric clouds and the sea mist in a separate `Weather • maritime clouds and sea mist` collection.

When the eight refined ships are remade in this directory, export the local models with Blender, compress them with gltfpack and publish them to the shared directory. The two web pages use the same set of files on their next load.

```sh
blender -b small-craft-refit/akagi-tenders.blend --python-exit-code 1 -P fleet-detail-refit/build.py -- fleet-detail-refit/midway-fleet.blend /tmp/midway-web
python3 fleet-detail-refit/package.py /tmp/midway-web ../../../dist/midway-fleet.html /path/to/node_modules
```

Editable Blender project (`akagi-1942-midway-watch.blend`) · [Japanese-English bilingual scene film in high definition](akagi-1942-midway-watch.mp4) · [Six ships, photograph and model comparison ship by ship](akagi-fleet-comparison.jpg) · [40-second stereo sample](akagi-1942-midway-watch.m4a) · [Japanese-English battlefield shouts sample](akagi-deck-shouts.m4a)

Under "Model notes → Model comparisons and underway footage" you can view the three comparison groups of Japanese ships, American ships and submarines, and the sea state offline, and play the 12-second sea-state sample. The live view uses the breaking-wave and wake textures that match the Blender project.

Yorktown (CV-5), Enterprise (CV-6) and Hornet (CV-8) are the US carriers that fought. This exhibit restores Yorktown and pairs her with Hammann of Task Force 17. The island, the three funnels and the elevators are modelled on the Bureau of Ships plans, and the parking of 8 SBDs and 6 TBDs refers to the photographs of 6 June. The film shows the whole of Yorktown at about 18 seconds and cuts to the flight deck at about 31 seconds. The dawn and dusk light, the mooring positions, the ship distances and the sea state are artistic reconstruction. [US order of battle](https://www.history.navy.mil/research/library/online-reading-room/title-list-alphabetically/c/composition-of-us-forces.html) · [Yorktown deck photograph](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-21627.html)

Choosing "Yorktown → Formation view" in the web page shows Yorktown and Hammann. All seven surface ships have their own funnel exhaust, and Akagi's comes down from the starboard side. The page has "Enable sea sound" and "Enable music", and the film mixes in machinery, propellers, wind and waves and an original orchestral score. Midway is listed separately as a geographic cut.

Choosing "Nautilus → Twin propellers" shows the two blades and the turbulence behind them. The five single-aircraft views can be inspected with "Spin propeller" and "Stop propeller". In the fleet the propellers of the aircraft in flight run with the scene, and each of the two carriers has two aircraft with their engines warmed up. The exhaust staining on the fuselage and the scuffed wing roots are arranged by type, and the waterline and drain streaks of the boat hull use local materials. The Wildcat tracking shot around second 7 and the stern shot of the boat around second 14 are suited to checking the animation. The propeller speed, the exposure trails and the underwater turbulence are adjusted to the viewing scale. [Nautilus after the refit, actual photograph](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29177.html)

The 54-second loop of the web page runs through the formation under way, the air-raid alarm, the damage control on deck and the regrouping. The air raid and the damage control use urgent shouts and panted answers. Select "Enable crew voices" and the Japanese ships play Japanese and the American ships play English. You can pause and skip, enter "Deck stations → Crew close-up", or enter "Midway" from the full view of Akagi. After selecting the Wildcat or the Dauntless you can switch between the top and bottom views to check the stars on both wings. Under the system setting for reduced motion the page starts paused.

68 new sailors are distributed over the stations of Akagi, Haruna, Arashi, Nowaki, Northampton and Hammann. The deck gains 61 sandbags, coiled fire hoses, equipment crates and the wear of the walkways. The people use the MakeHuman skin UVs, eyeballs and age shapes, and the signalman's arm has its own animation. The low outlines of Sand Island and East Island can be seen in the film. The viewing distances are compressed, and the formation movements, the 16 Japanese-English lines generated with MiniMax Speech 2.8 HD and the deck stations are scene creation. [MakeHuman system assets](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [Midway historic facilities](https://www.nps.gov/articles/world-war-ii-facilities-at-midway.htm) · [History of US aircraft insignia](https://www.history.navy.mil/research/histories/naval-aviation-history/aircraft-markings.html)

Under "Model notes → Six ships" each ship is given with its original photographs, its scale model and the points of simplification. Arashi and Nowaki are checked with their own trial photographs, but the main mesh is still shared. Northampton has its forward funnel shortened, and Hammann gets the improved No. 12 camouflage on the side. The underwater profile of Nautilus, the positions of the boats on each ship, the rigging and the paint boundaries all include inferences.

Akagi's light machine-gun mount sits below the edge of the flight deck, and the covered mount aft of the funnel is one level lower. The aircraft crane, the catapult and the machine-gun mount of Northampton are separate, and the Hammann close-up uses the single-barrel form. The small seats and brackets that the distant archival photographs cannot resolve are inferred from the scale models and the existing hulls. [Three ships, same-view revision comparison](akagi-gallery-comparison.jpg) · [Akagi broadside and detail gallery](https://schizophonic9.com/re3/hasegawa_akagi_f.html) · [Northampton NH 97808](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-97000/NH-97808.html) · [Tamiya Hammann kit](https://www.tamiya.com/english/products/31911/index.html)

Akagi, Haruna, Arashi, Nowaki, Northampton, Hammann and Nautilus each have their own surface textures. The rust streaks below the scuttles and the hawseholes, the wavy dry salt lines, the soot and the local repainting are positioned by hull coordinates. The flight deck keeps the wood grain, and the wet wood beside the fire hose reflects more strongly than the dry wood of the catwalk. The positions and the degree of the marks are artistic inferences. [Surface material, same-view comparison](akagi-surface-comparison.jpg)

To adjust the materials, run `python3 surface_maps.py /tmp/akagi-maps` with Python that has NumPy and Pillow. Open the source project in Blender in the background and run `-P surface_finish.py -- /tmp/akagi-maps /new-directory/akagi-1942-midway-watch.blend`. Running it again on the version that already has materials updates the embedded textures. The shading node groups start with `Finish |` in the material editor. The exhibit uses the shared textures registered in `runtime/fleet/exhibit.json`. The offline export embeds the textures in the page.

When this version is rebuilt in this directory, generate the Japanese and English voices first, then open the fleet project and run the new modelling script. Use the project Python environment, Blender, FFmpeg and MiniMax China. Generating the voices reads the existing MINIMAX_API_KEY, and the Japanese and the English each use three voices. The delivered web pages and videos can be opened offline.

```sh
../../../.venv/bin/python watch_viewer/voice_lines.py /tmp/akagi-watch-work/voices
blender -b akagi-1942-midway-fleet.blend --python-exit-code 1 -P build_watch.py -- /tmp/akagi-watch-work
blender -b akagi-1942-midway-watch.blend --python-exit-code 1 -P watch_film.py -- /tmp/akagi-watch-work
```

### Midway · Fleet version

[Play the 40-second high-definition film](akagi-1942-midway-fleet.mp4) · Open the editable project (`akagi-1942-midway-fleet.blend`) · [Six-frame camera comparison](akagi-fleet-review.jpg)

At about second 8, Arashi and Nowaki appear alongside Akagi. At about second 17 the camera turns to Northampton. Seconds 22 to 25 show the belly torpedo release of the TBD-1, its fall into the water and the wake on the surface. At second 32 the open gun position and the crew on the after deck of Hammann are visible. The view crosses different stretches of sea, and the ship distances, the light, the gunfire and the torpedo-drop timing are film creation.

The two Kagerō-class destroyers are checked against same-class photographs for the forecastle, the twin funnels and the stepped aft gun positions. The American ships are modelled from the photographs of Northampton and Hammann respectively. The TBD-1 is built from the wartime original photographs and the museum exhibit with its long cockpit, the wing corrugation and the profiles on both sides. The colours, the small fittings and the people all include inferences. [Yukikaze in the Kure Maritime Museum gallery](https://commons.wikimedia.org/wiki/File:Yukikaze_2.jpg) · [NH 94596 Northampton](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/h94000/h94596.jpg) · [Hammann original photographs NH 96827, NH 96828](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/sh-usn/usnsh-h/dd412.htm) · [TBD-1 wartime photograph at Midway, 80-G-21668](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-21668.html) · [TBD museum exhibit](https://www.midway.org/visit/our-exhibits/tbd-devastator-exhibit)

In this directory the fleet, the cameras, the effects and the stereo sound track are rebuilt from the dusk version. The rendering uses the empty frame directory specific to this version.

```sh
blender -b akagi-1942-midway-dusk.blend --python-exit-code 1 -P build_fleet_film.py
blender -b akagi-1942-midway-fleet.blend --python-exit-code 1 -P render_midway.py -- /tmp/akagi-fleet-frames
```

### Midway · Haruna and Carrier-Aircraft Appearance Refinement

Editable project (`akagi-1942-midway-refit.blend`) · [Haruna and the aircraft, same view and orthographic comparison](akagi-refit-review.jpg)

[Play the dusk film in high definition](akagi-1942-midway-dusk.mp4) · Open the dusk film project (`akagi-1942-midway-dusk.blend`). 40 seconds, 1920 × 1080, 24 frames per second, stereo. At about second 10 the whole of Haruna, the twin funnels and the bow wave are visible, and at about second 18 the camera cuts to the airborne formation of three SBD-3s. The dusk light and the camera timing are film editing.

Haruna was remade with the tower bridge, the twin funnels, the lattice, the shipboard boats and the side details, and the platforms and the rigging of the bridge are approximated from the photographs. The airframes of the F4F-4, SBD-3, A6M2 and D3A1 were rebuilt separately, with the main wings and the horizontal tails sharing mirrored sections. The web page can switch between the front, top and side views in the separate views of the four aircraft. The references for the types are collected under "Model notes" in the page.

In this directory, `blender -b akagi-1942-midway-crew.blend --python-exit-code 1 -P refit_midway.py` regenerates this Blender file from the crew refinement project.

### Midway · 4 June 1942

Open the revised Blender project (`akagi-1942-midway-revised.blend`) · [Before-and-after comparison from the same view and close-up sample frames](midway-revision-details.jpg). The timeline of the revised version is 40 seconds, with a new deck camera and a new submarine close-up. 8 Type 99 dive bombers are parked on the after deck of Akagi, and 6 Zeros are placed forward of amidships. The 14 aircraft can be hidden together in the collection `18 | Parked Japanese deck aircraft (14)`. The parking formation is film editing.

The lookout uses a pair of hand-held binoculars, with the eyepieces close to the eye line and the fingers around the prism housing. The shape and the strap follow a Japanese Navy 7× binocular in the collection of the Australian War Memorial. The fairwater, the openings, the masts and the deck lines of Nautilus follow two photographs of the real boat taken at Mare Island in April 1942. The photographs can check the profile above the water, while the underwater lines and the paint are an approximate reconstruction. [Collection telescope REL35602](https://www.awm.gov.au/collection/C1178180) · [Submarine broadside 19-N-29177](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/n20000/n29177c.htm) · [The other side's profile 19-N-29179](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29179.html)

In this directory, rebuild and render the revised version with the following two commands. A separate frame directory is given to this version so that it does not reuse the images of the old version.

```sh
blender --factory-startup -b akagi-1942-midway.blend --python-exit-code 2 -P revise_midway.py
blender --factory-startup -b akagi-1942-midway-revised.blend --python-exit-code 2 -P render_midway.py -- /tmp/akagi-midway-revised-frames
```


#### Crew Refinement · High-Definition Film and Stills

[Play the 40-second high-definition film](akagi-1942-midway-crew.mp4). The finished film is cut from the complete set of 14 cameras, at 1920 × 1080, 24 frames per second, with stereo sound.

Open the crew refinement project (`akagi-1942-midway-crew.blend`) · [Lookout](crew-portraits/lookout.png) · [Hands on the binoculars](crew-portraits/hands.png) · [Deck sailor](crew-portraits/hose.png) · [Same-view crew comparison](crew-portraits/before-and-after.jpg). The default scene opens the crew still camera, and the camera cuts are saved in another scene of the same project. The three close-up people have redone collars, stitching and hats, and five other deck crew have updated heads. The lookout keeps continuous skin from the forearms to the fingertips, with the fingers bent to the existing binoculars and the eyepieces. The faces, eyes, hats and the hands on the binoculars in the collection `19 | Deck crew portrait details` can be edited on their own.

The five-panel crown of the white cotton cap, the two ventilation holes, the soft brim and the black anchor-cloth badge of the cap follow a real item from the collection issued in May 1942. The faces are scene creation. The head and face meshes, the arms, the eyeballs and the colour textures come from the CC0 meshes, system assets and morph data of MakeHuman. The models and textures are already packed. [Navy white cotton cap REL31006](https://www.awm.gov.au/collection/C1006163) · [MakeHuman system assets and licence](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [HM08 base mesh and morph data](https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data)

To rebuild the people version from the deck revision project, run the following command in this directory.

```sh
blender --factory-startup -b akagi-1942-midway-revised.blend --python-exit-code 2 -P refine_midway_crew.py
```

#### Midway, First Version

[Play the 40-second battle film](akagi-1942-midway.mp4) · Open the editable Blender project (`akagi-1942-midway.blend`). Twelve cameras cut in from Akagi's starboard side, the deck lookout and the aircraft in flight, and insert an underwater view in the course of the action. The distant battleship takes the shape of Haruna and the submarine the shape of the US Navy "Nautilus" SS-168. Two F4F-4s, three SBD-3s and two A6M2s have their own flight animation, and two more Zeros are parked on the deck. The worn paint on the planking, the protective bags and the equipment of the scene come from the original project; the June deck recognition roundel, the fire hose, the smoke, the water columns and the underwater lighting are new in the Midway version.

The aircraft, the ships, the smoke and water and the cameras are edited in the outline collections 13 to 17, and the composite stereo track and the textures are packed. The types that fought at the Battle of Midway and the result of the battle provide the historical background, while the positions of the aircraft, the spread of the fires, the actions of the crew and the cuts between different stretches of sea are all staging. The film and the archival images are used for composition and shape reference; the picture and the sound of the film are generated by this project. [The effects team breaks down The Battle of Midway](https://www.youtube.com/watch?v=dM9v1pMfP7I) · [US Navy Midway historical material](https://www.history.navy.mil/browse-by-topic/wars-conflicts-and-operations/world-war-ii/1942/midway.html) · [SBD-3 photograph of that day](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-312000.html) · [SS-168 in April 1942](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29179.html)

In this directory, the following commands rebuild and encode the Midway version from the old animation project. The second command keeps the intermediate JPEGs in the given working directory; use an empty directory when rendering another version of the scene.

```sh
blender --factory-startup -b akagi-1942-launch-film.blend --python-exit-code 2 -P build_midway.py
blender --factory-startup -b akagi-1942-midway.blend --python-exit-code 2 -P render_midway.py -- /tmp/akagi-midway-frames
```

### Emergency Launch · Deck-View Refinement Version

[Play the 12-second launch film](akagi-1942-launch.mp4) · Editable animation project (`akagi-1942-launch-film.blend`). The film plays at 24 frames per second and follows the same dive bomber in turn from the starboard side, the deck edge and outside the bow as she slides, leaves the deck and climbs. The waves, the wake, the propeller, the shipboard flag and the gestures of the deck crew change with time. The stereo sea wind and engine sound are scene synthesis. The animation project contains three cameras, the switching markers and an embedded sound track; in Blender, choosing "Render → Render Animation" outputs `akagi-1942-launch-edit.mp4` with sound.

Open the refinement project (`akagi-1942-scramble.blend`). The U camera stands at the edge of the starboard deck, with a sailor in the foreground carrying the wheel chocks away, someone in the middle ground signalling, a Type 99 dive bomber sliding and another that has already passed the bow. V sees the whole ship from the starboard side, W sees the port bridge and the lookout, and X sees the boat davits, the falls and the underside of the deck from below. The carrier aircraft, the deck crew and the friendly ships in the distance can be selected or hidden separately in the Blender outliner. [Deck launch](scramble-views/emergency-launch.png) · [Starboard panorama](scramble-views/starboard-underway.png) · [Bridge](scramble-views/island-watch.png) · [Stern](scramble-views/stern-galleries.png) · [Before-and-after comparison from the same view](scramble-views/before-and-after.png)

The bridge windows and the protective bags follow a photograph from March 1942. The flight deck keeps the April markings. The elbow plates of the outboard catwalk openings, the two-tier davits at the stern and the brackets follow the 1:350 construction gallery of Model Factory HIGH-GEARed. The photographs confirm that Type 99 dive bombers were launched from Akagi in this operation; the parking positions of the ten aircraft, the tail numbers of the one on the slipway, the signal flags, the actions of the eight sailors and the positions of the two distant ships are part of the display composition. [Bridge original photograph](https://commons.wikimedia.org/wiki/File:Japanese_aircraft_carrier_Akagi_Deck.jpg) · [Original photograph of the launch](https://commons.wikimedia.org/wiki/File:Akagi_Aichi_D3A_Indian_Ocean_raid.jpg) · [Model detail gallery](https://high-geared.com/ijn-aircraft-carrier-akagi-hasegawa350-finished02/)

Three close-up people take their face meshes from the CC0 base mesh of MakeHuman HM08, and their clothes, poses, hands and equipment are modelled in this project. The sky lighting uses the CC0 panorama of Poly Haven; the 4K environment map and the three textures of deck wear, side streaks and wake are packed. [MakeHuman HM08 source and licence](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) · [Kloofendal 48d Partly Cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) · [Poly Haven licence](https://polyhaven.com/license)

Running the following commands in this directory rebuilds the refinement project from the ten-aircraft launch version and renders the four delivered camera positions.

```sh
blender -b --factory-startup --python-exit-code 2 -P build_scramble.py
blender -b --factory-startup akagi-1942-scramble.blend --python-exit-code 2 -P render_scramble.py
```

### Ten Dive Bombers Launch Version

Open `akagi-1942-sortie.blend` to see the launch scene of the same ship. Eight Type 99 dive bombers are parked on the deck, one is sliding and one has just left the bow. Beside the bridge and on the after deck there are eight sailors, fabric sandbags, wheel chocks, coiled rope, hoses and open toolboxes. The main camera J looks down from ahead of the starboard bow, M looks at the funnel mouth, R looks from the deck at the aircraft leaving the ship, and T looks at the sandbags and the tools. [Sortie panorama](sortie-views/akagi-sortie.png) · [Close-up of the funnel mouth](sortie-views/funnel-mouth.png) · [Sandbags and tools](sortie-views/bags-and-gear.png)

The position and the shape of the funnel are checked against the US Navy historical photograph NH 73059. After matching the cameras with the four corners and the side edges of the flight deck, the casing was narrowed and its fore-and-aft position adjusted, with the starboard outlet pointing down and bending aft. In the original photograph the funnel mouth falls in shadow, and the details of the lip, the dividers and the stanchions are inferred from the scale model. There are photographs of Type 99 dive bombers taking off from Akagi in the same operation; the arrangement of the ten aircraft, the people and the equipment are scene creation. [Original photograph, old version and revision from the same view](sortie-views/funnel-comparison.png) · [NOAA Akagi image archive](https://oceanexplorer.noaa.gov/photogrammetry/akagi/) · [Original photograph of the Indian Ocean launch](https://commons.wikimedia.org/wiki/File:Akagi_Aichi_D3A_Indian_Ocean_raid.jpg)

The models below can be compared side by side.

- The 1:500 museum model in the Hiroshima City Museum of Transportation and Technology shows Akagi after the 1938 refit, and the page carries a silhouette of the real ship, which is useful for the overall proportions of the hull and the flight deck. [Collection No. 2191](https://www.vehicle.city.hiroshima.jp/hyperbook_web/model/detail?id=31562)
- The Hasegawa 1:350 Z25 has photographs of the funnel, the bridge, the stern and the top view. The build referred to the turn in the casing and the stanchions raised above it in the funnel close-up. [Manufacturer gallery](https://www.hasegawa-model.co.jp/hp/catalog/z_series/z25.html) · [Funnel close-up](https://www.hasegawa-model.co.jp/hp/catalog/z_series/z25_img/z25_7.jpg)
- The build record of Model Factory HIGH-GEARed photographs the underside of the flight deck directly above the funnel, and the model added the transverse beams and the diagonal braces on that basis. The work is based on the Hasegawa kit and shows Midway in June 1942. The deck markings of this scene are taken from an April photograph. [Build record, episode 37](https://high-geared.com/ijn-aircraft-carrier-akagi-hasegawa350-37/) · [Finished starboard gallery](https://high-geared.com/ijn-aircraft-carrier-akagi-hasegawa350-finished02/)
- The Midway version by Hsu.Pei.Ge can be turned in the browser, which makes it easy to compare the spatial relations of the starboard side and the stern. [Sketchfab interactive model](https://sketchfab.com/3d-models/ijn-aircraft-carrier-akagi-midway-aef308360c8648259304fd322e5432ba)

Running the following command in this directory rebuilds the launch version. The sea foam, the deck wear and the side streak maps are all packed in the project.

```sh
blender -b --factory-startup --python-exit-code 2 -P build_sortie.py
```

## Inspecting the Models

- Hide the collection `06 | Parked aircraft` in the outliner to clear the deck; the two aircraft can also be selected separately.
- Hide `07 | Ocean and ship wake` to see the hull below the waterline, the propellers and the rudder. When you change what is rendered, switch off the collection's render toggle as well.
- In the collection `08 | Daylight and cameras`, select a camera and use "View → Cameras → Set Active Object as Camera" to switch the view. A is the main picture, B the starboard side, C the bridge, D the stern, E to H the orthographic views and I the waterline camera.

## Photographic Basis

- The naval original photograph looking back from above the bow in April 1942 is used for the forward deck edge, the centre line, the dashed lines on both sides, the radial line at the bow and the display of the two aircraft aft. [Kure Maritime Museum photo set, page 24, copy of the original](https://commons.wikimedia.org/wiki/File:AkagiDeckApril42.jpg)
- The deck close-up of March 1942 is used to check the port island, the band of bridge windows, the mast and the protective bags. [Kure Maritime Museum photo set, page 25, copy of the original](https://commons.wikimedia.org/wiki/File:Japanese_aircraft_carrier_Akagi_Deck.jpg)
- NH 73058 provides the broadside of the whole ship after the 1939 refit, and the 1941 aerial photographs and the NOAA wreck-survey material are used to check the overall proportions and the side features. [Sukumo Bay broadside](https://commons.wikimedia.org/wiki/File:Akagi_2.jpg) · [NOAA Akagi survey](https://oceanexplorer.noaa.gov/photogrammetry/akagi/)

The sea, the light and the spacing of the parked aircraft are composed for display. The black-and-white photographs cannot give accurate colour values, and the wooden deck and the paint are handled as visual approximations. The underwater lines, the spacing of the side fittings, the local latticework and the appearance of the Type 99 dive bomber also include inferences. The model uses the metric system, with +X pointing to the bow and +Y to port.

## Construction and Review

Blender MCP was used to build candidate scenes of the hull, the deck and the seascape, which were then rebuilt and saved in a separate Blender process. The hull, the individual planks, the elevator frames, the latticework, the lifeboats, the bridge window bands, the protective bags, the instruments, the stays and the aircraft are all generated from native meshes. The sea uses an undulating mesh, a procedural material and an embedded foam density map. The historical photographs are only a basis for observation.

After checking against the photographs, the forward rake of the bow, the taper below the stern, the outline of the bridge protective bags and the lashings were adjusted. The height of the aircraft undercarriage and the wing recognition marks were then adjusted, the davits were added, and the port and starboard sides, the fore-and-aft and the top views were checked. The finished file has been reopened in Blender 5.3 to check the collections, the mesh vertices, the material references and the embedded images.

In this directory the following command rebuilds the project of the same name from the five Python source files.

```sh
blender -b --factory-startup --python-exit-code 2 -P build_akagi.py
```
