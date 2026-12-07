# 二战舰队 · 中途岛

1942 年 6 月中途岛：赤城号与约克城号三维展览、舰载机与甲板作业展示，以及可回放的单人舰队对决。

[English](README.md) | **中文**

[![在线体验](https://img.shields.io/badge/立即开玩-在线版-2ea44f?style=for-the-badge)](https://animagus32.github.io/ww2-fleet-midway/fleet.html) [![离线单文件](https://img.shields.io/badge/下载-单文件离线版-1f6feb?style=for-the-badge)](https://github.com/animagus32/ww2-fleet-midway/releases/latest) [![MIT 许可](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

[![二战舰队 · 中途岛](docs/media/midway.gif)](https://animagus32.github.io/ww2-fleet-midway/fleet.html)

二战舰队 · 中途岛 是 [二战舰队与陆战](https://github.com/animagus32/ww2-fleet-core) 系列的独立场景仓库，共用同一套浏览器内核与多语言运行时，可单独克隆、运行与导出。

## 核心亮点

- 赤城号与约克城号三维展览：含升降机、甲板作业与舰载机起降活动件演示
- 固定步长单人中途岛舰队对决：支持海图布阵、三维跟拍、战损进水与赛后时间轴回放
- 可选接入本机大模型战术参谋（`POST /api/fleet/decide`），无密钥时自动回退本地规则 AI
- 支持一键导出单文件离线版（`make fleet-exhibit`）

## 在线试玩与浏览

| 页面 | 内容 |
| --- | --- |
| [**中途岛舰队展览**](https://animagus32.github.io/ww2-fleet-midway/midway-fleet.html) | 赤城号、约克城号、舰载机与甲板作业 |
| [**舰队对决**](https://animagus32.github.io/ww2-fleet-midway/fleet.html) | 在海图上布阵、交战并三维跟拍 |

## 本地运行

需要 Python 3.13、`make` 和支持 WebGL 2 与 JSON 模块导入的现代浏览器。前端使用原生 HTML、CSS 和 JavaScript 模块，无需前端构建。

```sh
make setup
make run
```

浏览器打开 <http://127.0.0.1:8023/>。服务仅监听本机；如需更换端口，运行 `make run PORT=8024`。

舰队对决可选用大模型决策：把 `.env.example` 复制为 `.env` 并填写所用服务的配置，浏览器通过本机 `/api/fleet/decide` 提交盘面，模型 API Key 只由后端读取。凭据缺失、服务不可用或响应无效时，对局继续使用本地规则 AI。

## 离线展品

离线展品将页面、三维模型、贴图与音频打包进单个 HTML 文件，断网双击即可运行：`midway-fleet.html`。

```sh
make fleet-exhibit
```

也可以直接在 [GitHub Releases](https://github.com/animagus32/ww2-fleet-midway/releases/latest) 下载打包好的单文件。Blender 原生工程不随 Release 分发，重建命令见 [tools/blender/](tools/blender/) 下的建模说明。

## 开发与建模

```sh
make check
```

该命令运行 Python 和 Node.js 测试，并检查 Git 差异中的空白符问题。

- 页面逻辑、展览与回放、WebGL 场景和中英文界面：[lib/](lib/)
- 网页读取的 GLB 模型、贴图、音频和第三方运行库：[runtime/](runtime/)
- 离线导出脚本、Blender 重建源码和建模说明：[tools/](tools/)
- Node 对战、场景与回放测试，Python 服务与导出校验：[tests/](tests/)

建模说明记录史料依据、复原取舍和重建命令。原生 Blender 工程（`.blend`）体积较大，不随仓库发布；按各目录的建模说明可从源码重建。运行网页和导出离线展品使用 `runtime/` 内的资产。

## 建模说明

| 文档 | English | 中文 |
| --- | --- | --- |
| 中途岛 · 赤城号建模说明 | [English](tools/blender/akagi/README.md) | [中文](tools/blender/akagi/README.zh-CN.md) |
| 中途岛 · 航母细节修订 | [English](tools/blender/akagi/carrier-reference-refit.md) | [中文](tools/blender/akagi/carrier-reference-refit.zh-CN.md) |
| 中途岛 · 舰载机细节修订 | [English](tools/blender/akagi/aircraft-reference-refit.md) | [中文](tools/blender/akagi/aircraft-reference-refit.zh-CN.md) |
| 中途岛 · 舰队细节与史料复核 | [English](tools/blender/akagi/fleet-detail-refit/historical-review.md) | [中文](tools/blender/akagi/fleet-detail-refit/historical-review.zh-CN.md) |
| 活动件（可动部位）建模说明 | [English](tools/blender/articulation/README.md) | [中文](tools/blender/articulation/README.zh-CN.md) |


## 内核快照

本仓库携带 [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core) 的内核快照：`963a9d3b18f3304048e56e1fd21dfba096a7931a`。内核文件按**相同相对路径**存放，因此模块引用与资源清单无需改写。

- 快照清单：[vendor/core-manifest.json](vendor/core-manifest.json)（逐文件 sha256）
- 共享海面贴图：`runtime/fleet/`；第三方运行库与其许可证：`runtime/vendor/`

修改内核请在单体工作区完成，再由发布脚本重新物化本仓库；不要单独改动快照文件。

## 系列其他场景

| 仓库 | 内容 | 在线站点 |
| --- | --- | --- |
| [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core) | 二战舰船与陆战展览共用的浏览器内核：i18n、Three.js 运行时、模型与海面加载、音效与放映工具、共享海面贴图与建模方法。 | [在线体验](https://animagus32.github.io/ww2-fleet-core/) |
| [ww2-fleet-denmark](https://github.com/animagus32/ww2-fleet-denmark) | 1941 年 5 月 24 日丹麦海峡：胡德、威尔士亲王、欧根亲王与俾斯麦的模型展览，以及按时间轴播放的交战回放。 | [在线体验](https://animagus32.github.io/ww2-fleet-denmark/) |
| [ww2-fleet-yamato](https://github.com/animagus32/ww2-fleet-yamato) | 1945 年 4 月最终型的大和号：舰桥、前甲板、舰艉与水线近景，与榛名号同尺度并航对照，以及两份来源模型合建的版本。 | [在线体验](https://animagus32.github.io/ww2-fleet-yamato/) |
| [ww2-tank-battle](https://github.com/animagus32/ww2-tank-battle) | 1944 年夏诺曼底：浏览器即玩的 3D 坦克对战（美/德/苏/意 4 阵营 10 款坦克、2 张可切换战场、实车引擎 Web Audio 实时合成）、10 车三维装甲展览与 54 秒果园遭遇沙盘。 | [在线体验](https://animagus32.github.io/ww2-tank-battle/) |

## 史料、署名与许可

展览页面与对应的 Blender 建模文档列出照片、模型和参考资料的来源。复用第三方资产时，请遵循对应作品的许可与署名要求。本仓库的原创代码采用 MIT 许可，见 [LICENSE](LICENSE)；第三方素材按其原许可提供。

- 浏览器运行库的许可随库文件提供：[Three.js](runtime/vendor/three.LICENSE) · [meshoptimizer](runtime/vendor/meshoptimizer.LICENSE)
