# 中途岛舰载机外形校对

[English](aircraft-reference-refit.md) | **中文**

以下飞机细节记录的是早期工程。当前中途岛网页的五种飞机由[单独的 Sketchfab 重建流程](../akagi/README.zh-CN.md)生成，活动部件随各自机体导出。

这两处修订对应 1942 年 6 月的 A6M2 二一型和 SBD-3。单机展品、航母甲板停机及放飞后的飞机使用同一套外形依据。

### 零式二一型翼根

J-Aircraft 收录的 Paul L’Heureux 绕拍里，后斜视能看到座舱下方的机身侧壁经过一条凹曲面接向主翼，黑色防滑带位于曲面外侧。左侧近照能辨出靠近后缘逐渐加宽的翼根整流蒙皮。原网格的翼上表面直接穿入机身，模型近景里形成硬折角。此次给左右翼根增加连续曲面，两边分别贴合已有的机身截面和翼型。照片为修复机，曲面的宽度、圆角和收尾位置按照片比例推定，色泽沿用展品。图库著作权属于摄影者，项目内的对照图取自本展览。[J-Aircraft 绕拍及摄影者说明](https://j-aircraft.com/walk/walkarou.htm) · [舱盖与翼根后斜视](https://j-aircraft.com/walk/other/pzerocan.jpg) · [翼根侧面近照](https://j-aircraft.com/walk/other/pzeroroot.jpg)

### SBD-3 左翼空速管

AirCorps 把道格拉斯原厂的翼型线总图编为 5091085。该组图覆盖 A-24/SBD 家族。AirCorps 另藏的 1943 年 2 月 22 日识别模型 CM-508 明确标注 USN SBD-3。公开样图的斜上、斜下视图用于复核外翼轮廓。NACA 报告图 17 的题注明确列出 SBD-1、-2、-3，照片从左翼下方拍到外翼前缘附近的弯颈形空速管。此次补上向下收窄的支座和朝机首伸出的细管，右侧保持原有翼形。支座弧度、伸出长度和金属反光按照片与现有机翼比例推定。[AirCorps A-24/SBD 馆藏](https://app.aircorpslibrary.com/aircraft/douglas-a-24-banshee-sbd-dauntless) · [原厂机翼图 5091085 索引](https://app.aircorpslibrary.com/drawing/viewer/5091085/a-24/sbd-dwg) · [CM-508 公开样图](https://aircorpslibrary.com/a-24-sbd-3-dauntless-silhouette-model-aaf-scout-bomber-identification/) · [NACA 报告图 17，PDF 第 70 页](https://ntrs.nasa.gov/api/citations/19930092599/downloads/19930092599.pdf#page=70)

### 重建与查看

翼根写在 [airframe_detail.py](airframe_detail.py) 的 `zero` 中，空速管写在 [us_airframe_detail.py](us_airframe_detail.py) 的 `dauntless_wing` 中。运行完整五型机的生成器可一并恢复航母上的多机型实例。以下命令在仓库根目录运行，使用 Blender 5.3 及 gltfpack 0.24，先输出到临时目录。

```sh
air_work=$(mktemp -d)
rtk blender -b tools/blender/akagi/fleet-detail-refit/midway-fleet.blend --python-exit-code 1 \
  -P tools/blender/akagi/refine_exhibit_aircraft.py -- "$air_work"
for key in zero dauntless park yorktown; do
  rtk gltfpack -i "$air_work/airframe-details/$key.glb" -o "$air_work/$key.glb" \
    -cc -km -mi -vp 16 -vn 12
done
```

生成的四份压缩 GLB 对应 [网页飞机细节目录](../../../runtime/fleet/exhibit/airframe-details/)。其中 `park.glb` 包含赤城停机，`yorktown.glb` 包含约克城停机。飞机安装位置和可见性随各自机体变化。主展览原生工程（`fleet-detail-refit/midway-fleet.blend`） 保留飞行与甲板两种布置。活动件原生工程（`../articulation/midway-moving-parts.blend`） 的两架单机也包含这次更新的固定表面。该工程的完整重建方法见[活动件说明](../articulation/README.zh-CN.md#编辑与重建)。

图板在展览的外形检查模式拍摄。两版分别从正面、侧面和上方检查整机，再拍局部。局部对照关闭海面，锁定灯光、螺旋桨与舵面。零式的正交机位看向网页坐标 `(0.10, -0.12, -0.60)`，视野高度 1.65 米。无畏的机位看向 `(2.12, 0.02, -5.22)`，视野高度 1 米。

舰队对决的默认布阵也已在三维跟拍中核对。红方三架零式均装上新版翼根，蓝方两架无畏均带有左翼空速管。

[在中途岛馆查看零式](../../../midway-fleet.html?ship=zero) · [在中途岛馆查看无畏](../../../midway-fleet.html?ship=dauntless) · [网页同机位局部对照图](aircraft-reference-comparison.jpg)
