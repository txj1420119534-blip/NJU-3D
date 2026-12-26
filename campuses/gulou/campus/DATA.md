# 鼓楼校区地图数据

[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/)

[地图摘录 gulou.geojson](gulou.geojson) 是独立的 ODbL 1.0 数据库。鼓楼总图、总装及相应渲染使用该数据。此摘录及其投影、裁切、简化等衍生地理数据库均按 ODbL 1.0 提供。再发布时保留署名、许可与数据获取方式。此声明针对地图数据，校史图片和图纸的权利各归原作者。

来源为 [OSM API 地图接口](https://api.openstreetmap.org/api/0.6/map?bbox=118.768,32.050,118.781,32.064)。按 [88779953 校区面](https://www.openstreetmap.org/way/88779953)筛选，小范围保留门、建筑、道路、运动场、绿地和水面等要素。只取几何、要素编号和白名单内的标签。去掉编辑者资料及历史，裁切道路。该快照仅用于三维研究，无法代替测绘、校方现状总平面或导航数据。

机器可读源在本目录。[survey.py](survey.py) 默认离线将摘录转换为局部米制坐标，写出 metric.json。若已有同范围 XML 文件，可用下列命令另存独立候选稿。更新时先复核边界、要素编号、重叠、三处入口及高差，存档后再更换输入。

```bash
.venv/bin/python -I campuses/gulou/campus/survey.py --xml "$xml" "$new_geojson"
```

南京大学档案馆的建筑资料和 Wikimedia Commons 照片仅作研究参照。公开库内不含这些原片。图纸、作者、参考链接与限制见[交接记录](../notes/campus-01.md)。
