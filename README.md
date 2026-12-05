# WWII Fleets · Midway

Midway, June 1942: a three-dimensional exhibit of Akagi and Yorktown, carrier aircraft and flight deck operations, plus a replayable single-player fleet duel.

**English** | [中文](README.zh-CN.md)

Repository: <https://github.com/animagus32/ww2-fleet-midway> ·
Live site: <https://animagus32.github.io/ww2-fleet-midway/>

WWII Fleets · Midway is a standalone repository of the WWII Fleets project. It shares one browser kernel with the other scenes — see [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core).

## Pages

| Page | Contents |
| --- | --- |
| [Midway Fleet Exhibit](midway-fleet.html) | Ships, carrier aircraft and flight deck operations |
| [Fleet Duel](fleet.html) | Deploy units, watch the battle and follow them in 3D |

## Running locally

Requires Python 3.13, `make` and a modern browser with WebGL 2 and JSON module imports. The front end uses plain HTML, CSS and JavaScript modules, so there is no build step.

```sh
make setup
make run
```

Open <http://127.0.0.1:8023/>. The server only listens on the loopback interface; run `make run PORT=8024` to use another port.

The fleet duel can optionally take its decisions from a large language model: copy `.env.example` to `.env` and fill in the service you use. The browser posts the board to the local `/api/fleet/decide` endpoint and the Python service reads the credentials. If the credentials are missing, the service is unavailable or the answer is invalid, the match keeps using the local rules AI.

## Offline exhibits

The offline exhibits pack the page, the models, the textures and the audio into a single HTML file that opens straight from the browser. This repository ships the following offline exhibits: `midway-fleet.html`.

```sh
fleet-exhibit: ## 导出中途岛离线展览
	$(PYTHON) tools/export_fleet_exhibit.py dist/midway-fleet.html
```

Every exhibit is also distributed as a GitHub Release attachment. The Blender projects are not part of the release; the rebuild commands live in the modelling notes under [tools/blender/](tools/blender/).

## Development and modelling

```sh
make check
```

This runs the Python and Node.js tests and checks the working diff for whitespace problems.

- Page logic, exhibits and replays, the WebGL scenes and the bilingual interface. [lib/](lib/)
- The GLB models, textures, audio and third-party runtime libraries the pages read. [runtime/](runtime/)
- The offline export scripts, the Blender sources and the modelling notes. [tools/](tools/)
- The Node tests for battles, scenes and replays, and the Python service and export checks. [tests/](tests/)

The modelling notes record the archival basis, the reconstruction choices and the rebuild commands. The native Blender projects (`.blend`) are large and are not published with the repository; they can be rebuilt from the sources. Running the pages and exporting the offline exhibits uses the assets under `runtime/`.

## Modelling notes

| Document | English | 中文 |
| --- | --- | --- |
| Midway · Akagi modelling notes | [English](tools/blender/akagi/README.md) | [中文](tools/blender/akagi/README.zh-CN.md) |
| Midway · carrier detail revisions | [English](tools/blender/akagi/carrier-reference-refit.md) | [中文](tools/blender/akagi/carrier-reference-refit.zh-CN.md) |
| Midway · aircraft detail revisions | [English](tools/blender/akagi/aircraft-reference-refit.md) | [中文](tools/blender/akagi/aircraft-reference-refit.zh-CN.md) |
| Midway · fleet detail and historical review | [English](tools/blender/akagi/fleet-detail-refit/historical-review.md) | [中文](tools/blender/akagi/fleet-detail-refit/historical-review.zh-CN.md) |
| Articulation (moving parts) modelling notes | [English](tools/blender/articulation/README.md) | [中文](tools/blender/articulation/README.zh-CN.md) |


## Kernel snapshot

This repository carries a snapshot of [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core): 717c814e54983afa974be9ee99b6d2c6df15d429. The kernel files sit at **the same relative paths**, so module references and asset manifests need no rewriting.

- Snapshot manifest: [vendor/core-manifest.json](vendor/core-manifest.json) (per-file sha256)
- Shared sea textures: `runtime/fleet/`; the third-party runtime and its licences: `runtime/vendor/`

Change the kernel in the project workspace and re-materialise this repository; do not edit the snapshot files here.

## Sources, credits and licence

The exhibit pages and the matching Blender notes list the photographs, models and reference material they rely on. When reusing third-party assets, follow the licence and attribution of the original work. The original code in this repository is MIT licensed — see [LICENSE](LICENSE); third-party assets keep their own terms.

- The browser runtime licences ship with the library files. [Three.js](runtime/vendor/three.LICENSE) · [meshoptimizer](runtime/vendor/meshoptimizer.LICENSE)
- Reference model credits and download sources: [参考模型/](参考模型/) (the folder name is kept from the source project).
