# 苏州 · 无台阶室外行程

在 `Suzhou-Level.html` 打开“地点 → 带路 → 无台阶 · 室外编号之间”。选定起点后，终点只列同一连通区中已核验的编号。按双箭头可交换两站，图中标北并显示米制比例尺。按“跟随步行”出发，可变速、暂停或接手。直接在文件名后加 `#level/54/35`，会停在东园，按“出发”后经 55 到国际学术交流中心。选择尚无路线的编号时，起点留空，允许重新选点。

这是 N8 整校的补充版。普通 `#journey/08/44`、自由步行、室内 `#indoor/return` 和总览仍在同一沙盘里。进入无台阶行程临时启用更严的落脚判断，接手、到站、换模式或中断后恢复此前设置。文正楼试走使用[按行程距离转头的镜头](landings.md)。

## 能去哪里

[线位文件](level_routes.json)有 43 段、47 个可选编号、9 个互不连通的组，合计支持 360 组**有方向**的行程。未覆盖的 01、02、06、16、22、36、45、51、53、57、58、59 仍可用校图或普通步行查看。14 号从北侧铺装出发。所有路线以 N8 估计地形和临时落点为准，包含草地、坡面和架空处。模型中最窄处距中心仅约 38.82 厘米，比试验半径大约 3 毫米。**不能据此实地导航、认定轮椅可通行或判断工程合规。**

[线位和对照](approaches.md)说明了路线变化。[几何检查](level.md)独立扫掠每段。全组合计 1,413,888 步、146.659 公里，多条行程经过的同一路段重复计入。不同于普通行走的 3,422 组。

## 复建和检查

沿用[复建环境](level.md#复建)的 `s`、`d`、`g`、`z`、`p` 和已编译的 `u/strip`。指定新的输出根目录 `run`、本机可信 N8 基础沙盘 `viewer`、[转向报告](landings.md) `gaze`。Node 需能加载 Playwright。

```bash
f="$g/level_routes.json"
mkdir "$run"
"$p" -I "$g/level.py" publish "$s" "$d" "$run/proof" --input "$f" --tool "$u/strip"
inputs=("$s" "$d" "$f" "$run/proof")
"$p" -I "$g/level_pack_test.py" "${inputs[@]}" "$viewer" "$run/test.json"
"$p" -I "$g/level_controls.py" "${inputs[@]}" "$viewer" "$run/controls.json"
"$p" -I "$g/level_pack.py" "${inputs[@]}" "$u/strip" "$viewer" "$run/app"
"$p" -I "$g/level_pack.py" "${inputs[@]}" "$u/strip" "$viewer" "$run/app" --verify
for device in desktop touch; do
  CHROME=/usr/bin/chromium node "$z/web/level_browser.js" "$run/app/Suzhou-Level.html" \
    "$run/controls.json" "$gaze" "$run/$device" "$device"
done
```

打包会核对基础沙盘 SHA-256 和路网、重读两批已完成的扫掠记录，再注入[带路控件](../web/levelguide.js)。本机重新构建的基础沙盘若仅因打包环境改变了散列，须先独立验收。对可信副本，测试和控制器可附加 `--base SHA256`，打包和回读可附加 `--rebuilt SHA256`。从补充版复原原始脚本后，整个文件必须逐字节回到指定的基础版。原始几何、碰撞、室内和普通路线均未替换。

37 项错误输入被拒绝。[控制器复走](level_controls.js)逐步比对所有路线的轨迹散列，在 59 × 59 中有 3,121 项不开放，另查 9 个异常输入。浏览器只枚举全部组合，实际出发、暂停、接手、反向和切换模式用样例复核。测试使用本地回环地址与 Chromium 软件 WebGL。没有 Unity、UE 或真机测试。

## 第一次实机回放

[补充版验收记录](../evidence/level-viewer.json)保留两端十张截图的校验值。Chromium 156.0.8078.79 中已目视检查桌面 1152 × 720 和触屏仿真 390 × 813 的落脚、暂停、未支持点、反向预览及室内转向。两次均停在第 275 步，方位约 68.38°（从 +X 朝 +Y 为正），镜头焦距 21.5 毫米。网络请求和浏览器错误均为零，不含首次读取本地文件。补充版单文件 131,088,102 字节，两个浏览器回放目录合计约 3 MiB。390 像素宽时行进标题会在第二个编号处截断，路线选择器中仍显示全称。下一步修正标题，再走同一组交互。

```bash
"$p" -I "$g/level_receipt.py" "$run/app" "$run/proof" "$run/controls.json" "$gaze" \
  "$run/test.json" "$run" "$run/receipt.json"
```

不同机器的帧间隔和图形驱动不同，暂停距离、画面与回放记录散列可能变化。镜头和组合数可独立检查。
