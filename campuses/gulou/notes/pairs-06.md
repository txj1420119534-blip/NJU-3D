# 第五稿与第六稿 · 三十一个相同视点

[下载对照页](../../../docs/evidence/campus-06/Gulou-06-Compare.html)，用浏览器打开。拖动中线比较同一条路和同一座建筑。双击放大后，拖动画面查看两边相同的局部。上方菜单按拍摄顺序列出 31 个视点，图下方有每一处的参考资料。页面看图时不发网络请求，点击资料才打开外部网页。

建议从中大路沿树梢往前走，到二源壁前停一下。第五稿的树枝在原地挡住了题字。再把分界线移到大礼堂的楼座，第五稿的栏杆正好穿过画面中部。北大楼门口的纪年石几乎没有变化。楼内的图框、书桌和台灯是第六稿的空间设计，不能用来推断房间的实际陈设。

## 拍摄办法

[取景程序](../campus6/match6.py)从[正片](camera-06.md)选出 31 镜。每镜取起始帧加总帧数的一半，向下取整，导出世界坐标、朝向、俯仰和焦距。两稿都用第六稿的静帧程序、同一张机位表和同一张材料图集。按各自几何计算遮挡与光照，重新拍摄。每幅 1280 × 540 像素，每像素采样 4 次，保存成 4:4:4 JPEG。共 62 幅，已分批看过。画面中不含正片的动态单车、飞叶、放映和镜头效果。旧机位被遮挡的画面仍保留，方便追查树位或建筑断面的变化。

本页用质量参数 91 将左右两图各自转为 WebP，压缩会影响细微纹理。打包程序支持用 --original 直接内嵌原始 62 张 JPEG。所有图均使用各自的完整画幅，未按轮廓拉伸或平移任一版本。

## 复建

从仓库根目录执行。沿用[第六稿拍摄流程](camera-06.md)中的 WORK 与 take。V 指向已构建的第五稿目录。若未构建第五稿，可先执行 bash campuses/gulou/campus5/build.sh 新目录，已有第四稿可作为第二个参数。只向新目录输出。静帧程序需要 Embree 4 与 OpenMP。浏览器复验使用现有 Playwright 和 Chromium。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
headers="$WORK/includes/usr/include"
if [[ ! -f "$headers/embree4/rtcore.h" ]]; then headers=/usr/include; fi
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -I"$headers" \
  "$s/sight.cpp" -l:libembree4.so.4 -o "$WORK/compare"
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1
"$py" -I "$s/match6.py" "$WORK/compare" "$WORK/maps.bin" "$take" \
  "$V/work/final.geo" "$WORK/survey.geo" "$WORK/paired" --width 1280 --samples 4
"$py" -I "$s/compare6.py" "$WORK/paired" "$take" "$WORK/Compare.html" --quality 91
node "$s/reviewpair6.cjs" "$WORK/Compare.html" "$WORK/check-pair"
~~~

本轮静帧程序、62 幅实渲、两套独立光照和校验表在 build 下另存。此次单核低优先级拍摄与正片同步，实耗 19 分 23 秒用户态 CPU 时间，墙钟时间 193 分 9 秒。两稿串行，每稿约 2 GiB 工作内存。Git 保留源码、说明和约 13.2 MiB 的离线版本。

| 依据 | SHA-256 |
| --- | --- |
| 第五稿几何 | c0aa1c0b50ae69f36c9593d25bfeb436f46c791ba25bb7b6705b5da6e0f34419 |
| 第六稿几何 | ae4c54948ac6bf34eaf32a8a8cbb4b91b450543a008aaff089030893520f4ea9 |
| 31 个机位 | 4a1718d484663be0e015d257780d9def15bf68c0a74da25b44a2b3b98686d160 |
| 对照页 | db92e3e8b0c81483b6e787c789bde4acf55236cc4ba8be4c13ada44b126b9b86 |

Chromium 156.0.8078.79 断网载入同一份 HTML。桌面遍历全部视点，检查共用机位、图片尺寸、单稿、双稿、移动、缩放、前后跳转和说明面板。手机尺寸测试触摸拖动与横向切换。没有页面错误或额外请求。已查看桌面和模拟移动设备的截图，尚未在手机真机复验。实景与模型的误差另见[测绘复核](survey-06.md)。

底图与衍生数据来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。
