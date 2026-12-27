# 方肇周体育馆的临场校准和同机位检查

这一步只更改体育馆的一个可选版本。常规构建、原 `--film` 版和 `--film --gym-survey` 版使用相同的 `xl_hero_gym` 集合及四个地坪编号。每次总装仅链接一个版本。地形和道路继承原始坐标，图像估读不回写底图。

## 如何复算

在仓库根目录设置 `VECTORS` 指向本期校内投影数据，使用现有 GIS 和 Blender 环境。测量和通用字体建模不读取照片。

```sh
set -eu
mkdir -p private/xianlin
d=$(mktemp -d private/xianlin/gym-XXXXXX)
l=campuses/xianlin/landmarks
r=campuses/xianlin/registration
export OPENBLAS_NUM_THREADS=1
.venv/bin/python -I "$r/gym.py" "$d/poses"
.venv/bin/python -I "$l/prepare.py" "$VECTORS" "$d/plates.json" "$d/landmarks.json"
.venv-bpy/bin/python -I "$l/build.py" "$d/plates.json" "$d/landmarks.blend" --film --gym-survey
.venv-bpy/bin/python -I "$l/check.py" "$d/landmarks.blend" "$d/landmarks.json" "$d/validation.json"
.venv/bin/python -I "$l/windows.py" "$d/landmarks.blend" "$d/windows.json"
.venv-bpy/bin/python -I "$r/gym_check.py" "$d/poses/report.json" "$d/landmarks.blend" "$d/gym.json" --render GymVR
```

仅试建体育馆可在构建行末追加 `gym`，这时跳过需要全库清单的 `check.py`，仍可运行 `gym_check.py`。对另一目录的旧 `--film` 版使用同一份 `poses/report.json` 和不同的输出文件名即可同机位对比。完整库的六处手写题字和邵逸夫楼铭牌另按[题字说明](../inscription/README.md)与 [shaw.py](../inscription/shaw.py) 制作私有副本，再对副本重跑检查。

`--render` 可取 `GymVR`、`Gym2010` 或门厅近景 `Lobby`，省略时只读回网格。临时场景使用单线程 Cycles、固定光照和无景观的基面，默认宽 810 px，5 采样。数值比较在完整分辨率上进行。实景裁切窗口为左上角、宽度、高度，依次为 `(500,2080,2700,1280)`、`(0,280,3648,1824)`、`(790,2240,790,550)`。合装机位读取 `poses/cameras.json`，默认校区高程 −3.60 m，可在测量命令上用 `--pad` 更新实际组团地坪。

## 校核依据

1. 以[十景联合定姿](README.md)中的 2021 年 03、07、10 航拍交会主馆四角、北附馆两角。主馆近似矩形拟合的檐缘 65.34 × 65.17 m，中心相对 w99814425 的旧局部轴移动 (−2.18, −2.12) m，转角增量约 +0.98°。表观檐高 19.70–20.27 m，保留 20.10 m 红顶及约 81 mm 金属盖板。附馆两个外角高 11.14、11.45 m，基准不确定，保持 11.05 m 压顶。底图平台外缘和北附馆远端不挪动，重建与主馆之间的接缝。
2. 2010 年照片和校方全景只用上述六个角点解算相机。锚点二维 RMS 分别为 4.51、2.94 px。逐个省去一个檐角时最大二维误差约 32、11 px。另用三处没参加此步定姿的门厅顶点复核，两景的二维 RMS 为 13.64、8.29 px，约为半米量级。两景和 2021 航拍年代不同。角点、拼接、透视、压顶和地面绝对高度都有误差。
3. 东南入口玻璃盒包住红馆转角。两航拍交会给出转折点 (25.47, −43.19, 9.68) 与 (41.19, −35.50, 9.63) m，旁侧台面约 4.62 m。实建台面 4.59 m，玻璃盒屋面 9.63 m。用照片在这两层及地面反投影，主阶净宽约 11.03–11.84 m。两跑各 17 级与两道中扶手按照片估读。附馆七号门按门洞左缘靠近地图入口点，补两层各四道横窗、八道竖窗、凹入门廊。
4. 体育馆题字中心据影像在红馆东檐南角起约 5.0–5.5 m，转写中心取 5.21 m，高程 18.55 m。通用字库仅为转写，另行回读的实景字形副本约 7.08 × 1.17 m。窗内空间、隐蔽结构及设备安置是可见效果推断。

`gym_check.py` 实际重开两个版本，按指定金属材质和标高筛选顶缘顶点。对每个观察点取最近的候选顶点，允许多个观察点落到同一个旧顶点。主馆四角平面 RMS 为 3.01 → 0.14 m，玻璃盒四处为 9.59 → 0.37 m。这两组是参与建模点的贴合程度，不能解释为校园绝对误差。地坪附近仍要留意西南角行道树的冠幅和建筑外缘的接地。

## 资料边界

[KrUDSO4 2010 年体育馆照片](https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg)按 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 署名。西安兵马俑 2021 年[航拍及量读](README.md)按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 署名。改变包括选取局部、量读控制点和姿态反算。[南京大学全景](https://vr.nju.edu.cn/)采用仙林 3-03 左立方面，4224 × 4224。地理数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。照片、全景图块和私有字形不随脚本入库。
