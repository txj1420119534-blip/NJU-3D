---
name: nju-review
description: 在 NJU-3D 复建鼓楼北大楼、检查 Blender 工具链、复核资产交换或验收相机漫游时使用。
---

从仓库根目录读 AGENTS、README 和 campuses/gulou/README。记录分支、HEAD、工作区改动和 `bash tools/storage.sh --list` 输出。在当前检出工作，未经明确要求不创建 worktree。

1. 新任务先运行无安装的 `bash tools/accept.sh`。保留初始状态与失败记录，核实实例和配置版本。缺依赖时再用 `bash tools/cloud_setup.sh` 恢复并复验。日常单独构建运行 `bash tools/check.sh --lts`。核对退出码，使用 North output 或末行 Verified 指向的本轮目录，禁止从旧目录挑图。工具链变更时另跑原始 `bash tools/check.sh`，区分 Blender 版本。
2. 查看四图，南、东立面应隐藏景观，核对地坪、塔顶、屋面、窗列。把草坪视线和鸟瞰构图与 sample 同机位对比。缺少原图或未配准时明确写出。报告实际尺寸和遮挡，不把非空图判作视觉通过。
3. 新任务验收已包含 exchange.py、probe.py、north_audit.py 和 texture_check.py，勿复用同名输出。单独构建后按 README 补跑相关项目。贴图对比可另跑 texture_preview.py。爬山虎的开放边不能全局补洞。核对 report.json 的对象、材质、三角形、位置漂移和开放边，与 docs/evidence/exchange.json 比较。涉及节点、USD 或降噪则跑 probe.py。实例或内存变更跑 scale_check.py。不得把交换往返称为 Unity 或 UE5 实机通过。
4. 动画任务先运行 film.py 的 proof 并看三帧，再按 README 运行 frames 和 encode.sh。从成片解码抽检，检查视差、裁切、闪烁和中间断帧。
5. 记录 metrics.jsonl、资源占用、目标版本与验收内容。仅提交经审核的小型证据，归档后按 README 交接，保留未验收文件。若测试因有意设计改动失效，说明新依据，独立审查基线变更。
