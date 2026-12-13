# 赤城号 · 1942 年的印度洋与中途岛

[English](README.md) | **中文**

印度洋场景以 1942 年春为背景。打开 `akagi-1942.blend` 可旋转、编辑整舰。主相机从左舷舰艏方向俯看；`akagi-underway.png` 是该机位的 Cycles 静帧。`views` 另存水线低机位、右舷舰艉、舰桥和后甲板特写，以及隐藏海面后的四面检查图。

## 中途岛网页舰载机

展览、甲板放飞、舰队对决和模型库使用下列 Sketchfab 原件的适配版。将原作下载为 GLB，按表中文件名保存到仓库根目录的 `参考模型/Sketchfab-中途岛/`。

| 文件 | 作品和作者 | 许可 |
| --- | --- | --- |
| `zero.glb` | [A6M2](https://sketchfab.com/3d-models/mitsubishi-a6m2-zero-zeke-d701787b75fa4c979792b0c0c14221e2) · Savinien B. | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `val.glb` | [D3A1](https://sketchfab.com/3d-models/aichi-d3a1-type-99-carrier-bomber-ai-208-de101e23e4e044b2909135416d8755d8) · mgg8 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `wildcat.glb` | [F4F](https://sketchfab.com/3d-models/grumman-f4f-wildcat-airplane-ac26b8bf6be44ba7b903ca7fbdedf7e4) · Kohl 3D | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `dauntless.glb` | [SBD-3](https://sketchfab.com/3d-models/douglas-sbd-3-685c95ec16a94c1b8d500615e5d3ec0f) · PaintedTarget | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `devastator.glb` | [TBD-1](https://sketchfab.com/3d-models/douglas-tbd-1-devastator-1512-69294e0095454229970945e947161a0e) · mgg8 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

[重建脚本](sketchfab_aircraft.py) 保留 UV 和原作造型，统一比例和朝向，按转轴拆出螺旋桨和舵面。F4F 和 SBD-3 的星徽按机身和机翼曲面投影，F4F 原作未注明具体亚型。A6M2 保留作者的绿色涂装。机号、色彩与机位是展示选择，不能用于确认 1942 年 6 月的特定单机。[美国海军舰载机照片](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/ac-usn22/t-types/tbd-sb.htm)

[座舱机组](flight_crew.py)沿用甲板人员的 MakeHuman HM08 头部网格（CC0）。每架飞机都有驾驶员，D3A1、SBD-3 和 TBD-1 另有一名后座观察员。姿势、服装颜色和座位安排为展览推定。坐姿和飞行装备参考[美国海军照片](https://www.history.navy.mil/our-collections/photography/us-people/t/thach-john-s.html)，飞行帽拼缝和耳垫参考[史密森尼博物馆收藏的日本飞行帽](https://postalmuseum.si.edu/object/nasm_A19772512000)。A6M2 和 SBD-3 保留原舱框，将玻璃改为透明。展览中点击**座舱**可近距离查看机组。

在根目录运行，需要 Blender 5.3、Node.js、npm 和 cwebp。可在命令末尾加 `-- zero` 单独重建一架。旧版 Blender 展览和下文的历史对照图保留当时的机体。网页机体已包含活动部件，无需再叠加旧的细节层和裁切数据。

```sh
rtk blender -b --factory-startup --python-exit-code 1 -P tools/blender/akagi/sketchfab_aircraft.py
rtk make fleet-exhibit model-library
```

### 赤城号微缩陈列样件

可编辑样件（`miniature/akagi-miniature.blend`） · [全舰渲染](miniature/akagi-miniature.png)

样件沿用 1942 年 4 月出击版的原生舰体、旧化材质和八架停放的九九式舰爆。舰岛与甲板标线的依据见下文「照片依据」。树脂海面、胡桃木底座、黄铜铭牌与棚拍灯光属于陈列设计。合成器中的「Ink strength」控制舰壳、甲板边缘、舰岛与烟囱的描边浓度。

使用 Blender 5.3 可从本目录运行 `blender -b --factory-startup --python-exit-code 1 -P miniature/build.py` 重建样件。打开样件按 F12 可渲染全舰视角。

[同机位风格对照](miniature/akagi-style-comparison.jpg) · [海上写实版渲染](miniature/akagi-at-sea.png) · 海上写实版工程（`miniature/akagi-at-sea.blend`）

海上版使用同一台左舷舰艏相机、同一艘舰和相同的八架停机，呈现自然日光、开阔海面与舰艉航迹。光线、浪况和白沫分布为展示构图。已有微缩样件后，运行 `blender -b --factory-startup --python-exit-code 1 -P miniature/build_at_sea.py` 即可重建海上版。

[海上写实短片](miniature/akagi-at-sea.mp4) · [微缩描边短片](miniature/akagi-miniature.mp4)。两段均为 6 秒，从对照图的左舷舰艏机位沿同一条弧线绕向舷侧。使用 Blender 和 FFmpeg，从本目录运行 `blender -b miniature/akagi-at-sea.blend --python-exit-code 1 -P miniature/render_style_film.py` 可重渲染海上版，将输入换成 `miniature/akagi-miniature.blend` 可重渲染微缩版。

### 中途岛 · 赤城与约克城

[中途岛舰队展览](https://animagus32.github.io/ww2-fleet-midway/) · 可编辑 Blender 工程（`fleet-detail-refit/midway-fleet.blend`） · [日方四舰近景对照](fleet-detail-refit/japanese-comparison.jpg) · [美方四舰近景对照](fleet-detail-refit/us-comparison.jpg) · [海况前后对照](fleet-detail-refit/water-comparison.jpg)

展览首页沿用赤城号的黄昏壁纸。点「浏览三维模型」进入约克城的清晨视角，也可以从下方直接选择舰艇或飞机。选择“甲板作业”或“舰艏防护”可查看轮挡旁的人员和栏索上的床垫，其他舰艇通过“细节近景”查看各自的修订。开启“环境声”后，飞越的飞机随观察位置改变声音方向和音高。舰身随长涌起伏，交错的短浪在波峰上留下断续白沫。历史照片和各处造型的推定说明收在“模型资料”中。

七艘水面舰的「舰艏浪花」近景能看到左右舷依各自迎浪情况卷起水幕，舰艏抬起后水花逐渐散开。「风中旗帜」近景可观察从旗绳传向旗尾的阵风。五种单机页面可切换飞行与外形检查，飞行时螺旋桨转动，发动机声随观察距离和方向变化。开启系统「减少动态效果」时，点「进入飞行」即可起飞。迎浪与布面运动均为海况的视觉近似。

在水面舰上点炮座或炮管可单独演示开炮。「舰炮演示」会带观众靠近一处炮位，也可用其中的「开炮」按钮触发。炮管短促后坐并回位，闪光从模型的炮口发出。烟团随舰身驶过而落在后方，炮声受「环境声」开关控制。约克城炮位对应 `yorktown.py` 的舷廊模型，其余六舰读取 GLB 已有的炮座顶点分组。声光强度和烟团消散时间按展览观感设定。

单机模型也可点桨叶或桨毂启停。静止时可观察实心桨叶和叶尖，运转后出现旋转虚影。实时材质沿用下方五种飞机的模型和对照资料。座舱玻璃正面较透，掠射角处的天空反光较强。布面保留哑光，金属蒙皮的露底处反光更集中。玻璃反光、涂层粗糙度与舰身水线的湿漆过渡均为陈列光照下的视觉推定。

实时展览在长涌上叠加两个方向的风浪和细波纹。远处反光逐渐收敛，近处的白沫沿波峰分段出现。舰艏起伏与两舷水幕继续取样同一组长涌。

五种飞机的精修以各亚型的照片与模型为依据。野猫核对收轮后外露的轮面、折翼转轴和短座舱盖。零式二一型补机罩下缘进气口和短翼尖折线。九九式舰爆按照片调整轮罩拼缝、翼下连接处与长座舱轨道。无畏补机罩进气口和座舱轨道，调整镂孔襟翼的边缘。蹂躏者补座舱侧窗细部、折翼线和下翼面波纹。照片看不清的紧固件与拼缝按模型比例推定。[Eduard 野猫图集](https://www.eduard.com/eduard/plastic-kits/profipack/aircraft/1-48/f4f-4-wildcat-early-1-48.html) · [田宫零式二一型图集](https://www.tamiya.com/english/products/60317/index.html) · [Airfix 九九式舰爆与赤城起飞原照](https://uk.airfix.com/community/blog-and-news/workbench/eastern-bloc-attacker-update-and-vintage-pearl-harbor-classic) · [中途岛当日无畏](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-312000.html) · [蹂躏者全尺寸复原模型](https://www.midway.org/visit/our-exhibits/tbd-devastator-exhibit)

从精修版工程运行 `blender -b fleet-detail-refit/midway-fleet.blend --python-exit-code 1 -P refine_exhibit_aircraft.py -- /tmp/midway-airframes`，即可重建这些局部网格。输出包括可编辑工程和 `airframe-details/` 中的七个 GLB，涵盖五种单机和两艘航母的停机。用 gltfpack 的 `-cc -km -mi -vp 16 -vn 12` 压缩后，更新 `runtime/fleet/exhibit/airframe-details/`，再运行 `make fleet-exhibit`。

八艘舰的表面处理对照了不同部位的服役痕迹。船壳钢板加入肋骨起伏（oil-canning）、搭接板缝高光阴影与水线海藻盐壳分层，上层建筑与烟囱区补充拼接板缝、滴水暗带和顺风烟炱。赤城看下弯烟囱喷淋冷却管与桧木甲板着舰橡胶痕，榛名看塔式舰桥各层防风帆布、斜梯与 10 米测距仪，岚和野分补充舰桥窗格、烟囱蒸汽管与艉部深水炸弹滑轨，北安普敦补上早期 SC 雷达与救生筏，哈曼补上 Mk 37 指挥仪、Mk 4 雷达与深弹轨。约克城补齐前后 Mk 37 指挥仪与 Mk 4 火控雷达、烟囱蒸汽管与防火星栅格、右舷走道弹药箱和折叠天线，并强化横铺木板 20-B 蓝漆磨露木纹、系留轨油垢与升降机边缘磨痕。鹦鹉螺补齐甲板系缆柱、逃生舱手轮、围壳防浪缘与 SD 雷达天线，水下船壳保留湿漆与泄水口流痕。服役痕迹与局部小件位置均参照实舰档案与 1:350 模型并含视觉推定。[约克城 1942 年 6 月 4 日航行照片](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-21627.html) · [鹦鹉螺 1942 年 4 月改装后照片](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29177.html)

从展览下方的「中途岛」进入环礁，再切换沙岛水上机基地、东岛跑道和沙岛防护设施。跑道、机库、码头和掩体采用 1941 年航拍及 1942 年的遗址与照片为依据。岛间距离、建筑间距和少量植被位置因展示需要做了简化。鹦鹉螺页有独立的立体声合成音效，随播放、暂停、静音和艉部近景同步。浏览器需要一次用户交互才能播放音频，直接打开潜艇链接时可以点「开启潜艇声」。[国家公园管理局遗址说明](https://www.nps.gov/articles/world-war-ii-facilities-at-midway.htm) · [1941 年中途岛航拍](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-451086.html)

用带 NumPy 和 Pillow 的 Python 运行 `python3 surface_maps.py /tmp/midway-finish`。随后用 `blender -b fleet-detail-refit/midway-fleet.blend --python-exit-code 1 -P refresh_historical_exhibit.py -- /tmp/midway-finish /tmp/midway-historical.blend` 更新工程中的船体贴图、飞机涂装与环礁。网页环礁用 `blender -b --factory-startup --python-exit-code 1 -P watch_atoll.py -- /tmp/midway-atoll.glb` 导出，保留顶点颜色并经 gltfpack 压缩至共享资产目录。

工作台的 `/midway-fleet.html` 与 `/fleet.html` 使用仓库根目录下 `runtime/fleet/catalog.json` 登记的模型、表面材质和海面贴图。舰艏、甲板等精修件保留各自舰体的局部坐标，模型近景的镜头位置维护在 `lib/fleet-lenses.mjs`。展览的章节、人员和录音由 `lib/fleet-exhibit/` 与 `runtime/fleet/exhibit.json` 提供。

网页海面叠加两层速度和尺度不同的风浪。贴图记录多个波长与方向的坡度，以及缩小时用于柔化反光的坡度平方。长涌浪仍与船体起伏共用相位，尾流随各舰的位置和航向移动。在仓库根目录使用带 NumPy 和 Pillow 的 Python 运行 `python3 tools/blender/akagi/fleet-detail-refit/wind_sea.py` 可重建风浪贴图。[赤城编队海面同机位对照](fleet-detail-refit/web-sea-comparison.jpg)

约克城可以切到舰岛、右舷走道和空中机群。舰岛补上指挥室窗带、信号平台挡板、桅杆部件和舷外停机支架。「空中机群」会跟拍两架 SBD-3。在「中途岛 → 沙岛 · 五月增援」可以看 5 月 26 日抵达的小鹰号 APV-1，「近岸小艇」可以看两艘同期式样的木质小艇。小艇布置、停泊位置和飞行轨迹按展览构图安排。[约克城干船坞原照](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-13065.html) · [SBD-3 档案照片](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-32235.html) · [小鹰号舰史](https://www.history.navy.mil/research/histories/ship-histories/danfs/k/kitty-hawk-apv-1-i.html)

展览底部的「LST-1 登陆舰」打开 1942 年末的舰型展项，可看全舰、依次开启的艏门与坡道、艉部舰桥。船型以本舰 1942 年 12 月的在航原照和同年侧照为依据，舱门展开的外观参照本舰 1943 年原照。涂色与水下轮廓为近似。[美国海军 NH 97857](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-97000/NH-97857.html) · [同舰侧面与艏门照片](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/sh-usn/usnsh-l/lst1.htm)

原生工程可运行 `blender -b fleet-detail-refit/midway-fleet.blend --python-exit-code 1 -P refresh_yorktown_views.py -- /tmp/midway-exhibit.blend` 重建展项。约克城近景和空中机群使用主场景的独立相机。五月增援与 12 月的 LST-1 各有独立的 Blender 场景。LST-1 的 144 帧时间线包含双门开启、坡道放下与收回；全舰、艏门及艉桥机位设在第 1、36 和 144 帧。两馆活动件的重建步骤、对照图和推定见[建模记录](../articulation/README.md)。

展览只维护仓库根目录的 `midway-fleet.html`、`lib/fleet-exhibit/` 和共享资产。日常从仓库根目录运行 `make fleet-exhibit`，生成唯一用于断网打开和单文件分享的 `dist/midway-fleet.html`。天气栏的「云雾」控制新增高低云层。贴海的雾随播放漂移，舰桥、甲板和小艇近景会自动淡出近海雾。Blender 主场景用独立的 `Weather • maritime clouds and sea mist` 集合维护体积云与海雾。

在本目录重新制作八舰精修件时，用 Blender 导出局部模型，再用 gltfpack 压缩并发布到共享目录。两个网页在下次加载时使用同一批文件。

```sh
blender -b small-craft-refit/akagi-tenders.blend --python-exit-code 1 -P fleet-detail-refit/build.py -- fleet-detail-refit/midway-fleet.blend /tmp/midway-web
python3 fleet-detail-refit/package.py /tmp/midway-web ../../../dist/midway-fleet.html /path/to/node_modules
```

可编辑 Blender 工程（`akagi-1942-midway-watch.blend`） · [日英双语场景高清短片](akagi-1942-midway-watch.mp4) · [六舰实舰与模型逐艘对照](akagi-fleet-comparison.jpg) · [40 秒立体声试听](akagi-1942-midway-watch.m4a) · [日英战场呼喊试听](akagi-deck-shouts.m4a)

在「模型资料 → 舰队精修对照与航行片段」中可离线查看日舰、美舰与潜艇、海况三组对照，并播放 12 秒海况示例。实时视图使用与 Blender 工程对应的碎浪和舰船尾流贴图。

约克城（CV-5）、企业（CV-6）和大黄蜂（CV-8）是美军参战航母。这里复原约克城，配以第 17 特遣舰队的哈曼。舰岛、三烟道与升降机按美海军舰船局布置图建模，8 架 SBD 和 6 架 TBD 的停放参考 6 月 4 日照片。影片在约 18 秒展示约克城全舰，约 31 秒切到飞行甲板。晨昏、系留位置、舰距及海况为艺术还原。[美军编成](https://www.history.navy.mil/research/library/online-reading-room/title-list-alphabetically/c/composition-of-us-forces.html) · [约克城甲板照片](https://www.history.navy.mil/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-21627.html)

网页选择「约克城号 → 编队全景」可查看约克城与哈曼。七艘水面舰都有独立的烟囱排烟，赤城由右舷向下排出。网页设有「开启海况声」「开启配乐」，影片混入轮机、螺旋桨、风浪与原创管弦配乐。中途岛单列为地理切镜。

选择「鹦鹉螺 → 艇艉双桨」可查看两副桨叶和后方扰流。五种单机视角可用「转动螺旋桨 / 暂停螺旋桨」检查桨叶；舰队里飞行中的桨随场景播放，两艘航母各有两架停机在暖机。机身排气污迹和翼根踩踏痕按机型布置，艇壳的水线和泄水痕使用局部材质。第 7 秒前后的野猫跟拍和第 14 秒前后的艇艉镜头适合查看动画。桨速、曝光残影与水下扰流按观看尺度调整。[鹦鹉螺号改装后实照](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29177.html)

网页的 54 秒循环经过编队航行、空袭警报、甲板损管和重新集结。空袭和损管采用急喊和带喘气的回应。点击「开启人声」，日舰播放日语、美舰播放英语。可暂停、跳转，进入「甲板岗位 → 人物特写」，或从赤城全舰进入「中途岛」。选择野猫、无畏后，可切换俯视和仰视核对两翼星徽。减少动态效果的系统设置下默认暂停。

新增 68 名水兵分布在赤城、榛名、岚、野分、北安普敦及哈曼的岗位上。甲板加入 61 个沙包、卷起的水带、器材箱和通道磨痕。人物使用 MakeHuman 的皮肤 UV、眼球与年龄形态，信号员手臂有独立动画。影片中可看到沙岛和东岛的低平轮廓。展示距离经过压缩，编队动作、MiniMax Speech 2.8 HD 生成的 16 条日英对白和甲板岗位属于场景创作。[MakeHuman 系统资产](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [中途岛历史设施](https://www.nps.gov/articles/world-war-ii-facilities-at-midway.htm) · [美军航空机徽沿革](https://www.history.navy.mil/research/histories/naval-aviation-history/aircraft-markings.html)

「模型资料 → 六艘舰艇」逐艘提供实舰原照、比例模型及简化之处。岚和野分使用各自试航照校对，主体网格仍然共用。北安普敦缩短前烟囱，哈曼补上改良 12 号舷侧迷彩。鹦鹉螺水下轮廓、各舰小艇位置、索具与涂装边界均含推定。

赤城的轻机枪座位于飞行甲板边缘下方，烟囱后的带罩座台低一层。北安普敦的飞机吊机、弹射架与机枪座分开，哈曼的近景使用单管外形。档案远景难以辨认的小座位与支架按比例模型和现有舰体推定。[三舰同机位修改对照](akagi-gallery-comparison.jpg) · [赤城两舷与局部图集](https://schizophonic9.com/re3/hasegawa_akagi_f.html) · [北安普敦 NH 97808](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-97000/NH-97808.html) · [田宫哈曼成品](https://www.tamiya.com/english/products/31911/index.html)

赤城、榛名、岚、野分、北安普敦、哈曼和鹦鹉螺各有独立的表面贴图。舷窗与锚孔下的流锈、起伏的干盐线、烟炱和局部补漆依舰体坐标定位。飞行甲板保留木纹，水带旁的湿木反光强于走道上的干木。痕迹的位置与程度属于美术推定。[表面材质同机位对照](akagi-surface-comparison.jpg)

调整材质时，用带 NumPy 和 Pillow 的 Python 运行 `python3 surface_maps.py /tmp/akagi-maps`。在 Blender 后台打开源工程，运行 `-P surface_finish.py -- /tmp/akagi-maps /新目录/akagi-1942-midway-watch.blend`。在已有材质版上重跑会更新内嵌贴图。着色节点组在材质编辑器里以 `Finish |` 开头。展览使用 `runtime/fleet/exhibit.json` 中登记的共享贴图。离线导出时会将贴图内嵌到网页。

在本目录重建值更版时，先生成日英配音，再打开舰队版工程运行新建模脚本。使用本项目 Python 环境、Blender、FFmpeg 和 MiniMax 中国站。生成配音读取现有的 MINIMAX_API_KEY，日英各使用三种音色。已交付的网页和视频可直接离线打开。

```sh
../../../.venv/bin/python watch_viewer/voice_lines.py /tmp/akagi-watch-work/voices
blender -b akagi-1942-midway-fleet.blend --python-exit-code 1 -P build_watch.py -- /tmp/akagi-watch-work
blender -b akagi-1942-midway-watch.blend --python-exit-code 1 -P watch_film.py -- /tmp/akagi-watch-work
```

### 中途岛 · 舰队版

[播放 40 秒高清成片](akagi-1942-midway-fleet.mp4) · 打开可编辑工程（`akagi-1942-midway-fleet.blend`） · [六帧镜头对照](akagi-fleet-review.jpg)

约第 8 秒，岚号与野分号出现在赤城侧方。约第 17 秒，镜头转到北安普敦号。第 22 至 25 秒展示 TBD-1 的机腹鱼雷分离、落水及水面尾迹。第 32 秒可见哈曼后甲板的开放式枪位和人员。视角跨越不同海域，舰间距、光线、开火和投雷时序为影片创作。

两艘阳炎型驱逐舰采用同级舰照片核对艏楼、双烟囱及艉部层叠炮位。美舰则分别按北安普敦与哈曼的实舰照片建模。TBD-1 依照战时原照和博物馆展品制作长座舱、机翼波纹及两侧轮廓。色彩、局部设备与人物均含推定。[吴市海事历史科学馆图集中的雪风](https://commons.wikimedia.org/wiki/File:Yukikaze_2.jpg) · [NH 94596 北安普敦](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/h94000/h94596.jpg) · [哈曼原照 NH 96827、NH 96828](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/sh-usn/usnsh-h/dd412.htm) · [中途岛 TBD-1 战时照片 80-G-21668](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-21668.html) · [TBD 博物馆展品](https://www.midway.org/visit/our-exhibits/tbd-devastator-exhibit)

在本目录从黄昏版重建舰队、镜头、特效及立体声音轨。渲染时使用本版专属的空帧目录。

```sh
blender -b akagi-1942-midway-dusk.blend --python-exit-code 1 -P build_fleet_film.py
blender -b akagi-1942-midway-fleet.blend --python-exit-code 1 -P render_midway.py -- /tmp/akagi-fleet-frames
```

### 中途岛 · 榛名与舰载机外观精修

可编辑工程（`akagi-1942-midway-refit.blend`） · [榛名同机位与飞机正交对照](akagi-refit-review.jpg)

[播放黄昏版高清短片](akagi-1942-midway-dusk.mp4) · 打开黄昏版影片工程（`akagi-1942-midway-dusk.blend`）。40 秒，1920 × 1080，每秒 24 帧，立体声。约第 10 秒可见榛名全舰、双烟囱与艏浪，约第 18 秒切到三架 SBD-3 的空中编队。黄昏光线和镜头时序为影片编排。

榛名重新制作了塔式舰桥、双烟囱、桁架、舰载艇和舷侧细部，舰桥的部分平台与索具布置按照片近似复原。F4F-4、SBD-3、A6M2 和 D3A1 分别重建了机体，主翼与水平尾翼共用左右镜像截面。网页可在四架飞机的独立视角中切换正视、俯视和侧视。机型参考链接收在网页的「模型资料」里。

在本目录执行 `blender -b akagi-1942-midway-crew.blend --python-exit-code 1 -P refit_midway.py` 可从船员精修工程再生成本版 Blender 文件。

### 中途岛 · 1942 年 6 月 4 日

打开修订版 Blender 工程（`akagi-1942-midway-revised.blend`） · [同机位前后对照与近景样帧](midway-revision-details.jpg)。修订版时间线为 40 秒，新增一个甲板镜头和一个潜艇近景。赤城后甲板停放 8 架九九式舰爆，中前部布置 6 架零战。14 架飞机可在集合 `18 | Parked Japanese deck aircraft (14)` 一起隐藏。停机队形为影片编排。

瞭望员使用一副手持双筒望远镜，两侧目镜贴合眼位，手指握住棱镜外壳。外形和背带参考澳大利亚战争纪念馆藏的日本海军 7 倍镜。「鹦鹉螺」号的围壳、开口、桅杆及甲板线型参考 1942 年 4 月摄于马雷岛的两张实艇照片。照片能校核水面以上的轮廓，水下线型与涂装为近似复原。[馆藏望远镜 REL35602](https://www.awm.gov.au/collection/C1178180) · [潜艇侧面 19-N-29177](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/n20000/n29177c.htm) · [另一舷的外形 19-N-29179](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29179.html)

在本目录用以下两条命令重建并渲染修订版。为这一版单独指定帧目录，以免沿用旧版画面。

```sh
blender --factory-startup -b akagi-1942-midway.blend --python-exit-code 2 -P revise_midway.py
blender --factory-startup -b akagi-1942-midway-revised.blend --python-exit-code 2 -P render_midway.py -- /tmp/akagi-midway-revised-frames
```


#### 人物精修版 · 高清影片与静帧

[播放 40 秒高清影片](akagi-1942-midway-crew.mp4)。成片从完整的 14 个机位剪辑导出，分辨率为 1920 × 1080，每秒 24 帧，配立体声。

打开人物精修工程（`akagi-1942-midway-crew.blend`） · [瞭望员](crew-portraits/lookout.png) · [握镜侧面](crew-portraits/hands.png) · [甲板水手](crew-portraits/hose.png) · [同机位人物对照](crew-portraits/before-and-after.jpg)。默认场景打开人物静帧相机，镜头剪辑保存在同一工程的另一个场景。三个近景人物重做了领口、缝线与帽子，另五名甲板船员更新了头部。瞭望员双手保留从前臂到指尖的连续皮肤，按现有双筒镜和目镜位置弯曲手指。集合 `19 | Deck crew portrait details` 内的脸、眼、帽和握镜双手可以单独编辑。

白棉帽的五片帽冠、两侧透气孔、软帽檐和黑锚布章参考 1942 年 5 月配发的一顶馆藏实物。人物面貌为场景创作。头面、手臂、眼球和颜色贴图取自 MakeHuman 的 CC0 网格、系统资产与形态数据。模型与贴图已经打包。[海军白棉帽 REL31006](https://www.awm.gov.au/collection/C1006163) · [MakeHuman 系统资产与许可](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [HM08 基础网格和形态数据](https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data)

从甲板修订工程重建人物版本可在本目录执行以下命令。

```sh
blender --factory-startup -b akagi-1942-midway-revised.blend --python-exit-code 2 -P refine_midway_crew.py
```

#### 中途岛初版

[播放 40 秒战斗短片](akagi-1942-midway.mp4) · 打开可编辑的 Blender 工程（`akagi-1942-midway.blend`）。十二个机位从赤城右舷、甲板瞭望员和空中机群切入，并在交战中插入水下视角。远海战列舰取榛名号外形，潜艇取美国海军「鹦鹉螺」号 SS-168 外形。两架 F4F-4、三架 SBD-3 和两架 A6M2 单独设置飞行动画，另有两架零战停放在甲板。场景中的木板旧漆、防护袋和设备沿用原工程；六月甲板识别圆、消防水带、烟、水柱与水下光照在中途岛版中新建。

飞机、舰艇、烟水与摄影机在大纲集合 13 至 17 内编辑，合成立体声音轨和贴图已打包。中途岛海战的参战型号与战斗结果提供历史背景，机群位置、火势发展、船员动作和不同海域之间的剪接均为演绎。电影与档案影像用于构图和造型参考，影片画面和声音由本工程生成。[《决战中途岛》特效团队拆解](https://www.youtube.com/watch?v=dM9v1pMfP7I) · [美国海军的中途岛史料](https://www.history.navy.mil/browse-by-topic/wars-conflicts-and-operations/world-war-ii/1942/midway.html) · [SBD-3 当日照片](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-312000.html) · [SS-168 于 1942 年 4 月的照片](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nara-series/19-n/19-N-20000/19-N-29179.html)

在本目录执行以下命令可从旧版动画工程重建并编码中途岛版。第二条命令将中间 JPEG 保存在指定工作目录；为另一版场景渲染时请换用空目录。

```sh
blender --factory-startup -b akagi-1942-launch-film.blend --python-exit-code 2 -P build_midway.py
blender --factory-startup -b akagi-1942-midway.blend --python-exit-code 2 -P render_midway.py -- /tmp/akagi-midway-frames
```

### 紧急出击 · 甲板视角精修版

[播放 12 秒出击影片](akagi-1942-launch.mp4) · 可编辑动画工程（`akagi-1942-launch-film.blend`）。影片以 24 帧/秒播放，依次从右舷、甲板边缘和舰艏外侧跟随同一架舰爆滑跑、离舰和爬升。海浪、航迹、螺旋桨、舰旗和甲板人员手势随时间变化。立体声海风与发动机声为场景合成。动画工程含三台摄影机、切换标记和内嵌音轨，在 Blender 中选择「渲染 → 渲染动画」会输出带声音的 `akagi-1942-launch-edit.mp4`。

打开精修工程（`akagi-1942-scramble.blend`）。U 机位站在右舷甲板边缘，前景水手提着轮挡退开，中景有人示意，一架九九式舰爆滑跑，另一架已越过舰艏。V 从右舷看全舰，W 看左舷舰桥与瞭望员，X 从低处看舰艉的艇架、吊索和甲板底面。舰载机、甲板人员和远海友舰可以在 Blender 大纲视图中分别选择或隐藏。[甲板出击](scramble-views/emergency-launch.png) · [右舷全景](scramble-views/starboard-underway.png) · [舰桥](scramble-views/island-watch.png) · [舰艉](scramble-views/stern-galleries.png) · [同机位前后对照](scramble-views/before-and-after.png)

舰桥的开窗和防护袋参照 1942 年 3 月照片。飞行甲板沿用 4 月标记。舷外走道的开孔肘板、舰艉两层艇架和托架参考渡边真郎的 1:350 制作图集。照片确认此次行动从赤城放飞过九九式舰爆；十架机的站位、滑跑机尾号、信号旗、八名水手的动作和两艘远舰的位置属于展示构图。[舰桥原照](https://commons.wikimedia.org/wiki/File:Japanese_aircraft_carrier_Akagi_Deck.jpg) · [起飞原照](https://commons.wikimedia.org/wiki/File:Akagi_Aichi_D3A_Indian_Ocean_raid.jpg) · [模型细部图集](https://high-geared.com/ijn-aircraft-carrier-akagi-hasegawa350-finished02/)

三名近景人物的面部网格取自 MakeHuman HM08 的 CC0 底模，衣服、姿势、手部和随身装备在本工程内建模。天空照明使用 Poly Haven 的 CC0 全景摄影，4K 环境图连同甲板磨损、舷侧流痕和航迹三张贴图已打包。[MakeHuman HM08 来源及许可](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) · [Kloofendal 48d Partly Cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) · [Poly Haven 许可](https://polyhaven.com/license)

在本目录运行以下命令，可以从十架舰爆出击版重建精修工程，并渲染四个交付机位。

```sh
blender -b --factory-startup --python-exit-code 2 -P build_scramble.py
blender -b --factory-startup akagi-1942-scramble.blend --python-exit-code 2 -P render_scramble.py
```

### 十架舰爆出击版

打开 `akagi-1942-sortie.blend` 可查看同一艘舰的出击场景。八架九九式舰爆停在甲板上，一架正在滑跑，一架刚飞离舰艏。舰桥旁和后甲板布置了八名水手、布面沙包、轮挡、盘绳、软管和打开的工具箱。主相机 J 从右舷舰艏俯视，M 看烟口，R 从甲板看飞机离舰，T 看沙包与工具。[出击全景](sortie-views/akagi-sortie.png) · [烟口近照](sortie-views/funnel-mouth.png) · [沙包与工具](sortie-views/bags-and-gear.png)

烟囱的位置与外形按美国海军历史照片 NH 73059 校核。用飞行甲板四角与两侧边缘匹配相机后，缩窄外壳并调整了它的前后位置，右舷出口朝下并向舰艉弯折。原照片中烟口落在阴影内，口沿、隔片与围杆的细部按比例模型推定。九九式舰爆从赤城起飞有同次行动的照片可查，十架机的排列、人物与器材的位置为场景创作。[同机位原照、旧版与修订版](sortie-views/funnel-comparison.png) · [NOAA 赤城影像档案](https://oceanexplorer.noaa.gov/photogrammetry/akagi/) · [印度洋行动起飞原照](https://commons.wikimedia.org/wiki/File:Akagi_Aichi_D3A_Indian_Ocean_raid.jpg)

可交叉对看的模型如下。

- 广岛市交通科学馆的 1:500 馆藏模型表现 1938 年改装后的赤城，页面附一张实舰侧影，适合看舰身和飞行甲板的整体比例。[馆藏 No. 2191](https://www.vehicle.city.hiroshima.jp/hyperbook_web/model/detail?id=31562)
- 长谷川 1:350 Z25 有烟囱、舰桥、舰艉和俯视实拍。制作时参考了烟囱近照中外壳的转折和架空围杆。[厂方图集](https://www.hasegawa-model.co.jp/hp/catalog/z_series/z25.html) · [烟囱近照](https://www.hasegawa-model.co.jp/hp/catalog/z_series/z25_img/z25_7.jpg)
- 渡边真郎的制作记录拍到了烟囱正上方的飞行甲板底部，模型据此补入格梁和斜撑。这件作品以长谷川套件为基础，表现 1942 年 6 月的中途岛时期。本场景的甲板标记取自 4 月的照片。[制作记录第 37 回](https://high-geared.com/ijn-aircraft-carrier-akagi-hasegawa350-37/) · [成品右舷图集](https://high-geared.com/ijn-aircraft-carrier-akagi-hasegawa350-finished02/)
- Hsu.Pei.Ge 的中途岛版可在浏览器里转动，方便对看右舷和舰艉的空间关系。[Sketchfab 互动模型](https://sketchfab.com/3d-models/ijn-aircraft-carrier-akagi-midway-aef308360c8648259304fd322e5432ba)

在此目录运行以下命令可重建出击版。海面泡沫、甲板磨损和舷侧流痕图均已打包在工程内。

```sh
blender -b --factory-startup --python-exit-code 2 -P build_sortie.py
```

## 查看模型

- 在大纲视图隐藏集合 `06 | Parked aircraft` 即可清空甲板，两架飞机也可以分别选中。
- 隐藏 `07 | Ocean and ship wake` 即可查看水线以下船体、桨与舵。需要改变渲染内容时，同步关闭集合的渲染开关。
- 在集合 `08 | Daylight and cameras` 选择相机后，用「视图 → 摄像机 → 将活动物体设为摄像机」切换机位。A 为主画面，B 为右舷，C 为舰桥，D 为舰艉，E 至 H 为正交视图，I 为水线机位。

## 照片依据

- 1942 年 4 月从舰艏上方回望的海军原照，用于甲板前缘、中央标线、两侧虚线、艏端放射线，以及后部两架飞机的陈列。[吴市海事历史科学馆照片集，第 24 页，原照副本](https://commons.wikimedia.org/wiki/File:AkagiDeckApril42.jpg)
- 1942 年 3 月的甲板近照，用于核对左舷舰岛、舰桥窗带、桅杆与防护袋。[吴市海事历史科学馆照片集，第 25 页，原照副本](https://commons.wikimedia.org/wiki/File:Japanese_aircraft_carrier_Akagi_Deck.jpg)
- NH 73058 提供 1939 年大改装后的全舰侧影，1941 年航拍与 NOAA 遗址调查资料用于核对总体比例及舷侧特征。[宿毛湾侧影](https://commons.wikimedia.org/wiki/File:Akagi_2.jpg) · [NOAA 赤城调查](https://oceanexplorer.noaa.gov/photogrammetry/akagi/)

海面、光照及停机间距为展示构图。黑白照片无法给出准确色值，木甲板和涂装按视觉近似处理。水下线型、舷侧设备间距、局部桁架和九九式舰爆的外观也含推定。模型采用米制，X 正向为舰艏，Y 正向为左舷。

## 制作与复核

使用 Blender MCP 搭建独立的船体、甲板与海景候选场景，随后在独立 Blender 进程里重建并保存成品。船壳、逐条木板、升降机边框、桁架、救生艇、舰桥窗带、防护袋、仪器、桅索和飞机均由原生网格生成。海面使用起伏网格、程序材质和内嵌的泡沫密度图。历史照片仅作为观察依据。

实图复核后调整了舰艏前倾、舰艉下方的收束、舰桥防护袋的轮廓和绑绳。随后调整舰载机机轮高度与机翼识别标志，补了艇架，并复核左右舷、前后和俯视轮廓。成品已用 Blender 5.3 重新打开，检查集合、网格顶点、材质引用与内嵌图像。

在此目录使用以下命令可从五个 Python 源文件重建同名工程。

```sh
blender -b --factory-startup --python-exit-code 2 -P build_akagi.py
```
