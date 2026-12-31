# 白线之上 · 鼓楼法桐材料与近景

[离线旋转和导出](../../../docs/evidence/campus-06/Platanus.html)　[局部近摄](../../../docs/evidence/campus-06/Platanus-Lime.jpg)　[整圈贴图同机位](../../../docs/evidence/campus-06/Platanus-Bole.jpg)　[四个角度的对照](../../../docs/evidence/campus-06/Platanus-Grove.jpg)

## 这次改了什么

鼓楼已有 `platanus.py` 的五裂叶、弯曲树干与风动树库。回看 `north-lawn.jpg` 这类有前景路树的画面，近处需要能读出涂白、脱落与树皮层次。本次取 `publicway.py` 使用的法桐原型，专门处理行人高度以下到第一分叉处。底色、粗糙度、微表面法线、局部遮蔽和高度分别生成。刷白有独立的上缘、薄厚和漏刷。树皮有剥离的边缘、细孔、条状纹理和树脚较暗的水痕。太阳和树叶阴影在渲染时计算。

未将照片投射到网格。基于既有校区路树的参数化估算，未采样现场树木的颜色、周长、测绘位置或高差。画面中的表皮形状无法用于认定校园内某一棵树。没有更改既有校区总装、相机或风动文件。

| 画面 | 数据与观察 |
| --- | --- |
| 四组同机位 | 从上到下为刷白、旧皮、周向接缝、树脚。每格 704 × 352，4 个子样本。左右共用几何、相机和同一组光线。左边复原原始色板和斑片的平面分区，不含 Blender 的噪声节点与浮起 5 毫米的几何斑片。右边从新 GLB 回读后实渲。 |
| 整圈贴图 | 1728 × 972。65 毫米镜头，f/8，8 个子样本。近处的裂纹与刷痕偏软。 |
| 局部贴图 | 同一位置和光源，f/12，对焦约 0.802 米。用 8192 × 16384 虚拟网格重新计算可见区域，实际贴图为 2880 × 1440。视野内没有采到外边界。局部细线更加清楚，剥皮轮廓仍有程序纹理的规律性。 |

## 资产坐标和复建

沿用校园米制坐标。局部原点位于种植点，Blender 的 X 东、Y 北、Z 上转换为 glTF 的 (X,Z,−Y)。GLB 只包含一段两端开放的主干，不含根、枝、树冠。不能作为整树摆放。几何来自原始九圈，每圈 17 个节点。最低分级保留 153 个位置并复制接缝。特写分级通过这些控制点进行曲线插值，23,880 顶点，47,124 三角面。高度图没有作为二次置换叠加。UV 的 U 为一周，V 按八段的标称高度设置。主干直径随高度和原型改变，细节的表观密度会随之变化。

在仓库根目录用 Node.js 18+ 构建。输出必须指向未占用的新目录。全套使用约 222 MB 输出空间，需为生成、回读及渲染另留运行内存。

~~~bash
mkdir -p build/gulou
node campuses/gulou/campus6/planeport6.cjs build/gulou/plane-master
node campuses/gulou/campus6/planeport6.cjs build/gulou/plane-test 512 both 3
~~~

默认生成主干 GLB、六张纹理的 ZIP、近摄补片 ZIP、三张实渲及 JSON。第二条构建为低分辨率原型测试。末尾参数依次为宽度 256、512、1024 或 2048，模式 `model`、`kit`、`both` 或 `photos`，以及原型号 0–7。`photos` 仅允许 2048 和原型号 0。

- `Platanus.zip` 包含 sRGB 底色、OpenGL 和 DirectX 法线、UE 遮蔽粗糙度金属度、HDRP 遮罩、16 位线性灰度高度图、说明及八套控制点。仅底色设为 sRGB。高度值为归一化灰度乘 0.012 再减 0.006 米，不能把全幅高度与全幅法线重复叠加。
- `Platanus-Lime.zip` 包含局部底色、ORM、OpenGL 法线和 UV 变换。坐标按 `Lime.json` 中的比例和偏移映射到局部图。仅在有效范围内采样，在边缘向整圈贴图渐变。补片不能在整周重复。
- `planeapply6.py` 是独立树库的 Blender 转接脚本。原始库、现场链接与总装不写入。新库保留原有材质槽，在给定树干面上赋新材质，原有浮起的树皮斑片用透明节点处理。脚本读回几何、面拓扑和三组形态键的摘要。仅当实际读回成功并看过渲染后，才可另建链接到新库的总装。

~~~bash
.venv-bpy/bin/python campuses/gulou/campus6/planeapply6.py PATH_WITH_ORIGINAL_STREET_FILES build/gulou/plane-master/Platanus.zip build/gulou/plane-library
~~~

## 复核范围

本轮使用独立 JavaScript CPU 环境，实算了主干、全幅六张图及局部补片，运行 ZIP 目录、CRC、PNG 解码与逐像素比对，回读 GLB 后拍摄。四组近景与两张 1728 × 972 单图均已目视检查。脚本的小尺寸构建入口也跑过一次。共用的光照函数增加了可选的取景范围与水平循环，改动前后北大楼奠基石的 337 × 156 单帧像素完全相同。八个树干原型均做了两档网格的接缝、方向与单位法向校验。

| 复建文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| Platanus.glb | 58351312 | `630383a437a461a72675175b11743e89304d4a00a09e1b2fe6d2e2f4c0aa5ab4` |
| Platanus.zip | 113351535 | `54c5c2d25ac8e271dad9eb420037e4e7d61f4c63d773508ab6230fb576bf8929` |
| Platanus-Lime.zip | 37334264 | `aec7fb4210371219bb5ee0a8d635e1cd6c61089d37dd49ce26752092326ef9a8` |
| Platanus-Bole.jpg | 436630 | `c74845648aac26bed3f2f55f9b63ca123b6e9e59aa7e7631a2502bb33929e3ff` |
| Platanus-Grove.jpg | 442161 | `555e86b7ff2f56515c6e162430128f3b8e51b2205aa2dcc7848180c18eda38e5` |
| Platanus-Lime.jpg | 767266 | `d614276a076badd028d21e0918c3c7abe92e7bf5cd132582f9c4be9fc9f300b7` |

高度图最大回读误差 0.000092 毫米，仅反映量化误差。GLB 与两个 ZIP 为内存构建和回读，不随 Git 存储。完整机位、采样、摘要见 [验收记录](../../../docs/evidence/campus-06/Platanus.json)。Cloud 电脑离线时未运行 `planeapply6.py`、Cycles、UE5、Unity 或仓库命令行检查。尚需验证透明薄片、风动、斑片与上枝衔接，以及整校远景的采样与显存开销。

## 离线材质册

保存 `docs/evidence/campus-06/Platanus.html` 后用桌面浏览器打开。无需联网或安装插件。切换「精度对照」可以拖动分界线，切换「换材对照」可选角度。「转动树干」需要 WebGL 2，预览使用 1024 × 1536 贴图，未绘制枝叶投影。导出功能独立于 WebGL。点击所需资产，等待本机完成生成和回读，再点保存。

~~~bash
node campuses/gulou/campus6/planebook6.cjs build/gulou/plane-book
~~~

用同一套构建代码制作了 2299356 字节的离线文件。对内嵌 Worker 实际运行过预览、GLB 与主材质包的小尺寸路径。另实算了全分辨率补片，其输出摘要与命令行共用代码生成的 ZIP 一致。桌面与窄屏拖拽、角度切换、材质层、导出和没有 WebGL 时的回退均为接口模拟。未在真实浏览器编译着色器或检查显示硬件兼容性。
