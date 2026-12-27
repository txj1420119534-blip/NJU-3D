# 鼓楼校区第四稿 · 秋雨初霁

基于[第三稿 1dc99b1](https://github.com/txj1420119534-blip/NJU-3D/commit/1dc99b1)。四稿把主要工作集中在汉口路门、中央庭院、北大楼入口和门厅。约 43.82 公顷的校园底图里仍有 120 栋背景体量，另外 11 栋由 6 个相对路径库提供。大礼堂、西大楼等本轮沿用已有单体，更换总装地坪和摄影照明。保留丙丁楼窗台修正版。场景仅供研究和摄影预演，距离电影终片、现状测绘及 Unity、UE5 实机交付仍有差距。

[38 秒漫游](../../../docs/evidence/campus-04/Gulou.mp4) · [路线播放器](../../../docs/evidence/campus-04/Gulou.html) · [图册](../../../docs/evidence/campus-04/Gulou.pdf) · [四稿对照](../../../docs/evidence/campus-04/compare.html) · [校区总图](../../../docs/evidence/campus-04/atlas.html) · [验收记录](../../../docs/evidence/campus-04/manifest.json)

下载播放器和同名视频到同一目录。浏览器本地打开后可按地点跳转、调速，查看当前行程、相机 Z、焦距和地图朝向。其他 HTML 可单独离线打开。外部照片、校方图纸、音视频未收入公开仓库。各项实景来源见下文链接。

## 四条路线

1. [测绘与地形](survey-04.md)。校方规划地形图采用 8 处平面配准点、20 处高程控制和 8 处同图对照。汉口路门从 −5.08 m 降至 −9.30 m，北大楼室外仍为零。对照组平均绝对差由 3.47 m 降至 0.39 m，对照组也参与了选型。与历史地图的吻合度不能替代现场精度。西大楼长边约 50.75 m，模型保留 51 m。优先复测前院约 1.84 m 的残差、草坪挡墙与辛壬楼长度。[地形剖面](../../../docs/evidence/campus-04/terrain.png)
2. [建筑与材料](north-04.md)。按校档案馆影像重绘抱鼓石、格井与鹤纹、楼梯回纹、朱漆柱、壁灯和题匾。仅处理字形上的 8 个退化面和 2,044 条开放边，检查轮廓、体积与材质。七个新增部件均有 UV0。模型尽端开门，参考影像关门。层高、柱上文字和墙裙颜色有待核查。另以英文主页照片拟合屋面投影，未参与拟合的星徽三个点 RMS 2.64 px，横向卷饰间距偏小约 33 px。单角度不足以判断卷饰的真实尺寸。汉口路门参照夜景在门额上方布置四盏洗墙灯、主通道三盏筒灯，侧门按对称推测。校名和校训用字体重排，门前交通尚未重建。
3. [植被与微风](grove-04.md)。近景六种树冠原型、灌木、63,884 片草叶和 11,607 片落叶。形态键只用于 Blender 草叶。视频按高度近似枝梢摆动，草叶分根、中、梢固定权重。374 个四稿植被对象在 912 个相机中心的风动距离保守下界约 1.49 m。检查不覆盖镜头视锥及任意两帧之间的全部三角面。远景城区仅用独立的示意体量组补充天际线。全校总图 site 隐藏此组，避免把示意楼群误认为实测。草坪紧景 grass 保留原取景，塔尖未完整入画，完整轮廓见 tower。
4. [光照与摄影](../campus4/lens.cpp)。Blender 4.5 LTS 的 Cycles 材质、AgX 和 HDR 环境用于静帧。连续镜头从求值后的 Blender 场景提取实例、三角面和材质，在 Embree 上逐帧追踪主射线、阴影与部分反射。加入贴图缩小过滤、动态天空、方向光阴影、深度约束的短快门与相邻帧重投影。天空光方向、城区背景、湿度、鸟声、风声和滴水声都为场景设计。无现场录音。视频采用简化的环境光、屏幕空间遮蔽和局部灯光，不完全重现 Cycles 节点与全局照明。

## 摄影与对照

- 一个镜头，912 帧、24 fps、38 秒。原始视频为 1920 × 1080 H.264，另配 48 kHz 立体声，仓库里放压缩预览。先用 576 × 324 做多轮抽帧，修正过高的背景楼、入口高程、门内抬头角度和灯下木色。相机约 393.72 m，最高 Z 为 39.24 m，峰值约 31.91 m/s。约 3.24 秒穿门，9 秒升至树冠以上，18.5 秒落向中央庭院，28.35 秒进楼，约 30 秒仰拍格井，最后回望。加速飞越段可用播放器慢放。
- [十九组对读](../../../docs/evidence/campus-04/matched.json)逐张比对相机矩阵、投影、焦距、移轴、采样、随机种子、分辨率和前三稿源图摘要。保留各自照明。汉口路门与三稿采用同一相对门位，相机随门下移约 4.22 m，单列于图册。校门日景和暮色为门厅最终调整前的定稿机位，门内饰件在此距离不可见。
- [总装复验](../../../docs/evidence/campus-04/verified.json)检查 6 个相对库、11 栋楼、7 张打包贴图、6,384 个相机键值、69 个轴线地坪点。另对 591 个近地帧向下发射射线，实测最低距离约 1.36 m。运动渲染器在风动的两端与中点检查帧间线段和每帧 26 个方向，抽样最小约 0.604 m。不能将这个读数理解为精确最短距离。11 栋楼共 1,190 个网格对象、9,544,802 个基础三角形，不含校园植被、道路、远景或修改器求值增量。
- [贴图清单与散列](../campus4/maps.json)列出 [Poly Haven](https://polyhaven.com/license) 的 CC0 资产，环境光图 [Kloppenheim 06 Pure Sky](https://polyhaven.com/a/kloppenheim_06_puresky)、[Concrete Pavement](https://polyhaven.com/a/concrete_pavement) 和 [Concrete Wall 006](https://polyhaven.com/a/concrete_wall_006)。Blender 场景内打包，初次构建需要网络，未提交源素材。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，[ODbL 1.0 及数据说明](../campus/DATA.md)。SRTM data courtesy of the U.S. Geological Survey.

## 复建

在仓库根目录先运行 `bash tools/accept.sh` 并检查首轮输出。下例使用第三稿完整目录 `old03`，须含六库、原始 metric.json 和 atlas.html。若有 sill 修正版，会核对两个哈希再采用。省略最后的旧稿参数可从更早版本依次重建，耗时更长。复建目录必须为新路径。

```bash
s=campuses/gulou/campus4
py=.venv/bin/python
bp=.venv-bpy/bin/python
job=$(mktemp -d build/gulou/edition04-XXXXXX)
out="$job/master"
bash "$s/build.sh" "$out" "$old03"
"$bp" -I "$s/audit.py" "$out" "$out/verified.json"
for group in campus north hall west; do
    "$bp" -I "$s/shoot4.py" "$out" "$out/work/maps" "$group"
done
bash "$s/movie.sh" "$out" "$job/film" proof
```

查看 proof 的抽帧与净空报告后，确认几何及镜头合适再运行正片。Debian 13 amd64 需 libembree4-4、g++、OpenMP、FFmpeg 和 Noto CJK 字体。没有头文件时仅在工作目录下载校验过的 Debian 开发包。若重新编辑镜头或库，另建缓存目录重新执行 proof。

```bash
bash "$s/movie.sh" "$out" "$job/film" movie
proofs="$job/review"
"$py" -I "$s/compare4.py" "$old01/views" "$old02/views" "$old03/views" "$out/views" "$proofs"
"$py" -I "$s/portfolio.py" "$old01/views" "$old02/views" "$old03/views" "$out" "$job/film/screen" "$proofs"
"$py" -I "$s/release.py" "$out" "$job/film/screen" "$proofs"
```

对照需要各次归档的 PNG 和同名元数据，第一稿也可以使用第二稿归档中的 previous 目录。仅靠 Git 网页内的 JPEG 无法恢复原片摘要。分发时保留根目录的七个 .blend、报告、地图署名、相机文件和验收后的渲染。work、film 中的临时贴图、位图缓存、顶点缓存与编译产物可在归档和解包复验后按任务边界处理，勿清理原稿与未验收成果。

## 本次实跑与遗留

本次使用同一 Cloud 实例，4 核 CPU 配额，Blender 4.5.16 LTS，未用 GPU。先跑 tools/accept.sh，原始北大楼样例六组检查通过。随后分别做小样、组装和连续镜头。首次从第三稿归档一键重建时发现总装参数漏传贴图目录，修复后换空目录完整重跑。约 597 秒通过构建各阶段。另行执行 audit.py 复验，除库文件自身摘要外，全部检查值一致。[复建记录](../../../docs/evidence/campus-04/rebuild.json)列出相同的 17 个交付文件、渲染几何与材质缓存校验值。两次运行中 19 个对应的 576 × 324 试片文件字节一致。几何缓存约 275 MiB。此流程验证同机空目录复建，未重新创建 Cloud 实例。

1080p 正片渲染、编码和解码检查共约 47 分 28 秒，同时仍在运行 Cycles。实际逐张检查 25 个正式静帧，另看了试片、门厅小样、25 个正片关键帧和 3 组相邻帧。全景初稿出现围绕场地一圈的示意楼群，正式版单独关闭此组再拍。单次 Cycles 批次峰值 RSS 约 6.18 GiB。仓库预览第一次打包时引入了三稿同名的检查器，已固定导入顺序并重新编码核对。校门的交通和人行设施、前院局部起伏与植物的疏密都还需补充，低采样静帧可见降噪痕迹，快速飞越时枝叶边缘仍可能闪动。

额外的三、四稿同步对照按时码并列，两条轨迹的高度、俯仰与焦距不同。两稿成片均在本地时可生成。

```bash
"$py" -I "$s/parallel.py" "$old03/Gulou.mp4" "$out/Gulou.mp4" "$job/double"
```
