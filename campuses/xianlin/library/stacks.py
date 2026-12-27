"""Close reading-room study of case widths, labels and aisle guide."""
from math import cos, sin, pi, atan2
from pathlib import Path
from random import Random
import sys
import bpy
from mathutils import Matrix, Vector

from model import Batch, instance, collection, MATERIALS
from observation import KX, KY, KZ, PITCH, WIDTH
from surface import finish

SECTION = 'Du Xia | Catalogue K'


def prototype():
    # Adopt 2.186 m from the other banks. Change only the six front cases
    # where the photograph shows the full ends, depth and spine rhythm.
    finish('bound', '9b442a', .45, .02, .24, 45.)
    finish('foilboard', 'ced7cc', .28, .16, .081, 44.)
    finish('card', '0868ac', .41, .03)
    finish('tabs', '2e313d', .46, .012)
    for variant in range(3):
        g = Batch()
        rng = Random(527+variant)
        for j in range(5):
            y = (j-2)*.952
            g.box('ivory', 0, y, 1.093, WIDTH, .044, 2.186)
            for sign in (-1,1):
                g.box('foilboard', sign*(WIDTH/2-.009), y, 1.101, .018, .048, 2.162)
        g.box('sill', 0, 0, .056, WIDTH-.023, 3.812, .112)
        for i in range(7):
            z = .122+i*.339
            g.box('ivory', 0, 0, z, WIDTH-.015, 3.79, .033)
            if i == 6:
                continue
            for j in range(4):
                a = -1.879+j*.952
                u = a + rng.uniform(0., .022)
                while u+.086 < a+.906:
                    w = rng.uniform(.027,.081)
                    h = rng.uniform(.211,.291)
                    depth = rng.uniform(.391,.467)
                    m = rng.choice(('ivory','slate','ink','bound','red','dust','cover','flax','paper','paper'))
                    g.box(m,0,u+w/2,z+.018+h*.5,depth,w-.002,h)
                    # Sequential spines, top edges and catalogue bands. Avoid
                    # repeating one giant book across adjacent shelf divisions.
                    g.box('paper',0,u+w/2,z+.016+h,depth-.016,w-.009,.005)
                    g.box('paper',0,u+w/2,z+.058,depth+.004,w-.005,.033)
                    if rng.random() < .61:
                        g.box('tabs' if m in ('paper','ivory') else 'paper',0,u+w/2,
                              z+.017+h*.74,depth+.003,.009,h*.34)
                    u += w + (rng.uniform(.014,.092) if rng.random() < .088 else 0.)
        for side in (-1,1):
            g.box('aqua',0,side*1.93,1.951,.467,.008,.376)
            for z in (.451,.793,1.142):
                g.box('sill',0,side*1.927,z,.472,.003,.004)
            for x in (-.095,.097):
                g.box('tabs',x-.031,side*1.936,1.985,.009,.004,.086)
                for direction in (-1,1):
                    g.line('tabs',(x-.032,side*1.936,1.981),
                           (x+.028,side*1.936,1.983+.046*direction),.006,.011)
            g.box('white',0,side*1.936,1.958,.006,.004,.234)
            for x in (-.109,.109):
                g.box('tabs',x,side*1.937,1.896,.163,.004,.008)
            for z in (.157,.503):
                for row in range(4):
                    for col in range(7):
                        g.box('sill',(col-3)*.046,side*1.927,z+row*.039,.011,.004,.01)
        g.finish('folio'+str(variant))


