# WWII Fleets · Midway

Midway, June 1942: a three-dimensional exhibit of Akagi and Yorktown, carrier aircraft and flight deck operations, plus a replayable single-player fleet duel.

**English** | [中文](README.zh-CN.md)

[![Play Now](https://img.shields.io/badge/Play_Now-Live_Demo-2ea44f?style=for-the-badge)](https://animagus32.github.io/ww2-fleet-midway/fleet.html) [![Offline HTML](https://img.shields.io/badge/Download-Offline_HTML-1f6feb?style=for-the-badge)](https://github.com/animagus32/ww2-fleet-midway/releases/latest) [![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

[![WWII Fleets · Midway](docs/media/midway.gif)](https://animagus32.github.io/ww2-fleet-midway/fleet.html)

WWII Fleets · Midway is a standalone repository in the [WWII Fleets & Tank Battle](https://github.com/animagus32/ww2-fleet-core) series. It shares the core runtime, i18n, and loader modules while running independently.

## Highlights

- Interactive 3D exhibits of Akagi and Yorktown with articulated elevators, deck stations, and carrier aircraft launches
- Fixed-step single-player Midway fleet duel with 3D chase camera, damage marks, sinking animation, and timeline scrubbing
- Optional local LLM tactical advisor (`POST /api/fleet/decide`) with automatic deterministic rule fallback
- Exportable single-file offline HTML exhibit (`make fleet-exhibit`)

## Play & explore online

| Page | Contents |
| --- | --- |
| [**Midway Fleet Exhibit**](https://animagus32.github.io/ww2-fleet-midway/midway-fleet.html) | Ships, carrier aircraft and flight deck operations |
| [**Fleet Duel**](https://animagus32.github.io/ww2-fleet-midway/fleet.html) | Deploy units, watch the battle and follow them in 3D |

## Running locally

Requires Python 3.13, `make` and a modern browser with WebGL 2 and JSON module imports. The front end uses plain HTML, CSS and JavaScript modules, so there is no build step.

```sh
make setup
make run
```

Open <http://127.0.0.1:8023/>. The server only listens on the loopback interface; run `make run PORT=8024` to use another port.

The fleet duel can optionally take its decisions from a large language model: copy `.env.example` to `.env` and fill in the service you use. The browser posts the board to the local `/api/fleet/decide` endpoint and the Python service reads the credentials. If the credentials are missing, the service is unavailable or the answer is invalid, the match keeps using the local rules AI.

## Offline exhibits

The offline exhibits pack the page, 3D models, textures, and audio into a standalone HTML file that opens straight from disk: `midway-fleet.html`.

```sh
make fleet-exhibit
```

Pre-built offline files are available on the [GitHub Releases](https://github.com/animagus32/ww2-fleet-midway/releases/latest) page. Blender source projects are excluded from releases; rebuild commands live in [tools/blender/](tools/blender/).

## Development and modelling

```sh
make check
```

This runs the Python and Node.js tests and checks the working diff for whitespace problems.

- Page logic, exhibits and replays, the WebGL scenes and the bilingual interface: [lib/](lib/)
- The GLB models, textures, audio and third-party runtime libraries the pages read: [runtime/](runtime/)
- The offline export scripts, the Blender sources and the modelling notes: [tools/](tools/)
- The Node tests for battles, scenes and replays, and the Python service and export checks: [tests/](tests/)

The modelling notes record the archival basis, the reconstruction choices and the rebuild commands. Native Blender projects (`.blend`) are large and are not published with the repository; they can be rebuilt from the sources. Running the pages and exporting the offline exhibits uses the assets under `runtime/`.

## Modelling notes

| Document | English | 中文 |
| --- | --- | --- |
| Midway · Akagi modelling notes | [English](tools/blender/akagi/README.md) | [中文](tools/blender/akagi/README.zh-CN.md) |
| Midway · carrier detail revisions | [English](tools/blender/akagi/carrier-reference-refit.md) | [中文](tools/blender/akagi/carrier-reference-refit.zh-CN.md) |
| Midway · aircraft detail revisions | [English](tools/blender/akagi/aircraft-reference-refit.md) | [中文](tools/blender/akagi/aircraft-reference-refit.zh-CN.md) |
| Midway · fleet detail and historical review | [English](tools/blender/akagi/fleet-detail-refit/historical-review.md) | [中文](tools/blender/akagi/fleet-detail-refit/historical-review.zh-CN.md) |
| Articulation (moving parts) modelling notes | [English](tools/blender/articulation/README.md) | [中文](tools/blender/articulation/README.zh-CN.md) |


## Kernel snapshot

This repository carries a snapshot of [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core): `d2c69e85b329d0a6054b8c3f5fd6d2c208610e79`. The kernel files sit at **the same relative paths**, so module references and asset manifests need no rewriting.

- Snapshot manifest: [vendor/core-manifest.json](vendor/core-manifest.json) (per-file sha256)
- Shared sea textures: `runtime/fleet/`; third-party runtime and licences: `runtime/vendor/`

Change the kernel in the source workspace and re-materialise this repository; do not edit snapshot files here.

## Explore the series

| Repository | Contents | Live site |
| --- | --- | --- |
| [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core) | The browser kernel shared by the WWII fleet and land exhibitions: i18n, the Three.js runtime, model and sea loading, audio and projection helpers, shared sea textures and the modelling method. | [Live Site](https://animagus32.github.io/ww2-fleet-core/) |
| [ww2-fleet-denmark](https://github.com/animagus32/ww2-fleet-denmark) | The Denmark Strait, 24 May 1941: a model exhibit of Hood, Prince of Wales, Prinz Eugen and Bismarck, plus a battle replay that follows the historical timeline. | [Live Site](https://animagus32.github.io/ww2-fleet-denmark/) |
| [ww2-fleet-yamato](https://github.com/animagus32/ww2-fleet-yamato) | Yamato as she was in April 1945: close views of the bridge, forward deck, stern and waterline, a side-by-side comparison with Haruna at the same scale, and a version merged from two source models. | [Live Site](https://animagus32.github.io/ww2-fleet-yamato/) |
| [ww2-tank-battle](https://github.com/animagus32/ww2-tank-battle) | Playable 3D WWII tank battle in the browser: 10 tanks across 4 nations (US/DE/SU/IT), 2 switchable Normandy battlefields, real-engine Web Audio synthesis, a 10-tank 3D exhibit, and a 54-second orchard encounter. | [Live Site](https://animagus32.github.io/ww2-tank-battle/) |

## Sources, credits and licence

The exhibit pages and the matching Blender notes list the photographs, models and reference material they rely on. When reusing third-party assets, follow the licence and attribution of the original work. The original code in this repository is MIT licensed — see [LICENSE](LICENSE); third-party assets keep their own terms.

- The browser runtime licences ship with the library files: [Three.js](runtime/vendor/three.LICENSE) · [meshoptimizer](runtime/vendor/meshoptimizer.LICENSE)
