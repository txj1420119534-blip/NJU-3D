"""北大楼外观复核图册。Cloud 用 /usr/bin/python3，依赖 pycairo、Pillow、Noto CJK。"""
import argparse
from io import BytesIO
from math import pi
from pathlib import Path
from sys import byteorder, path
path.insert(0,str(Path(__file__).resolve().parent))
from dimensions import SPAN, DEPTH, CENTRAL_BAY, TOWER, CY, ENTRY_RUN, BALCONY, TOWER_PROJECTION

import cairo
from PIL import Image

# All page coordinates in mm. The three ortho cameras share a 40 m vertical field.
PT = 72 / 25.4
SCALE = 1000 / 200
HALF_WIDTH, HALF_DEPTH, HALF_BAY = SPAN / 2, DEPTH / 2, CENTRAL_BAY / 2
BALCONY_Y, TOE_Y = CY - TOWER/2 - BALCONY, CY - TOWER/2 - ENTRY_RUN
# Archived study 02 (beedcf7), independent of the current masonry fit.
PREV_TOWER, PREV_PROJECTION, PREV_CY = 9.900, 2.040, -6.585
GRADE = 215
CAMERA_Y, CAMERA_Z = -2, 16
LEVELS = (0, 4.565, 9.675, 18.915, 25.205, 32.225)
INK, GREY, LIGHT, RED = "1d2e37", "495f66", "9bb0af", "a9392e"
SANS, SERIF = "Noto Sans CJK SC", "Noto Serif CJK SC"


