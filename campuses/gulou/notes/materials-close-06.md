# 鼓楼第六稿 · 材质阶段交接

[北大楼原图](../../../docs/evidence/campus-06/Fanlight-Cycles.jpg)　[四组同机位对照](../../../docs/evidence/campus-06/Fanlight-Materials.jpg)　[汉口路校门 3840 × 1620](../../../docs/evidence/campus-06/Hankou-Aurum.jpg)　[刻石试片](../../../docs/evidence/campus-06/Grain-motion.mp4)　[验收清单](../../../docs/evidence/campus-06/Materials-Stage.json)

![鼓楼北大楼入口，门内匾额和树影。Blender Cycles，1728 × 888。](../../../docs/evidence/campus-06/Fanlight-Cycles.jpg)

基线 `6a90283e15735c5a9013f92e3f04af9fcc860e15`。鼓楼分支 `dev/gulou/campus-06`。本次收口对应的源码为 `69aaf1fbc7d9cfdf75ee962297c4ae46abfdbdff`，含恢复出的本地代码 `5b9716a` 及远端北大楼材质研究 `f42c33a`。第五稿留作对照。没有改动其他校区。

## 看片和编辑

| 内容 | 已检查 | 用途及限制 |
| --- | --- | --- |
| 北大楼入口 | [窗柱](../../../docs/evidence/campus-06/Fanlight-Transom.png)、[藤叶](../../../docs/evidence/campus-06/Fanlight-Ivy.png)、[门把](../../../docs/evidence/campus-06/Fanlight-Wick.png)及上图 | 由 [GLB 实验局部](fanlight-06.md)导入，独立于整校工程。门内匾额按旧稿构形，远侧开间和内厅为有限景深的局部。四组配对图的左幅是同几何的基础色控制样。 |
| 分材质调光 | [檐下](../../../docs/evidence/campus-06/Grade-Eaves.png) | 取自整校原有 threshold 机位。线性 EXR 与九层 16 位首次命中遮罩嵌入 Exposure.blend。检查原光、檐下、石阶三组画面，重开后各层覆盖相加最大误差为零。此文件供调光，不能转动三维相机。 |
| 入口以外 | [墙脚与秋草](../../../docs/evidence/campus-06/After-Stone.jpg)、[刻石](../../../docs/evidence/campus-06/Grain-Wide.jpg)、[法桐](../../../docs/evidence/campus-06/Platanus-Lime.jpg) | [整校及屋顶索引](materials-review-06.md)、[校门](roadside-06.md)、[刻石](ashlar-06.md)、[法桐](platanus-06.md)分别保留依据和推定。 |
| 运动 | [60 帧检查记录](../../../docs/evidence/campus-06/Grain-motion.json) | FFmpeg 逐帧解码并核对 60 份不同摘要，896 × 378，24 fps，2.5 秒，无声。四镜 228 帧的[拍摄路径](material-motion-06.md)已保存，运行时临时帧未形成可取回的整片。整校原影片沿用较早版本。 |

北大楼近景独立交接件为 Fanlight.blend。重开后有 13 组建筑网格、171,672 个三角面、24 种材质和 24 张打包图片。额外的树冠只供照明和反射。第 1 至 4 帧依次查看正面、窗柱、爬山虎和铜拉手。两侧背景与上方结构未完整封闭。前期斜视相机 Stroll 的漏景未列入交付机位。观察灯光与窗外树位未经现场测量。近景的铜件反光偏暖，侧窗反射较弱，仍需真景对照。

在 Blender 4.5.16 LTS 用 Cycles CPU、AgX 和中高对比度逐个检查四个视点。正面 JPEG 按原宽 1728、原高 888，最多 20 个样本，自适应下限 6，阈值 0.036。工程默认 48 样本。其余检查图为 40% 尺寸、6 样本。没有用这些独立机位判断整校连续漫游通过。此次未测试 Unity 或 UE5。

## 复建北大楼入口

从本版本完整检出目录运行。准备好项目既有的 Blender Python 和 Node。各输出路径均需空缺。

~~~bash
set -eu
s=campuses/gulou/campus6
d=build/gulou/portal-handoff
mkdir -p build/gulou
mkdir "$d"
node "$s/hallmake6.cjs" "$d/model" model 512
node "$s/hallmake6.cjs" "$d/test" verify "$d/model/Fanlight-512.glb"
node "$s/hallmake6.cjs" "$d/shot" hero "$d/model/Fanlight-512.glb" Ivy-reopen
.venv-bpy/bin/python -I -B "$s/portalblend6.py" "$d/model/Fanlight-512.glb" "$d/Fanlight.blend" --proof "$d/proofs"
~~~

