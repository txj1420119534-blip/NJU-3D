# 仙林 01 · 可公开的校核图

## 杜厦图书馆

![杜厦图书馆的湖侧与竖直正射，两稿各用同一台相机](du-xia.jpg)

左列按 [9f0061e 的脚本](https://github.com/txj1420119534-blip/NJU-3D/blob/9f0061e/campuses/xianlin/du_xia_01/block.py)搭建原始定位模型，右列从公开构建中链接五层图书馆。使用 [datum.py](../../../campuses/xianlin/library/interchange/datum.py) 只替换建筑体量并施加校区平移。保留底板、湖面、定位针、比例尺、正交相机和光照。[记录](du-xia-cameras.json)列出相机矩阵、正交跨度、两个定位针和三个固定点的相机坐标，以及四张透明原图的 SHA-256。此处展示图将透明背景排到同一纸面并缩小。

- 上排由湖侧比较幕墙、入口台阶与屋面，正交跨度 358 米。下排俯视三个翼部和两个内院，跨度 312 米。
- 往西 3.171 米、往北 6.553 米为本期计划位移。水面沿用初稿的 −0.38 米供几何比较，校区场景另用相对水位 −1.95 米。
- 底图数据 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。本页仅展示项目程序生成的模型，不含校方全景、标志文件或原始航片。其余来源与使用边界见[仙林校区说明](../../../campuses/xianlin/README.md)。