class Folio:
    def __init__(self, source, output, compact=False):
        self.compact = compact
        self.source = source
        self.pictures = []
        self.pdf = cairo.PDFSurface(output, 420 * PT, 297 * PT)
        self.pdf.set_metadata(cairo.PDF_METADATA_TITLE, "南京大学鼓楼校区　北大楼外观复核图册 · 第三稿")
        self.pdf.set_metadata(cairo.PDF_METADATA_CREATOR, "NJU-3D")
        self.pdf.set_metadata(cairo.PDF_METADATA_CREATE_DATE, "")
        self.c = cairo.Context(self.pdf)
        self.c.scale(PT, PT)

    def ink(self, color):
        self.c.set_source_rgb(*(v / 255 for v in bytes.fromhex(color)))

    def line(self, x, y, end_x, end_y, color=INK, weight=0.2, dash=()):
        self.ink(color)
        self.c.set_line_width(weight)
        self.c.set_dash(dash)
        self.c.move_to(x, y)
        self.c.line_to(end_x, end_y)
        self.c.stroke()

    def polygon(self, points, color):
        self.ink(color)
        self.c.move_to(*points[0])
        for point in points[1:]:
            self.c.line_to(*point)
        self.c.close_path()
        self.c.fill()

    def label(self, x, y, text, size=3.3, color=INK, *, align=0, bold=False, serif=False):
        self.ink(color)
        self.c.select_font_face(SERIF if serif else SANS, cairo.FONT_SLANT_NORMAL,
                                cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        self.c.set_font_size(size)
        self.c.move_to(x - self.c.text_extents(text).x_advance * align, y)
        self.c.show_text(text)

    def image(self, name, x, y, width, height):
        # Composite alpha on paper. Embed only pixels, without metadata or source paths.
        with Image.open(self.source / f"{name}.png") as src:
            w, h = src.size
            if abs(h - w * height / width) > 1:
                raise ValueError(f"{name}: unexpected camera aspect ratio {w} × {h}")
            white = Image.new("RGB", src.size, "white")
            rgba = src.convert("RGBA")
            white.paste(rgba, mask=rgba.getchannel("A"))
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        surface.get_data()[:] = white.tobytes("raw", "BGRX" if byteorder == "little" else "XRGB")
        surface.mark_dirty()
        jpeg = BytesIO()
        white.save(jpeg, "JPEG", quality=85 if self.compact else 94, subsampling=2 if self.compact else 0)
        surface.set_mime_data(cairo.MIME_TYPE_JPEG, jpeg.getvalue())
        # Cairo can defer reading source pixels and JPEG data until page emission.
        self.pictures.append((surface, jpeg))
        self.c.save()
        self.c.translate(x, y)
        self.c.scale(width / w, height / h)
        self.c.set_source_surface(surface)
        self.c.paint()
        self.c.restore()

    def frame(self, number, title, subtitle, scaled=False):
        code = f"A – {number:02}"
        self.pdf.add_outline(cairo.PDF_OUTLINE_ROOT, f"{code}    {title}", f"page={number+1}", 0)
        self.line(16, 16, 16, 25, RED, 1.6)
        self.label(21, 24, title, 8.6, bold=True, serif=True)
        self.label(66, 23.5, subtitle, 3.8, GREY, bold=True)
        self.label(378, 23.5, "南京大学   /   鼓楼校区    ·    北大楼", 3.8, align=1)
        self.label(404, 24, code, 5.1, RED, bold=True, align=1)
        self.line(16, 32, 404, 32, weight=0.34)
        self.line(16, 264, 404, 264, weight=0.34)
        self.label(16, 276, "NJU   3D", 5.2, bold=True)
        self.label(16, 283, "GULOU   /   03", 3, GREY, bold=True)
        self.line(49, 270, 49, 283, LIGHT)
        self.label(56, 275.5, "资料依据   南京大学档案馆《筑言·鼓楼》", 3.6)
        self.label(56, 283, "外观重建第三稿，仅供模型复核。未经现场测绘，不作施工依据。", 3.3, GREY)
        if scaled:
            self.label(218, 275.5, "1 : 200     /     A3 原尺寸打印", 3.6, bold=True)
            self.label(218, 283, "尺寸与标高均以米为单位", 3.3, GREY)
            for i, d in enumerate((0, 2, 4, 6, 8)):
                x = 288 + d * SCALE
                self.line(x, 280, x + 2 * SCALE, 280, INK if i % 2 == 0 else LIGHT, 1.65)
            for d in (0, 2, 10):
                self.label(288 + d * SCALE, 275, str(d) if d < 10 else "10 m", 3.3, align=.5)
        else:
            self.label(218, 275.5, "透视图     /     无比例", 3.6, bold=True)
            self.label(218, 283, "BLENDER     /     CYCLES", 3.3, GREY)
        self.line(360, 270, 360, 283, LIGHT)
        self.label(404, 276, "外观复核图册", 4, align=1, bold=True)
        self.label(404, 283, "EXTERIOR   STUDY", 3.2, GREY, align=1)

    def cover(self):
        self.frame(0, "外观重建", "ARCHITECTURAL RECONSTRUCTION")
        self.image("hero", 16, 48, 300, 200)
        self.label(328, 55, "03     /     模型复核", 4.5, RED, bold=True)
        self.label(326, 92, "北大楼", 21, bold=True, serif=True)
        self.label(328, 106, "NORTH   BUILDING", 5, bold=True)
        self.line(328, 120, 404, 120)
        self.label(328, 132, "南京大学鼓楼校区", 4.5)
        self.label(328, 141, "NANJING   UNIVERSITY", 3.4, GREY)
        for i, heading in enumerate(("南立面", "东立面与塔顶", "屋顶平面", "场景透视", "平面校核")):
            y = 179 + i * 17
            self.line(328, y-11, 404, y-11, LIGHT)
            self.label(328, y, f"A – {i+1:02}", 3.9, RED, bold=True)
            self.label(350, y, heading, 4.3)
        self.c.show_page()

    def levels(self, x, start):
        for z, left in zip(LEVELS, start, strict=True):
            y = GRADE - z * SCALE
            self.line(left, y, x-2, y, LIGHT, .17, (1.4, 1))
            self.line(x-2, y, x+19, y, GREY)
            self.polygon([(x-1.5, y-2.6), (x+1.5, y-2.6), (x, y)], RED)
            self.label(x+3, y-1.6, f"+{z:.3f}" if z else "±0.000", 3.5, bold=True)

    def chain(self, center, half, top, split=False):
        y = 238
        a, b = center-half*SCALE, center+half*SCALE
        for x in (a, b):
            self.line(x, top, x, y+2, GREY, .17)
        self.line(a-2, y, b+2, y, GREY)
        for x in (a, b):
            self.line(x-1.2, y+1.2, x+1.2, y-1.2, weight=.43)
        self.label(center, y-2, f"{2*half:.3f}", 3.6, align=.5, bold=True)
        if split:
            t = HALF_BAY * SCALE
            y -= 11
            self.line(a-2, y, b+2, y, GREY)
            xs = (a, center-t, center+t, b)
            for x in xs[1:3]:
                self.line(x, top, x, y+2, GREY, .17)
            for x in xs:
                self.line(x-1.2, y+1.2, x+1.2, y-1.2, weight=.43)
            for x, end in zip(xs, xs[1:]):
                self.label((x+end)/2, y-2, f"{(end-x)/SCALE:.3f}", 3.4, align=.5)

    def elevation(self, east=False):
        top = GRADE - (CAMERA_Z + 20) * SCALE
        if east:
            self.frame(2, "东立面", "EAST ELEVATION   /   TOWER", True)
            self.image("east", 16, top, 40*SCALE, 40*SCALE)
            self.levels(207, (190, 178, 184, 132, 130, 115))
            self.chain(16 + (20-CAMERA_Y)*SCALE, HALF_DEPTH, GRADE+2)
            self.line(53, GRADE, 192, GRADE, weight=.35)
            self.image("tower", 244, 55, 160, 160)
            self.label(244, 227, "塔顶南面", 5.2, bold=True, serif=True)
            self.label(404, 227, "局部透视    /    无比例", 3.6, GREY, align=1)
            self.label(244, 238, "南面红星及双孔石栏板参照实景照片。纹样与材料色泽待现场核对。", 3.6)
            self.label(16, 255, f"主体进深 {DEPTH:.3f} m，北墙至二层阳台外缘 {HALF_DEPTH-BALCONY_Y:.3f} m，"
                       f"至南阶前缘 {HALF_DEPTH-TOE_Y:.3f} m。", 3.6, GREY)
        else:
            self.frame(1, "南立面", "SOUTH ELEVATION", True)
            self.image("south", 3, top, 80*SCALE, 40*SCALE)
            if (self.source / "cornerstone.png").is_file():
                self.image("cornerstone", 27, 46, 81, 54)
                self.label(27, 109, "西南角勒石", 4.1, bold=True)
                self.label(108, 109, "透视示意，纹饰与尺度为推定", 3.5, GREY, align=1)
            self.levels(384, (373, 368, 372, 347, 239, 225))
            self.chain(203, HALF_WIDTH, GRADE+2, True)
            self.line(20, GRADE, 378, GRADE, weight=.35)
            self.label(16, 255, f"中段 {CENTRAL_BAY:.3f} m 包含两侧折肩。按平面与立面拟合，塔身墙面宽度推定为 {TOWER:.3f} m。", 3.6, GREY)
        self.c.show_page()

    def roof(self):
        self.frame(3, "屋顶平面", "ROOF PLAN", True)
        self.image("roof", 3, 40, 80*SCALE, 40*SCALE)
        self.chain(203, HALF_WIDTH, 190)
        # Y is centred at −2 in the top camera. Witness lines locate the wall faces.
        north = 140 + (CAMERA_Y - HALF_DEPTH) * SCALE
        south = 140 + (CAMERA_Y + HALF_DEPTH) * SCALE
        self.line(391, north-2, 391, south+2)
        for y in (north, south):
            self.line(379, y, 393, y, GREY)
            self.line(390, y+1, 392, y-1, weight=.43)
        self.c.save()
        self.c.translate(389, (north + south)/2)
        self.c.rotate(-pi / 2)
        self.label(0, 0, f"{2*HALF_DEPTH:.3f}", 3.6, align=.5, bold=True)
        self.c.restore()
        self.label(390, 48, "N", 4.2, align=.5, bold=True)
        self.polygon([(390, 51), (390, 64), (385.7, 67)], RED)
        self.polygon([(390, 51), (390, 64), (394.3, 67)], INK)
        self.label(16, 255, "尺寸按主楼外墙面计算，檐口出挑另计。模型标高为主脊 +18.915 m、翼角 +12.02936 m。上方为局部北向（+Y），与真北的夹角待测。", 3.6, GREY)
        self.c.show_page()

    def footprints(self):
        """Overlay the wall datums, balcony lip and stair toe at plotting scale."""
        self.frame(5, "平面校核", "PLAN   /   CONTROL DIMENSIONS", True)
        x0,y0 = 198,121
        teal = "17665e"
        def x(m):
            return x0+SCALE*m
        def y(m):
            return y0-SCALE*m

        for a,color,dash,name in [(16,RED,(2,1),"第二稿    beedcf7"),
                                  (87,teal,(),"第三稿    墙面控制线")]:
            self.line(a,43,a+11,43,color,.56,dash)
            self.label(a+15,44.5,name,4,color,bold=True)
        self.label(404,44.5,"南入口向下     /     外墙、阳台及台阶投影，省略线脚和室内",3.6,GREY,align=1)
        self.line(17,y0,365,y0,LIGHT,.2,(3,1))
        self.line(x0,69,x0,y(CY)-9,LIGHT,.2,(3,1))
        self.line(x0,y(CY)+8,x0,203,LIGHT,.2,(3,1))
        for sign in (-1,1):
            u = x(sign*HALF_WIDTH)
            self.line(u,56,u,y(HALF_DEPTH)-2,GREY)
            self.line(u-1.4,60.4,u+1.4,57.6,INK,.43)
        self.line(x(-HALF_WIDTH)-2,59,x(HALF_WIDTH)+2,59)
        self.label(x0,57,f"{SPAN:.3f}",4.1,bold=True,align=.5)
        def trace(points, color=teal, weight=.36, dash=()):
            for (u,v),(p,q) in zip(points,points[1:]):
                self.line(x(u),y(v),x(p),y(q),color,weight,dash)

        # Both revisions use the same wall, balcony lip and stair toe.
        # Draw them once. Plot the finer archived tower line last so the
        # 60 mm offset remains visible at 1:200 (0.30 mm on paper).
        w,h = HALF_WIDTH,HALF_DEPTH
        trace([(-w,h),(w,h),(w,-h),(-w,-h),(-w,h)])
        front = CY-TOWER/2
        trace([(-2.9715,front),(-2.9715,BALCONY_Y),(2.9715,BALCONY_Y),(2.9715,front)])
        trace([(-3.16,front),(-3.16,TOE_Y),(3.16,TOE_Y),(3.16,front)])
        for r,cy,color,weight,dash in [(TOWER/2,CY,teal,.32,()),
                                       (PREV_TOWER/2,PREV_CY,RED,.19,(1.7,1.2))]:
            trace([(-r,cy+r),(r,cy+r),(r,cy-r),(-r,cy-r),(-r,cy+r)],color,weight,dash)
            trace([(-r,cy),(r,cy)],color,weight,dash)
        self.label(x0+3,y0-3,"O   (0, 0)",3.3,GREY)
        self.label(x0,y(CY)-3,"塔身",4,teal,bold=True,align=.5)
        self.label(x0,y(CY)+6,f"估宽 {TOWER:.3f}",3.3,teal,align=.5)
        self.label(64,92,"主楼矩形中心为局部原点",4.3,bold=True)
        self.label(64,101,"＋X 东     /     ＋Y 局部北     /     ＋Z 上",3.45,GREY)
        self.label(328,103,"N",4.2,bold=True,align=.5)
        self.polygon([(328,82),(323.5,97),(328,93)],RED)
        self.polygon([(328,82),(332.5,97),(328,93)],INK)
        for i,stop in enumerate((-HALF_DEPTH,BALCONY_Y,TOE_Y)):
            u = 370+i*14
            a,b = y(HALF_DEPTH),y(stop)
            self.line(359.5,a,u+2,a,GREY,.18)
            self.line(359.5 if not i else 215,b,u+2,b,GREY,.18)
            self.line(u,a-2,u,b+2)
            for v in (a,b):
                self.line(u-1.2,v+1.2,u+1.2,v-1.2,INK,.44)
            self.c.save()
            self.c.translate(u-2,(a+b)/2)
            self.c.rotate(-pi/2)
            self.label(0,0,f"{HALF_DEPTH-stop:.3f}",4,bold=True,align=.5)
            self.c.restore()
        for i,(title,old,new) in enumerate([
                ("塔身墙面宽度",PREV_TOWER,TOWER),
                ("塔身相对主楼南墙出挑",PREV_PROJECTION,TOWER_PROJECTION),
                ("塔心 Y 坐标",PREV_CY,CY)]):
            u = 16+i*132
            self.line(u,208,u+120,208,LIGHT,.27)
            self.label(u,217,title,4.6,bold=True,serif=True)
            self.label(u,230,f"{old:.3f}".replace("-","−"),5.6,RED)
            self.label(u+28,230,"→",4,GREY)
            self.label(u+40,230,f"{new:.3f}".replace("-","−"),5.6,teal,bold=True)
            self.label(u+120,230,f"{new-old:+.3f} m".replace("-","−"),4,GREY,align=1)
        self.label(16,246,f"三条进深约束不变      主楼 {DEPTH:.3f} m     /     北墙至二层阳台外缘 "
                   f"{HALF_DEPTH-BALCONY_Y:.3f} m     /     北墙至南阶前缘 {HALF_DEPTH-TOE_Y:.3f} m",3.8,bold=True)
        self.label(16,255,f"塔身按正方形拟合，宽度、出挑及塔心位置均为推定。二层阳台自塔身南墙挑出 {BALCONY:.3f} m。"
                   "两稿重合的轮廓只绘一次。",3.6,GREY)
        self.c.show_page()

    def views(self):
        self.frame(4, "场景透视", "EXTERIOR VIEWS")
        h = 380 / (1.5 + 16/9)
        for i, (name, x, title, note) in enumerate((
                ("overview", 16, "鸟瞰", "主屋脊与塔楼的衔接，入口与草坪的关系"),
                ("lawn", 24+h*1.5, "草坪视角", "从主楼南侧观察入口、窗列与塔楼轮廓"))):
            self.image(name, x, 77, h * (1.5 if i == 0 else 16/9), h)
            self.label(x, 69, f"0{i+1}", 4.6, RED, bold=True)
            self.label(x+11, 69, title, 6.2, bold=True, serif=True)
            self.label(x, 207, note, 4.2)
        self.label(16, 255, "周边景观为示意，植被位置、比例及遮挡范围待复核。", 3.6, GREY)
        self.c.show_page()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="本轮渲染图所在目录")
    parser.add_argument("--compact", action="store_true", help="生成小型 review.pdf 供仓库预览")
    args = parser.parse_args()
    run = args.run
    target = run / ("review.pdf" if args.compact else "north-study.pdf")
    if target.exists():
        parser.error(f"{target} 已存在，请使用新构建目录")
    with BytesIO() as data:
        folio = Folio(run, data, args.compact)
        folio.cover()
        folio.elevation()
        folio.elevation(east=True)
        folio.roof()
        folio.views()
        folio.footprints()
        folio.pdf.finish()
        with target.open("xb") as out:
            out.write(data.getbuffer())
    print(target)


if __name__ == "__main__":
    main()