def label(orientation, origin, text, height, key, colour, font, *, width=None, left=False,
          section=SECTION, tracking=1.):
    """Temporary Noto type, scaled after contour cleanup to preserve small type."""
    from lettering import contour_mesh
    from model import metric_uv
    curve = bpy.data.curves.new('Temporary catalogue type','FONT')
    curve.font, curve.body = font, text
    curve.align_x = curve.align_y = 'CENTER'
    curve.resolution_u = 2
    curve.space_character = tracking
    curve.size = 2.81
    curve.extrude = .018
    source = bpy.data.objects.new('Temporary catalogue type', curve)
    collection(section).objects.link(source)
    graph = bpy.context.evaluated_depsgraph_get()
    raw = bpy.data.meshes.new_from_object(source.evaluated_get(graph))
    valid = [tuple(t.vertices) for t in raw.loop_triangles if t.area > 1e-10]
    mesh = bpy.data.meshes.new('xl_dx_guide_'+key)
    mesh.from_pydata([tuple(v.co) for v in raw.vertices], [], valid)
    mesh.update()
    bpy.data.meshes.remove(raw)
    bpy.data.objects.remove(source, do_unlink=True)
    bpy.data.curves.remove(curve)
    contour_mesh(mesh, metric_uv)
    mesh.materials.append(MATERIALS[colour])
    sx=sy=height
    if width:
        x0=min(v.co.x for v in mesh.vertices)
        x1=max(v.co.x for v in mesh.vertices)
        y0=min(v.co.y for v in mesh.vertices)
        y1=max(v.co.y for v in mesh.vertices)
        sx,sy=width/(x1-x0),height/(y1-y0)
        for v in mesh.vertices:
            v.co.x -= x0 if left else (x0+x1)*.5
            v.co.y -= (y0+y1)*.5
        mesh.update()
    ob = instance(section,'guide_type_'+key,mesh,origin)
    ob.rotation_euler = (ob.rotation_euler.to_matrix() @ orientation).to_euler()
    ob.scale = (sx,sy,min(.041,height))
    ob['transcription'] = text


def guide():
    from detailing import tube
    g = Batch()
    # Top edge leans back from the reader. Positions come from the measured
    # four corners on the registration photo and a rectangular board prior.
    origin = Vector((KX+.2204, KY-.9376, KZ+.6835))
    angle, rake = .1662, atan2(.2525,1.0456)
    basis = Matrix.Rotation(angle,3,'Z') @ Matrix.Rotation(pi/2-rake,3,'X')
    def p(x,y,z):
        return origin+basis@Vector((x,y,z))
    def panel(mat,x,y,z,w,h,t):
        ring = [p(x+i*w/2,y+j*h/2,z-t/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        g.solid(mat,ring,[q+basis@Vector((0.,0.,t)) for q in ring])
    panel('white',0,0,0,.784,1.07,.015)
    panel('card',0,.362,.008,.784,.304,.004)
    panel('sill',0,-.112,.009,.768,.004,.003)
    for d in (-1,1):
        panel('silver',d*.391,0,0,.027,1.079,.035)
        panel('silver',0,d*.528,0,.792,.022,.035)
        a = p(.418*d,.082,.0)
        g.post('silver',a.x,a.y,KZ,.018,a.z-KZ,16)
        g.box('silver',a.x,a.y,KZ+.019,.055,.61,.038,angle)
        tube(g,'silver',p(.389*d,.025,0),p(.429*d,.025,0),.023,12)
    font = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.is_file():
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'landmarks'))
        family = bpy.data.fonts.load(str(font))
        for i,(text,y,h,m) in enumerate([
            ('南京大学仙林图书馆',.404,.044,'white'), ('中文图书阅览区',.309,.075,'white'),
            ('H～K',.055,.225,'tabs'), ('H   语言、文字',-.165,.031,'tabs'),
            ('I    文学',-.217,.031,'tabs'), ('J    艺术',-.269,.031,'tabs'),
            ('K   历史、地理',-.321,.031,'tabs')]):
            label(basis,p(0,y,.011),text,h,str(i),m,family)
        bpy.data.fonts.remove(family)
    g.finish('catalogue', SECTION)
    # Strip-light tracks and shallow cove seams over the front bank.
    g = Batch()
    for i in range(8):
        x = -42.08+i*1.605
        g.box('charcoal',x,51.52,13.318,.258,12.21,.103)
        for seg in range(6):
            y = 46.21+seg*2.159
            for u in (-.05,.05):
                g.box('strip',x+u,y,13.257,.076,1.115,.034)
        if i != 7:
            g.box('white',x+.8025,51.52,13.341,1.334,12.21,.133)
    g.finish('catalogue_tracks', SECTION)
