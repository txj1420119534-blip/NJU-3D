# 鼓楼 · 近景运动试片

[题年石材](ashlar-06.md)　[汉口路校门材质](roadside-06.md)　[整校材质索引](materials-review-06.md)

## 先看刻字的内侧

[下载刻石试片](../../../docs/evidence/campus-06/Grain-motion.mp4)　[帧摘要与测量](../../../docs/evidence/campus-06/Grain-motion.json)

![“1919” 的低角度光照试片。另拍的 1,920 × 810 静帧。](../../../docs/evidence/campus-06/Grain-Wide.jpg)

相机在 2.5 秒内沿石面向左滑约 38 厘米，视线始终朝向题年。数字保持在画面内，收笔处的凹口随视角逐渐显露。日光方向保持固定，旁边的树影来自两层简化的立体枝叶。石面上部分较深的小孔仍有硬角。

镜头是从 `Gulou-1919-Grain.glb` 重新读取位置、纹理与法线后生成的。每个时间点均有独立的相机姿态。每帧四次采样同时覆盖镜头、子像素和相邻的快门时间。24 帧/秒、180 度快门，单帧覆盖 1/48 秒。题年镜头用 58.9 mm，f/10，室外低角度侧光。景深、投影与可见性均在三维空间求取。轨道坐标为模型局部米制。光位和树影布局为观感试验。

### 成片核对

- 已查看全尺寸第 0、28、59 帧和早期关键帧。试片共 60 帧，896 × 378，无声。60 个机位、60 份画面摘要均不同。帧号在四镜时间表里是 48 至 107。
- 从封装后的文件读取视频样本，核对轨道尺寸、时间、帧长、偏移和同步帧。以 [Broadway](https://github.com/mbebenita/Broadway/tree/2b350d08bb5aa5a763f1d15118eca96963a4ecba) 的独立 H.264 解码内核重新解码全部帧。包括编码填充在内的亮度和两路色度样本与编码时的重建帧逐字节一致。对画面区域的相邻帧测量，平均亮度单步变化绝对值不超过 0.047 个色阶。该数值不能排除局部闪烁。
- 与送入编码器的 8 位 YUV 4:2:0 输入相比，最低帧亮度 PSNR 为 42.737 dB。该值不包含中间 4:4:4 JPEG 和色彩抽样转换产生的损失。观察画面边缘仍有轻微的颗粒跳动风险。
- 试片 SHA-256 为 `fde8ac6069f92fae0bde162936229d17472b91fed4eec8238d45944fab3dc222`。1,669,081 字节。仓库保留短片与可复拍源代码，省略逐帧缓存。

## 复拍

在仓库根目录运行。使用 Node.js 18 或更新版本，LF 换行。无需 npm 包。第三个命令只在本机合成，使用 FFmpeg 和 libx264。所有输出均需使用空缺路径。

~~~bash
mkdir -p build/gulou
node campuses/gulou/campus6/materialshoot6.cjs build/gulou/stone-take 48 108
ffmpeg -n -framerate 24 -start_number 48 -i build/gulou/stone-take/Frame-%04d.jpg -frames:v 60 -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart build/gulou/stone-take.mp4
~~~

帧选择为前闭后开区间。单帧用 `48 49`。省去起止编号会拍摄四镜全片。可以在起止编号后指定一个已有的交换文件目录。从目录读入时会检查所选镜头的 GLB 摘要。未指定时在内存里复建。已执行的渲染与取样函数和命令行共用，并用成组拍摄接口重做第 48 帧核对，输出 JPEG 逐字节一致。单帧静态拍摄在加入运动支持前后也作了小图回归。

Cloud 实例无法访问期间，拍摄使用独立 JavaScript 环境中的 CPU 渲染器，MP4 使用软件实现的 AVC Baseline 编码。上方 FFmpeg 命令是本地封装路径，编码结果会有差异。此处未使用 Blender 或本机 FFmpeg，未实测播放器兼容性。这是验证近景材质响应的小样，不代表整校漫游片已经换用新版材质。
