# 东中院第 23 镜的连续性复查

2026-12-31 UTC。在 H 版整校（foot7）拍摄东中院与架空连廊，原两次渲染在第 23 镜中止，留有不完整的文件。先保留原目录、相机和模型，另设 `film-blocks`，在原来的 6,330 个机位上把这一镜分为五个完整的 24 帧段。第 22 镜及之前的 2,556 帧继续使用已逐镜验过的成片。下文只给出第 23 镜的结果，后续各镜另验。

## 从哪个版本接续

- [第一、第二秒的试接](../evidence/film-23-trial.json)重查两次中断时记录的 120 个机位和布局。两份中断首帧与这次完整重拍的首帧 JPEG 三者的 SHA-256 均为 `955c94bc3544d99330be0c0d56694bab18363ca8d5c500bf1f5f73a76426b503`。中断的视频没有参与拼接。
- [全镜记录](../evidence/film-23-joined.json)逐项列出片段来源、机位、布局、原始运行记录和编码文件的散列。原版 `film/source.json` 未变，另一版除 `checkpoint` 从 0 改为 24 外逐项相等。1920 × 1080、24 fps、9 次采样、运动模式、CRF 17。相机取模型的 2557–2676 帧，各段必须按顺序覆盖原时间线。
- 流复制后完整解码，逐帧检查从零递增的 PTS、时长和原生 YUV420P 数据的 SHA-256。[检查程序](../film/blocks.py)还对每段单独解码后顺次拼合的散列序列做严格相等比较。全镜 120 个十六进制散列依次直接拼成 ASCII 后再散列，结果为 `b732eace57e106b95e1d932b24eb519433dc4051afbb05d31e363b3923f4adfb`。这证明拼接保持了解码画面。编码组边界已改变，未宣称它与一次性编码整个镜头逐位相同。
- [逐帧复看记录](../evidence/film-23-review.json)中无相邻重复。目视检查 2557、2587、2616、2646、2676 帧，近处行人逐渐出画，院墙与连廊展开。第 2603–2604 帧相邻变化最大，单独记录在检查项中。第 23 镜成片 `23_summer_03/shot.mp4` 共 12,089,358 字节，SHA-256 为 `45d689037996b7057ed64eb8837e5e5ea870bc80a6cbe6e171ce6a5516583ebc`。分段目录中拼好的视频与安装到主目录的成片是同一文件系统里的硬链接，均须保留。
- [试接程序](../film/blocks_test.py)在前 48 帧拒绝 31 项错误，包含次序颠倒、少段和重复段。[镜头检查](../atlas/sight_test.py)又从 H 版场景检查了 23 镜共 2,676 帧和整片的相机限值，拒绝 14 项错误。另以 N8 版完整前两镜核对逐帧解码程序，两个版本各用各的场景、布局和视频。

## 复验或在新目录恢复

在仓库根执行。令 `H` 指向已有 `site`、`film` 的 H 版输出，`RAY` 为原先构建的渲染器，`QA` 为新建且与 H 同一文件系统的检查目录。已有完整成片可直接执行末三行，不要再次加入同一镜。若从中断的第 23 镜恢复，先验证 `film/source.json` 确为本次场景、采样数和渲染器，再执行完整一组。试接依赖两个完整段，试接表里的中断目录以本次磁盘现状为准。

```bash
z=campuses/suzhou
p=.venv/bin/python
"$p" -I "$z/film/movie.py" "$RAY" "$H/site" "$H/film-blocks" \
  -w 1920 -s 9 -j 4 --crf 17 --preview-jpeg --first-chapter 23 \
  --until 23 --checkpoint 24 --resume
"$p" -I "$z/film/blocks_test.py" "$H" 23 2 "$QA/trial.json"
"$p" -I "$z/film/blocks.py" "$H" "$RAY" 23 --install
"$p" -I "$z/film/blocks.py" "$H" "$RAY" 23
"$p" -I "$z/film/review.py" "$H/site" "$H/film" "$QA/review" --only 23
"$p" -I "$z/atlas/sight_test.py" "$H" --takes 23
```

安装只写新目录，最后才生成 `verified.json`。原有已验镜头会阻止重复安装。其后在 `film` 用原参数和 `--resume` 继续时，仍保留 `film-blocks` 用于 [sight.py](../atlas/sight.py) 回查各段。Git 只保存代码和小型复核记录，原片、原始帧、局部拼接文件与中断现场仅留在构建目录。
