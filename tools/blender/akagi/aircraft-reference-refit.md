# Midway Aircraft Detail Revisions

**English** | [中文](aircraft-reference-refit.zh-CN.md)

The aircraft details below document an earlier edition. All five current Midway web aircraft use the [Sketchfab build](../akagi/README.md) with moving parts embedded in each model.

These two revisions cover the A6M2 Model 21 and the SBD-3 of June 1942. The single-aircraft exhibit, the aircraft parked on the carrier decks and the aircraft after launch all use the same set of appearance references.

### Zero Model 21 wing root

In the Paul L'Heureux walkaround published by J-Aircraft, the rear quarter view shows the fuselage side below the cockpit meeting the main wing through a concave surface, with the black non-slip strip outside that surface. The close-up from the left makes out the wing root fairing, which widens gradually toward the trailing edge. In the original mesh the upper surface of the wing ran straight into the fuselage, forming a hard crease in the model close-up. This round adds a continuous surface to the left and right wing roots, each side fitted to the existing fuselage section and airfoil. The photograph shows a repaired aircraft; the width, corner radius and closing position of the surface are inferred from the proportions in the photograph, and the colour follows the exhibit. The gallery remains the copyright of the photographer, and the comparison image in this project comes from this exhibit. [J-Aircraft walkaround and the photographer's note](https://j-aircraft.com/walk/walkarou.htm) · [Canopy and wing root from the rear quarter](https://j-aircraft.com/walk/other/pzerocan.jpg) · [Wing root, close-up from the side](https://j-aircraft.com/walk/other/pzeroroot.jpg)

### SBD-3 port wing pitot tube

AirCorps files the Douglas factory airfoil master drawing as 5091085. The drawing set covers the A-24/SBD family. The identification model CM-508 of 22 February 1943 also held by AirCorps is clearly marked USN SBD-3. The public sample views from above and from below are used to check the outline of the outer wing. The caption of figure 17 in the NACA report lists SBD-1, -2 and -3 explicitly, and the photograph, taken from beneath the port wing, shows the bent-neck pitot tube near the leading edge of the outer wing. This round adds the bracket that narrows downwards and the thin tube extending towards the nose; the starboard side keeps the original wing shape. The curvature of the bracket, its reach and the metallic sheen are inferred from the photograph and the proportions of the existing wing. [AirCorps A-24/SBD collection](https://app.aircorpslibrary.com/aircraft/douglas-a-24-banshee-sbd-dauntless) · [Factory wing drawing 5091085 index](https://app.aircorpslibrary.com/drawing/viewer/5091085/a-24/sbd-dwg) · [CM-508 public sample views](https://aircorpslibrary.com/a-24-sbd-3-dauntless-silhouette-model-aaf-scout-bomber-identification/) · [NACA report, figure 17, page 70 of the PDF](https://ntrs.nasa.gov/api/citations/19930092599/downloads/19930092599.pdf#page=70)

### Rebuild and viewing

The wing root is written in the `zero` section of [airframe_detail.py](airframe_detail.py), and the pitot tube in the `dauntless_wing` section of [us_airframe_detail.py](us_airframe_detail.py). Running the generator for all five aircraft types also restores the mixed-type deck park instances on the carriers. The following commands run from the repository root, use Blender 5.3 and gltfpack 0.24, and write first to a temporary directory.

```sh
air_work=$(mktemp -d)
rtk blender -b tools/blender/akagi/fleet-detail-refit/midway-fleet.blend --python-exit-code 1 \
  -P tools/blender/akagi/refine_exhibit_aircraft.py -- "$air_work"
for key in zero dauntless park yorktown; do
  rtk gltfpack -i "$air_work/airframe-details/$key.glb" -o "$air_work/$key.glb" \
    -cc -km -mi -vp 16 -vn 12
done
```

The four compressed GLB files produced correspond to the [web aircraft detail directory](../../../runtime/fleet/exhibit/airframe-details/). `park.glb` holds the Akagi deck park and `yorktown.glb` the Yorktown deck park. The mounting position and visibility of the aircraft follow their respective airframes. The main exhibit project (`fleet-detail-refit/midway-fleet.blend`) keeps both the flight and the deck arrangements. The two single aircraft in the moving-parts project (`../articulation/midway-moving-parts.blend`) also carry the fixed surfaces updated in this round. The complete rebuild method for that project is described in the [moving-parts notes](../articulation/README.md#editing-and-rebuilding).

The plates are shot in the appearance-check mode of the exhibit. Both versions are checked whole from the front, from the side and from above, and then in close-up. The close-up comparisons switch the sea off and lock the lighting, the propeller and the control surfaces. The orthographic camera of the Zero looks at the web coordinates `(0.10, -0.12, -0.60)`, with a view height of 1.65 m. The Dauntless camera looks at `(2.12, 0.02, -5.22)`, with a view height of 1 m.

The default deployment of the fleet duel has also been checked in the 3D follow camera. All three red Zeros carry the new wing root, and both blue Dauntless carry the port wing pitot tube.

[View the Zero in the Midway exhibit](../../../midway-fleet.html?ship=zero) · [View the Dauntless in the Midway exhibit](../../../midway-fleet.html?ship=dauntless) · [Web close-up comparison from the same camera position](aircraft-reference-comparison.jpg)
