# 南门四石和西门两面题名

从同一校区的 `landscape/gates` 提取两组独立交换件。需具备题字使用权并完成[本地题字装配](../../BUILD.md)。新目录请留在 `private/`。普通公开构建无需此步骤。代码中没有保存校名轮廓、原照、可安装字库或导出件。

- `South.glb` 含基座、带锤凿纹理和真实凹槽的四座斜面石、金色填字。石面与字分开，四字位置独立。石座尺寸、字距和槽深是影像与构造估计。
- `West.glb` 含西门石构、凹槽柱面、朝外横题和朝内题字。从校园内看，右起读“國立中央大學”。柱距、内外金字和檐部各有观测限制，详见[机位配准](../../registration/README.md)。
- 两组均取自倒角修改器之前的三角网格，不含邻近植被、校区地形和光照。每件为米制刚性组。纹理有平铺，可用作实时材质基础。未制作光照贴图 UV、LOD 或运行时碰撞层。

## 重新生成

先在仓库根目录完成有题字的本地构建，令 `site` 为构建根目录。GIS Python 解算连续 UV，Blender 4.5 LTS 做 Cycles 材质采样、导出与回读。贴图试算可用 64 像素和 1 采样。每个分辨率使用独立目录。

```bash
set -eu
umask 077
: "${site:?请指定已完成的本地构建目录}"
x=campuses/xianlin
g="$x/inscription/gate"
dx="$x/library/interchange"
j=$(mktemp -d private/gates-XXXXXX)
p=.venv/bin/python
b=.venv-bpy/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$p" -I "$g/transfer.py" "$site/landscape" "$j/frames.json"
"$p" -I "$g/unwrap.py" "$site/landscape" "$j/frames.json" "$j/frames.npz"
"$b" -I "$g/glaze.py" "$j/frames.json" "$j/maps" --size 1024 --samples 10 --threads 2
npm install --prefix "$j/npm" --ignore-scripts --no-audit --no-fund --save-exact gltf-validator@2.0.0-dev.3.10
for key in West South
do
    "$b" -I "$g/objects.py" "$site/landscape" "$j/frames.json" "$j/maps" "$j/gates" "$key"
    NODE_PATH="$j/npm/node_modules" node "$dx/validate.cjs" \
      "$j/gates/$key.glb" "$j/gates/$key-validator.json"
    "$b" -I "$g/check.py" "$site/landscape" "$j/frames.json" "$j/maps" "$j/gates" "$key"
    "$b" -I "$g/macro.py" "$j/gates" "$j/gates/Plates" "$key" --width 1280 --samples 12
done
```

将获准使用的 `NOTICE.txt` 和阅读说明 `Gates.md` 放在 `gates/`。使用 `"$p" -I "$x/archive.py" "$j/Gates.zip" --create "$j/gates" --gates` 检查清单、试片、GLB 与记录的哈希值及测试结果。留存署名。不得把本地题字包、校方素材和使用者自行补入的图像随脚本上传。

## 几何、UV 与法线

1. 以各门入口格网坐标和基础高程为锚，取立面外侧为局部 −Y，Z 向上。GLB 右手坐标为 `(x,z,−y)`。在 Blender 中重新导入后，对根节点先绕 +Z 旋转同名 JSON 的 `yaw_deg`，再平移 `anchor_m`。无需缩放，也不要逐个清零子物体变换。
2. 毫米级刻槽与极瘦的三角面在校区坐标下计算角点法线会放大浮点误差。[letter_normals.py](../../campus/letter_normals.py) 在每道门旁取整米原点，核验 float32 顶点移回后逐位一致。以 float64 的定向边叉积求面法线，光滑区域只取相邻光滑面的角度加权平均。主工程若启用此处理，同步补回程序纹理的物体坐标偏移。
3. 逐面换投影轴会在凿痕中制造大量 UV 接缝。glTF 将 UV、切线和法线拆到不同顶点，回读时平滑区域也会被切开。用 [Floater 的均值坐标](https://doi.org/10.1016/S0167-8396(03)00002-5)展开四张相连至各自槽底的面，固定石面外边界，以未凿刻的正投影和槽壁实长构造正权重。只改变纹理坐标，保留槽底、字唇和尖笔的全部顶点与连面。
4. 读回所有面角，逐三角形比较有向顶点、UV、法线、材质与节点变换。石面还要通过同位角点 UV 一致和有向面积全正检查。每个 GLB 内嵌五组颜色、金属粗糙度与切线法线 PNG。两组共另有两种常量材质。检查贴图字节、颜色空间和参数。真实凿纹主要来自几何，贴图由程序材质的局部样片平铺，不能复现每一处流挂。
5. 早期分面展开在南门石材上有 101 个角点的回读法线分量误差超过 0.001，最大 0.007904。统一正面投影后剩 13 个，集中在槽壁。采用连续展开后，预检最大误差 0.000599，未放宽阈值。保存最终版的 `*-readback.json` 与 `*-validator.json`，区分交换精度和建筑实测精度。
6. 九个固定机位从 GLB 重新导入后搭临时侧光棚拍。光照与接影面只用于检查材质和阅读方向，与实景配准请看全版 `Study.html` 对照页和 `Stone.html`。格式检查及 Blender 回读不能代表 Unity 或 UE5 的灯光、切线和导入设置。
