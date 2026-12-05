# 中途岛两艘航母的外观校对

[English](carrier-reference-refit.md) | **中文**

## 赤城号的舷外桅

NOAA 页面最上方的 1941 年夏季照片从右舷上空拍摄，能区分飞行甲板、左舷舰岛与舷外构件的剪影。页面下方的遗址模型可核对舰岛所在舷，战损后的残骸只作位置旁证。1942 年 4 月日本海军从刚起飞的飞机向后拍摄的照片最能解释改动，画面左边能看到两座放倒的右舷桅，它们从甲板边缘水平外伸，端部还有竖向短杆。长谷川比例模型的第 70 张成品图补足俯斜视角，能看到收尖的骨架和端部支杆。[NOAA 赤城号调查](https://oceanexplorer.noaa.gov/photogrammetry/akagi/) · [日本海军 1942 年 4 月照片，吴市海事历史科学馆图集第 24 页](https://commons.wikimedia.org/wiki/File:AkagiDeckApril42.jpg) · [长谷川成品俯视近照](https://schizophonic9.com/re3/hasegawa_akagi_f070.jpg)

原模型的每座外伸桅已有两根上弦。本次在相同基座与桅端之间补下弦、两侧的斜撑和端部短横架，保留桁架间的通透空隙。两舷各四座都沿用现有模型的纵向站位。远景照片不能逐座定位八座外伸桅，各站的分格数量、端部尺寸和左右舷对称处理均为复原推定。照片仅供对照，网页没有嵌入这些照片。

## 约克城号 CV-5 的收平挡风栅

1940 年 2 月校订的《Booklet of General Plans》第 6 图为飞行甲板俯视。图上两处标注 **WIND BAFFLE**，一处紧靠前升降机前方，另一处在舰岛前端附近。两栅横贯甲板，内部窄条沿舰首尾方向排列。按前升降机、艏端与甲板边线在现有模型中定位，并给边缘走道留出间距。1942 年 6 月 4 日的 80-G-312018 拍在前升降机旁，近处可见收平金属板的纵向接缝。照片只能校对前部外观。另一道挡风栅在中途岛时的形态按 1940 年总图延续，栅片数量、颜色与拼缝宽度为展示尺度下的近似。[舰船总图目录，检索 CV-5](https://legacy.maritime.org/doc/plans/index.php) · [同版总图扫描，第 6 页](https://www.navsource.net/archives/02/020574.pdf#page=6) · [美海军 80-G-312018](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/wars-and-events/world-war-ii/midway/80-G-312018.html)

## 查看与重建

对照图取自展览的 GLB 加载器。每行锁定正交机位、材质、照明和画幅。第一行看赤城右舷桅端与斜撑，第二行看约克城前升降机和挡风栅之间的间距，第三行俯看两道栅在整艘飞行甲板上的位置。[同机位前后对照](fleet-detail-refit/carrier-reference-comparison.jpg)

两组细节使用静态局部坐标，原生工程中的根对象分别为 `Deck • gentle pitch and roll` 和 `USS Yorktown • CV-5`。赤城沿用 `detail_ship.glb`，约克城沿用 `detail_yorktown_island.glb`。两舰的舯部升降机沿用原活动件层，挡风栅位于约克城的升降机行程之外。旧原生工程的部分静态舰桥对象早于原网页使用的细节版，本次在原生工程内同步了这两艘舰的现有细节生成器。

对网页新旧文件按材质和三角形逐一复核，赤城原有的 11,936 个三角形顶点完全吻合，新增 3,520 个分布于舷外桅。约克城原有的 15,452 个三角形全部匹配，压缩重新量化后对应顶点的最大偏差为 4.5 毫米。新增 1,668 个三角形分布于两道挡风栅。两处运行时模型的原有材质参数保持一致。

从项目根目录运行以下命令，输出到单独目录。第二步给约克城原有的附加层使用相同的压缩参数。赤城发布第一步输出的未压缩 `detail_ship.glb`。

```sh
rtk blender -b tools/blender/akagi/fleet-detail-refit/midway-fleet.blend --python-exit-code 1 \
  -P tools/blender/akagi/fleet-detail-refit/refit_carriers.py -- /tmp/midway-carriers /tmp/midway-carriers/midway-fleet.blend
rtk gltfpack -i /tmp/midway-carriers/detail_yorktown_island.glb \
  -o /tmp/midway-carriers/detail_yorktown_island_packed.glb -cc -km -vp 19 -vn 12
```
