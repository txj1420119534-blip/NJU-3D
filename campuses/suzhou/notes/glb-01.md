# 第一轮 GLB 实体回读

本页保留街具校正前的交换实例及复核命令。交付文件和新版哈希见[整校验收索引](exchange-final.md)。

2026-12-30 UTC，`dev/suzhou/campus-01`，几何与导出器取 `c46b4ca`。媒体与档案保留在当前 Cloud，本页只有索引与实测结果。独立资产用途见[重装说明](../exchange/README.md)。注意，同一栋宿舍可能同时出现在组团和单独文件里。

| 对象 | 字节 | SHA-256 |
|---|---:|---|
| Suzhou-GLB.zip | 467,809,204 | `0aa2e1bd5a9025c53530f35635efa6ec3d97e88af1c8e6b7ae74dd96cf99feac` |
| Suzhou.glb | 759,960,100 | `a16621c5ae1b65b6cbcf9582472cbeda40c62e8ae4e1c48e1dc2354f2822d327` |
| 包内 manifest.json | 25,153 | `d87fc189512690f6a9c4aef32dcacedfbe099f5140b318e406cf42c39ca3a3d5` |
| 包内 catalog.json | 4,374,786 | `c4a39087fc6630b7f38e0578eefe1cee09e2cfe2b31183d872ece533127d0ae2` |

- [GLB 写出](../exchange/glb.py)耗时 100.34 秒，峰值 1,514.5 MiB。解压得到 77 个 GLB、两份清单和署名，共 1,384,732,149 字节。逐件检查压缩包成员、文件大小、摘要与落盘回读。
- Blender 4.5.16 LTS 每次从空场景导入。整校 47,557 个实例、1,117 个网格、272 种实际使用的材质，20 张内嵌 PNG，无缺失。峰值约 3,955 MiB。全场变换与顶点误差合计上界为 0.03536 mm 以内，最大片段为科创大厦题名。76 个独立文件的最大值为北门 0.02454 mm 以内。检验口径见 [verify.py](../exchange/verify.py)。不涉及地理误差。
- 使用 Khronos glTF Validator 2.0.0-dev.3.10 对落盘 GLB 检查资源、属性、几何和结构。整校与 76 个独立件全部零错误、零警告、零提示级问题，报告未截断。信息级记录分别 5,878 与 6,699 条，逐项核对均是纯色材质不用 `TEXCOORD_0`。为保留后续换材质能力仍输出 UV0。整校有 9,022 个图元，复用前 8,699,844 个三角形，复用后 80,627,987 个三角形。GLB 适合资产交换，大场景导入需预留内存。
- 米制 GLB 为 X 东、−Z 北、Y 上。静态 GLB 不含灯具光源、摄影机和行走逻辑。PBR 法线由程序高度场及解析切线生成，未烘焙 UV1 光照。WebGL 沙盘与 Blender 的程序材质另有实现。尚未测试 Unity、UE 或目标设备帧率。

## 从实际交付包复核

先按[复建入口](release.md)执行 `glb` 并检查 Blender 重开报告。下列可选检查取同一轮目录 `$r`，用相互独立的输出目录。不要重复解压到原目录。Node 检查器只读本地文件。已能解析对应版本时无需安装。缺少时仅在本轮工具目录引入固定版本，使用项目配置的包源，保留锁文件方便核验。

```bash
z=campuses/suzhou
.venv/bin/python -I "$z/exchange/unpack.py" "$r/Suzhou-GLB.zip" "$r/glb"
export NODE_PATH="$r/tools/node_modules"
node -e 'if(require("gltf-validator").version()!=="2.0.0-dev.3.10")process.exit(1)' ||
  npm install --prefix "$r/tools" --no-audit --no-fund --ignore-scripts --save-exact gltf-validator@2.0.0-dev.3.10
node "$z/exchange/khronos.js" "$r/glb" "$r/qa/khronos" individual
node --max-old-space-size=5600 "$z/exchange/khronos.js" "$r/glb" "$r/qa/khronos_site" campus
```

本次 npm 完整性值为 `sha512-odJ4k0tRkGXiDGn78yDBg+fBbAIvBnXxh3RwAta0emSxGtyagFE8B4xELB1oYe3S5RD8Ci3uZAsZaascH2LAEQ==`。保留 [OpenStreetMap 和地形署名](../survey/NOTICE.txt)。整套交付目录此时约 2.6 GiB，磁盘余约 23 GiB。若后续换导出器需重新生成并重开实物，以上摘要仅针对本次文件。
