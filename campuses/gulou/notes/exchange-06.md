# 鼓楼 06 · 静态模型交换

以 `dev/gulou/campus-06` 上的 H 总装为底稿。使用[建模记录](craft-06.md)搭建场地，再按[摄影记录](camera-06.md)生成 `survey.geo` 和材质表。导出时读同一份三角面、位姿和编号，立面与门窗层级保留到源网格粒度。楼层、入口和年代证据见[测绘记录](survey-06.md)。地理数据按 ODbL 1.0 提供，[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。

## 恢复

在仓库根目录运行。WORK 为该次摄影缓存目录。OUT 是空的新目录。分栋包内的 index.json 给出每个文件摘要、轴向、造型证据和放回校园的矩阵。单独取一栋可用 `--building` 加文件基名、地物编号或重点资产的简称。重读单件时使用相应的 JSON 配套文件。

```bash
s=campuses/gulou/campus6
py=.venv/bin/python
bp=.venv-bpy/bin/python
export OPENBLAS_NUM_THREADS=1
mkdir "$OUT"
"$py" -I "$s/exchange6.py" "$WORK" "$OUT/Gulou-06.glb"
"$py" -I "$s/exchange6.py" "$WORK" "$OUT/Gulou-06-buildings.zip" --split
"$py" -I "$s/exchange_check6.py" "$WORK" "$OUT/Gulou-06.glb" "$OUT/building-index.json" \
    --index "$OUT/Gulou-06-buildings.zip"
"$bp" -I "$s/exchange_check6.py" "$WORK" "$OUT/Gulou-06.glb" "$OUT/blender-import.json"
```

另用已安装的 Khronos gltf-validator 2.0.0-dev.3.10 检查字节流。NODE_PATH 指向其所在的 node_modules。分栋检查使用 unzip 直接读取 ZIP 成员，内存中逐件校验。

```bash
node "$s/validate6.cjs" "$OUT/Gulou-06.glb" "$OUT/validation.json"
node "$s/validate6.cjs" "$OUT/Gulou-06-buildings.zip" "$OUT/building-checks.json"
```

## 回放与实测

- 总装 361,520,404 字节，SHA-256 为 `0b4ce979bbccacaee20416b8c804039fbc2adc9efeb0f4056e644becaba9ac00`。文件内 3,555 个网格，1,205 个材质和 10,417 个带网格节点。去除 3,520 个退化面后独立三角面 21,221,340 个，按实例绘制 22,570,142 个。Khronos 总装校验项中错误、警告、信息与提示均为 0。
- 在 Blender 4.5.16 LTS 空场重读全部网格与 131 个楼栋根节点。对 LOD0 按实例及材质取首个有效面，抽查 35,433 个世界坐标顶点。最大分量差 0.00678 毫米，子节点原点最大分量差 0.00191 毫米，基础色最大分量差为 0。重读与检查合计约 15 分钟，当时和正片共享四核 CPU。
- 分栋压缩包 113,938,537 字节，SHA-256 为 `d3a58f05e472aba21587696aedb107e732e7ee5c1f4537851fedc09126c6116b`。对 131 个独立 GLB 检查了文件摘要、根节点、子件唯一性与父级变换表，共 1,468 个绘制节点。另将大礼堂单件放入空场重读。没有逐栋在编辑器中进行视觉验收。

- 另用 Khronos 逐件检查上述分栋包，131 份字节流均无错误、警告、信息和提示。包和配套清单留在 Cloud 工作区。Git 只保存复建程序、说明和公开验收记录。

## 使用边界

平面基准为 EPSG 32650，原点投影坐标 (667633.328666992, 3548361.6693533733) 米，Z 为相对北大楼场地的高度。校区坐标 X 东 Y 北 Z 上，glTF 为 (X, Z, −Y)，单位米。独立建筑根在其局部坐标原点。GLB 读入后仍使用 Y 朝上的工具可左乘 local_to_campus_glb。Blender 标准导入器已转换到 Z 朝上，左乘 local_to_campus_ENU。索引矩阵写为行数组，使用列向量。回读精度不代表建筑测绘精度。

建筑保留结构与细部，植物采用两档拟合树冠和枝条。线性 PBR 基础色、金属度、粗糙度、玻璃透明度和灯具发光写在文件中，三角面法线由标准导入器计算。灯源、动画、摄影特效和外部纹理无随件依赖。要继续电影制作请用 Blender 链接工程。Unity 和 UE5 尚需单独验证，尤其是透明材质、光照 UV、碰撞体、植被性能和建筑入口。

## 动画分层

全片摄影机与局部骑行动作可独立挂接，详见[近景和动画交换](portrait-06.md)。脚本会逐角复核法线、线性色值和导入器的量化结果。主场景文件继续保持静态，避免同时加载两份人物。
