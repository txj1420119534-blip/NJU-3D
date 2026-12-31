# 从东井望向檐沟

[木格栅和斜窗](hill-06.md)装配后，从东井上方看到一条连续的白边。低位走向玻璃时，A26 可见斜向构件下降至灯列上方，模型却出现整片深色带。这里记录一次双向复查。实景资料的来源和许可见[调查台账](../survey/README.md)。外墙玻璃另采用[四组估色](hill-07.md)。

## 先查外露，再补支撑

把相邻坡面、树和幕墙临时排除出[檐沟检查](../survey/eave_validate.py)。在 32 跨中，每跨取 5 个纵断面，各取 21 个横向点，从 Z=15 m 向下发射 3,360 条线。另从下方向上检查其中 2,803 点，避开与覆土的接缝。逐跨按玻璃下口的实际端点收坡，[内衬和外盖](../survey/eave_channel.py)分别建面。内衬下表面向下，内侧板朝大厅，外侧挡板朝草地。另测三角面朝向，避免背面剔除掩盖缺口。

|状态|外侧漏空|外侧碰到内衬|下侧所见|
|---|---:|---:|---|
|未改|33|695|1,323 衬板、1,479 石材、1 草地|
|封闭后|0|0|2,803 衬板|
|加内撑后|0|0|1,337 衬板、1,275 铝面、130 铁件、61 钢件|

再恢复整校，从 `EastTop` 抽取三行各 13 个像素，用不透明首碰核对。原先 17 个碰到室内衬板的点，修后 8 个落在草地，5 个落在植物，2 个落在砾石，2 个落在深色挡板。F10、F22 复拍原位置不再出现白带。该抽测没有证明任意视角都不露缝。

沿南雍楼局部纵向 d=74 至 108 m，[17 跨内撑](../survey/eave_inner.py)从圆灯上方折到玻璃内框，保持 2 m 分格。原有 34 块内衬面改为铝色，新增 68 块斜片及框条，共 1,406 个新增多边形，最低点 Z=4.515 m。做法取自 A21、A26 所见的斜向节奏。节点、尺寸、金属配色和排水断面均为推定，未计算排水量及结构承载。

## 复查同一份整校

- A26 的 14 个拟合点、13 个留出点均没有被第一层不透明网格遮挡，留出点均方根偏差 1.794 px。A19 仍有 6 个端点或内侧点被挡，其中 `end3` 先碰新檐沟。这一带草丛与玻璃重叠，未以被挡点强制拉动墙面。
- 5 条草坡测线共 7,685 点，最小垂向净空 2.211 m。沿用[19 组步行测试](hill-04.md)，三条双向路线分别完成 3,548 步，横探天窗和种植池时停止。宽梯未计入无台阶路线。
- 东区中轴 3,306 次探测按原判据复测。西、北、南、采光井、报告厅、食堂、图书馆与书库共 8 个电梯模型，在所测行程没有与井壁相交。384 次底坑侧向试探均命中墙体。只验证模型，不能作为真实设备的检验文件。

## 复建

沿用前两节的 `n/site`、`q/eave`、`q/silver-tool/panes`、`u` 和 `p`。新建目标目录，不复用旧输出。临时整校用完释放，长期使用可按[展开程序](../survey/revision.py)另存。运行包仅依赖冻结版 N8。

```bash
bash tools/storage.sh --list
"$p" -I -B "$u/silver_site.py" stage "$n/site" "$q/eave" "$q/silver"
"$p" -I -B "$u/silver_site.py" check "$n/site" "$q/eave" "$q/silver"
"$p" -I -B "$u/eave_validate.py" "$n/site" "$q/eave" "$q/channel.json" --final "$q/silver"
for kind in photo middle garden lift walk
do
  "$p" -I -B "$u/silver_checks.py" "$kind" "$n/site" "$q/silver" "$q/silver-$kind.json"
done
for view in views roof
do
  "$p" -I -B "$u/silver_site.py" "$view" "$n/site" "$q/silver" "$q/silver-tool/panes" "$q/silver-$view" --spp 4
done
bash tools/storage.sh --list
```

[38 件工作集](../survey/silver_site.py)的网格为 15,006,504 B。展开后 1,137 个原型、48,706 次放置、9,211,771 个唯一三角面，按实例合计 103,796,788 面。以下为本机 SHA-256。此处为内部工作集，之前的 Blender 和 GLB 交付包仍对应其各自版本。

|输出|SHA-256|
|---|---|
|工作集网格|`4946b05c515b3889f14df982cc225f165d9cfa967036d4ef33c07bf6c49fadf7`|
|整校网格|`46ea44a22063cda0658cdcca98dc7b9e944003905fc384bd9cb0a4721aa327eb`|
|整校描述|`36d3c4d4bd481dff509fb6aeec59383f0164e3dce3e77eb624fc5e107610a8d9`|
|三遍檐沟|`46aa0ad45fd415b99ca48730309bbdcd4894a5cd603c8b8270b8ff53733cb277`|
|机位|`6bea9c8ee24dc820a795ff6cb7c7de284ef5b307b8ddf7193819aada3c89f3d0`|
|中轴|`7147b7dd7669ca263767a06d0db1ddea0c685c7bdd96aa2f2e66863dcde8e8ed`|
|草坡|`b4e4bf5fea4d99ca51b4849002dc4a42230b57b1d2755542e5fc1f0570a79ae0`|
|电梯|`1ff7390222dbddbff2f562655da63c999c2d4046e9da73b38b8940404b6a9510`|
|步行|`bd76f421f781f5f65b13161a4b3268ce3cf75a3814bd6cb1e35c17d93e268e68`|