本机 Node 24.22.3 连续两次生成的 GLB 逐字节相同，均为 35,336,768 字节，SHA-256 为 `286d67bfb90ecbedb26f0fcd67e5b34549f90f733d31144d4b4256b415961db9`。此前独立 JavaScript 环境的[编号和摘要](../../../docs/evidence/campus-06/Fanlight-Check.json)不同。两边的正面控制图、精修图像素摘要、计数和从 GLB 回读拍摄的 [Ivy JPEG](../../../docs/evidence/campus-06/Ivy-reopen.jpg) 一致。未查明二进制差异的精确来源。仅保证以上核对结果。

## 整校复建与归档边界

Cloud 重启后，交付区原有 49 个指向内存盘的链接失效，含整校主工程和五个补充库。基础 ZIP 通过 CRC、整包摘要及 11 个基础库的 SHA-256 核验。Gulou-Finishes.blend 重开后仍有 12 个节点组、27 张内嵌图片。从中按摘要取出 24 张扫描图，重新生成的 89,477,120 字节材质数据与原始 Surface 记录一致。没有重新安装依赖。

由[复建入口](../campus6/recovergarden6.py)重新生成缺失的六个工程文件。18 个工程文件共 **883,034,754 字节**。独立进程重开，4,475 个对象、17 个链接库、32 台摄影机。相机记录、墙脚分层、草坪、校门检测及屋顶检查数量与原记录一致。新旧 Blender 文件指纹不同，使用同次生成的清单。见[新清单](../../../docs/evidence/campus-06/Garden-Rebuilt.parts.json)、[新回读记录](../../../docs/evidence/campus-06/Garden-Rebuilt.garden.json)及[原记录](garden-06.md)。

~~~bash
.venv/bin/python -I -B campuses/gulou/campus6/recovergarden6.py \
  build/gulou/six/delivery build/gulou/six/rushH/survey.parts.json build/gulou/Garden-New
~~~

上面第一项输入目录中必须有 Gulou-06-Blender.zip、Gulou-Finishes.blend、Gulou-Finishes.bindery.json。第二项为 H 版摄影几何的清单。此脚本需要至少 1200 MiB 新输出空间。当前 Cloud 磁盘接近用尽，此次实际验收使用独立内存盘。原始目录没有清理。换机复建时，可把材质小包内 Restore 的清单与单独保存的基础 ZIP、Finishes 放在一起。不要将不同轮次的补充库混放。

- GitHub 保留源码、抽检图、旧版整校放映片、刻石试片、HTML 和清单。收口前从 GitHub 读回 15 份证据，共 17,187,704 字节，与取得的 Git 对象再次核对。
- Cloud 工作区的 build/gulou/materials-06/Gulou-06-Materials.zip 约 16.7 MB。含门廊、合成器、实渲、对照、短片、材料来源及整校复建的两份输入清单。两件大输入仍在 build/gulou/six/delivery。原整校影片 Gulou-Cinema.mp4 为 2048 × 864、244.5 秒、5,868 帧，已核对摘要。原始 Blender 包、这些工程和影片均未通过本次提交上传。
- Gulou-Garden-32.zip 为 **临时** 复建包，883,077,812 字节，含主工程、17 个库和四份说明或数据。已从包中逐项复核 18 项工程的 SHA-256。这个 ZIP 的实际存储位置仍是内存盘，实例关闭即失效。未确认外部大文件归档。不要以旧目录中的链接或 GitHub 清单替代下载。

## 下次接续

先确认大文件有可下载的副本，安排足够磁盘空间，再从远端分支快进。当前 Cloud 检出留在已合入的 5b9716a，远端包含后续发布文件。不要从 main 创建新基线。开拍前重核侧窗与石阶、人眼机位和中轴斜向漏景，确定是否把独立门廊的材质转接到整校。四镜拍摄应采用有持久存储的分镜输出。内存缓冲的长片流程只核过时间线、历史文件及局部读回，尚未重新跑完整的高分辨率片。

校区地图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。纹理与作者见 [Poly Haven CC0 清单](../campus6/patina6.json)。
