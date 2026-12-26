# 鼓楼 · 北大楼与楼前草坪

[南京大学档案馆《筑言·鼓楼》](https://dawww.nju.edu.cn/info/1201/10711.htm)刊登的图纸和建筑照片是这版模型的主要依据。下列原图均由原网站托管。

[一层平面](https://dawww.nju.edu.cn/__local/F/50/4A/B6343637107D29330E1C6CCCEF3_CFE0A1E9_FA23.png) · [南立面](https://dawww.nju.edu.cn/__local/D/52/29/DD46AFEDB39CCB0A1476A6789EC_B8BBBDEF_17627.png) · [东立面](https://dawww.nju.edu.cn/__local/B/2A/3B/77FE1F4E5A7C172378BAD3B297A_D21F5989_16D01.png) · [剖面](https://dawww.nju.edu.cn/__local/A/EB/B5/351223F2E614C32EF02343D57CD_141A151D_21B4A.png) · [塔顶现貌参考](https://dawww.nju.edu.cn/__local/B/D6/2D/66E56B29394C2D8EBB2282221D3_47AE3D3A_7B372.png) · [草坪鸟瞰](https://dawww.nju.edu.cn/__local/7/1A/DB/022107322243CFD072F35A10E6A_36EC1E9F_7ADFE.png)

## 首版样例的对照方法

以主楼矩形平面中心为局部原点，地坪标高 0 米，南面朝向负 Y。样例按东立面塔顶相对标高 +32.225 米设定最高点。主楼宽度约 65 米，进深约 19.2 米，塔楼宽约 10.5 米，塔心相对主楼中心向南约 6.6 米。这些是低分辨率图纸的读数或比例估算，需用清晰原图复核。源文件内小数位不代表实测精度。

南立面视野宽 80 米，东立面视野宽 45 米。用图纸和渲染图两边的地面线、塔顶做等比缩放，再对齐中轴。左右宽度和屋檐轮廓是需要验证的量，不要通过横向拉伸强行吻合。立面渲染会隐藏草坪、树木和藤蔓。现存照片中的红星保留在南面，线稿与照片的装饰并不完全一致。

## 首版样例的已知简化

这是外观体量样例，尚未实现内部结构、可进入的门洞、逐砖材质与完整的檐口装饰。屋面是曲面加瓦垄，墙、窗、山墙等为组合网格，局部相交，不宜直接用于 3D 打印。后立面、窗框、树木品种和位置、草坪尺度与爬山虎分布均有推定。楼前未搭建两侧建筑。当前按图纸与相片目视比对，未做逐像素定量配准。

首次检查可从 sample/south.png、sample/east.png 入手，再看 sample/lawn.png。打开 blend 时，默认相机是 overview。切换相机检查正交立面时，可在大纲视图中隐藏 04、05、07 三个集合。独立渲染脚本会自动处理。


## 外观重建第一稿

[实渲与复核记录](notes/north-study-01.md) · [A3 图册预览](../../docs/evidence/north-study-01/review.pdf)

这是独立的可复建外景源资产 `gulou_bld_north_01`。只使用本仓库代码生成模型、贴图和景观，无需网络或档案图原件。执行前按根目录 README 确认 Cloud 环境。出图另需 `/usr/bin/python3` 能导入 pycairo 和 Pillow，系统安装 Noto Sans CJK SC 与 Noto Serif CJK SC。当前 Cloud 已有这些包，其他镜像的系统包不在 uv 锁文件内。

```bash
bash tools/accept.sh
bash campuses/gulou/study/build.sh
# 调布局时可另起小样
WIDTH=480 SAMPLES=2 bash campuses/gulou/study/build.sh
```

每次分配新的 `build/gulou/run-XXXXXX`，以终端 `Study output` 所示目录为准。默认基准宽度 1536 px，10 samples，Cycles CPU 和 OIDN。视图比例固定，南立面和屋顶平面取 1.35 倍宽度。查看八张 PNG、`north-study.pdf`、`north-study.blend` 和 `exchange/report.json`。文件和校验结果都要检查。模型最高点 +32.225 m，整个建筑的三角形绕序、材质归属、纹理数据和层级须与回读相同。逐轴坐标偏差须小于 0.1 mm，UV 偏差小于 0.00001，角点法线偏差小于 1°。范围不含景观。

- `walls.py` 控制米制立面、洞口、窗格、假阳台和勒石，`roofs.py` 控制瓦面、山墙、翼角与塔顶。两者均在局部坐标工作。调整塔宽、塔心、控制标高或相机时，同时检查屋面切口、景观避让、图签与配准参数。
- `textures.py` 在数据环境生成纹理，`model.py` 在 bpy 环境组装、建立 UV0、打包贴图并保存。选择集合 Hall、Tower、Roofs 可分别精修。相同规格的木窗共享网格，单独修改某扇窗前请先转为单用户。人工精修版本另存到授权的持久位置。
- `garden.py` 生成可整体关闭的 Landscape。正交立面和屋顶平面由 `render.py` 自动隐藏景观，手动切换相机时需自行切换集合和画幅。爬山虎及叶片保留面片拓扑。
- `inspect_asset.py` 在新进程中重开源文件，对导出副本固定屋面三角划分及法线。GLB 保留窗实例，FBX 展开共享网格，贴图内嵌。回读检查均在 Blender 内完成。成品缺少引擎用 LOD、碰撞、独立光照 UV 和实机验证。

### 独立补图与档案对照

下例假定已有同一版本生成的 `north-study.blend`。将 run 替换成实际路径，`--views` 只列缺失机位。图册、交换、配准也各自只写入尚未创建的目标。调参数时使用新目录，不覆盖已验收产物。

```bash
run=build/gulou/run-XXXXXX
s=campuses/gulou/study
.venv-bpy/bin/python -I "$s/render.py" "$run" --width 1536 --samples 10 --views east lawn
/usr/bin/python3 -I "$s/sheets.py" "$run"
/usr/bin/python3 -I "$s/sheets.py" "$run" --compact
.venv-bpy/bin/python -I "$s/inspect_asset.py" "$run"
```

可选对照需将本页上方南、东立面原图按原尺寸放入忽略的 `private/gulou/south.png`（1080×417）和 `private/gulou/east.png`（1012×697）。运行 `.venv/bin/python -I "$s/register.py" "$run" private/gulou`。检查 `registration/report.json` 和本地叠图。地坪至塔顶固定 32.225 m，横纵等比，南面沿塔轴、东面沿主楼山墙中轴对齐。不作非等比拉伸。替换图纸时先重采控制点。原图及叠图仅在本地复核，不能随项目打包。
