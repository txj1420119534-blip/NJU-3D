"""Xianlin campus navigator. Optional Blender single-file add-on.

Reads only the two named UTF-8 tables next to the current main file and only
after an explicit click. Does not save files, load scripts, fetch resources,
create cameras or use frame-change handlers.
"""

bl_info = {
    'name': 'NJU-3D · 仙林定位',
    'author': 'NJU-3D',
    'version': (1, 0, 0),
    'blender': (4, 5, 0),
    'location': '3D Viewport > Sidebar > 仙林',
    'description': '从底图编号定位楼群、主场景物体与库，搜索机位并还原画幅',
    'category': '3D View',
}

import csv
from pathlib import Path

import bpy
from bpy.props import CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty
from bpy.props import IntProperty, PointerProperty, StringProperty
from mathutils import Vector


def area(key):
    for tags, title in (
        (('du_',), '杜厦图书馆'),
        (('Rail', 'Metro'), '地铁'),
        (('Gate', 'gate', 'Inscription', 'SouthVR', 'WalkGate', 'Gold', 'OldGold'), '校门与题名'),
        (('Gym', 'Athletics'), '方肇周体育馆与运动场'),
        (('JinDa', 'ZhongDa', 'Ginkgo'), '校园林荫路'),
        (('Teach_',), '公教楼'),
        (('Sishan',), '思善堂'),
        (('Huaian',), '淮安楼与档案馆'),
        (('Jingwen', 'JW_'), '敬文活动中心'),
        (('Museum',), '校史馆'),
        (('Env', 'Chemistry', 'Cube', 'West201'), '西门与理科楼'),
        (('Hotel', 'WestStep', 'Xingyun'), '星云楼与会议中心'),
        (('XXH_',), '香雪海'),
        (('Observ', 'Weather', 'Chunpu', 'Astro'), '天文与气象'),
        (('Life_', 'Parcel', 'Caigentan'), '宿舍与生活服务'),
        (('Lake', 'L0', 'L1', 'L2', 'L5', 'L9', 'BlueHigh'), '湖区'),
        (('Office',), '行政楼'),
    ):
        if key.startswith(tags):
            return title
    return '校区'


def primary(scene):
    return bool(
        scene
        and scene.name.startswith('NJU · Xianlin')
        and 'Journey' not in scene.name
        and scene.objects.get('xl_view_All')
        and scene.objects.get('use_XL_Library')
    )


def aspect(camera):
    a = float(camera.get('aspect', 16 / 9))
    if not 0.1 < a < 12:
        raise ValueError(camera.name)
    return a


def contents(folder, name):
    path = folder / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2**21:
        raise ValueError('请检查同目录的 ' + name)
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not 1 <= len(rows) <= 2048:
        raise ValueError(name)
    return rows


def checked(scene, folder):
    places = contents(folder, 'Places.csv')
    cameras = contents(folder, 'Views.csv')
    refs = set()
    records = []
    for r in places:
        obj = scene.objects.get(r['mount'])
        keys = r['map_refs'].split()
        if not obj or r['ref'] not in keys or refs.intersection(keys):
            raise ValueError('请更新建筑索引 ' + r['ref'])
        refs.update(keys)
        group = obj.instance_collection
        if r['collection']:
            if not group or group.name != r['collection'] or not group.library:
                raise ValueError(obj.name)
            actual = 'Libraries/' + Path(bpy.path.abspath(group.library.filepath)).name
        else:
            if obj.type != 'MESH' or obj.library:
                raise ValueError(obj.name)
            actual = 'Xianlin.blend'
        if actual != r['source']:
            raise ValueError('源库不符 ' + r['title'])
        centre = tuple(float(r['centre_' + a]) for a in 'xyz')
        distance = float(r['distance_m'])
        if not (all(abs(x) < 5000 for x in centre) and 1 < distance < 5000):
            raise ValueError(r['ref'])
        records.append(
            dict(
                title=r['title'],
                zone=r['district'],
                target=obj.name,
                ident=r['ref'],
                focus=centre,
                distance=distance,
                source=actual,
                detail=r['map_refs'],
                key=' '.join(
                    r[k]
                    for k in ('title', 'district', 'group', 'mount', 'map_refs', 'source', 'nadir_mesh')
                ),
            )
        )
    shots = []
    for r in cameras:
        obj = scene.objects.get('xl_view_' + r['key'])
        if not obj or obj.type != 'CAMERA' or abs(aspect(obj) - float(r['aspect'])) > 0.00001:
            raise ValueError('请更新机位索引 ' + r['key'])
        shots.append(
            dict(
                title=r['title'],
                zone=r['area'],
                target=obj.name,
                ident=r['key'],
                detail=r['mood'],
                key=' '.join([r['title'], r['area'], obj.name, r['mood']]),
            )
        )
    expected = {o.name for o in scene.objects if o.type == 'CAMERA' and o.name.startswith('xl_view_')}
    if sorted(o['target'] for o in shots) != sorted(expected):
        raise ValueError('机位数量已改变')
    return records, shots


def populate(wm, scene, folder):
    records, shots = checked(scene, folder)
    book = wm.nju_xianlin
    book.file = ''
    for series, rows in ((book.places, records), (book.cameras, shots)):
        series.clear()
        for data in rows:
            row = series.add()
            for key, value in data.items():
                setattr(row, key, value)
    book.first = book.second = 0
    book.find = ''
    book.file = bpy.data.filepath
    return len(records), len(shots)


class XIANLIN_PG_record(bpy.types.PropertyGroup):
    title: StringProperty()
    zone: StringProperty()
    target: StringProperty()
    ident: StringProperty()
    key: StringProperty()
    detail: StringProperty()
    source: StringProperty()
    focus: FloatVectorProperty(size=3)
    distance: FloatProperty()


def matches(row, term):
    key = row.key.casefold()
    return all(word in key for word in term.casefold().split())


def listing(book):
    return (book.places, 'first') if book.mode == 'PLACE' else (book.cameras, 'second')


def jump_to_first(book, _context):
    rows, attr = listing(book)
    for i, item in enumerate(rows):
        if matches(item, book.find):
            setattr(book, attr, i)
            return


class XIANLIN_PG_book(bpy.types.PropertyGroup):
    places: CollectionProperty(type=XIANLIN_PG_record)
    cameras: CollectionProperty(type=XIANLIN_PG_record)
    first: IntProperty(min=0)
    second: IntProperty(min=0)
    find: StringProperty(
        name='查找',
        description='名称、底图编号、物体、库文件或机位代号。空格分隔多个词',
        update=jump_to_first,
    )
    file: StringProperty()
    mode: EnumProperty(
        name='查找范围',
        items=[('PLACE', '建筑', '工作轮廓'), ('VIEW', '机位', '固定摄影机')],
        update=jump_to_first,
    )


def current(context):
    if primary(context.scene):
        book = context.window_manager.nju_xianlin
        if book.file and book.file == bpy.data.filepath:
            rows, attr = listing(book)
            idx = getattr(book, attr)
            if idx < len(rows) and matches(rows[idx], book.find):
                return rows[idx]
    return None


class XIANLIN_UL_rows(bpy.types.UIList):
    def filter_items(self, context, data, propname):
        flags = [self.bitflag_filter_item if matches(r, data.find) else 0 for r in getattr(data, propname)]
        return flags, []

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        camera = data.mode == 'VIEW'
        layout.label(text=item.title, icon='CAMERA_DATA' if camera else 'HOME')
        if camera and item.title != item.ident:
            layout.label(text=item.ident)
        elif not camera:
            layout.label(text=item.zone)


class XIANLIN_OT_read(bpy.types.Operator):
    bl_idname = 'xianlin.read'
    bl_label = '读取同目录索引'
    bl_description = '从 Xianlin.blend 旁读取 Places.csv 和 Views.csv，核查物体和库名'

    @classmethod
    def poll(cls, context):
        return primary(context.scene) and bool(bpy.data.filepath)

    def execute(self, context):
        try:
            n, m = populate(context.window_manager, context.scene, Path(bpy.data.filepath).parent)
        except (KeyError, TypeError, ValueError, OSError, csv.Error) as err:
            context.window_manager.nju_xianlin.file = ''
            self.report({'ERROR'}, str(err))
            return {'CANCELLED'}
        self.report({'INFO'}, f'{n} 个工作轮廓，{m} 个机位')
        return {'FINISHED'}


def aim(space, item, ob):
    region = space.region_3d
    if ob.type == 'CAMERA':
        # Keep preview local. Blender uses the scene's render aspect until
        # the user applies the camera and its measured framing.
        space.use_local_camera = True
        space.camera = ob
        region.view_camera_zoom = 0.0
        region.view_camera_offset = (0.0, 0.0)
        region.view_perspective = 'CAMERA'
    else:
        region.view_perspective = 'PERSP'
        region.view_location = item.focus
        region.view_rotation = Vector((0.24, 1, -0.87)).to_track_quat('-Z', 'Y')
        region.view_distance = item.distance * max(1, space.lens / 47.0)


def frame(scene, cam):
    if cam.type != 'CAMERA' or not cam.name.startswith('xl_view_') or not primary(scene):
        raise ValueError('请在静态主场景选择机位')
    a = aspect(cam)
    h = round(scene.render.resolution_x / a)
    if h < 4 or h > 65536:
        raise ValueError('请先调整渲染宽度')
    scene.camera = cam
    scene.render.resolution_y = h
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0


class XIANLIN_OT_aim(bpy.types.Operator):
    bl_idname = 'xianlin.aim'
    bl_label = '定位'
    bl_description = '在当前三维视图中取景，保留主场景的出图相机和画幅'

    @classmethod
    def poll(cls, context):
        return bool(
            context.area
            and context.area.type == 'VIEW_3D'
            and not context.space_data.region_quadviews
            and current(context)
        )

    def execute(self, context):
        item = current(context)
        obj = context.scene.objects.get(item.target)
        if not obj or context.space_data.local_view:
            self.report({'WARNING'}, '请退出局部视图，或重新读取索引')
            return {'CANCELLED'}
        aim(context.space_data, item, obj)
        context.area.tag_redraw()
        return {'FINISHED'}


class XIANLIN_OT_use(bpy.types.Operator):
    bl_idname = 'xianlin.use'
    bl_label = '应用'
    bl_options = {'UNDO'}
    bl_description = '摄影机设为主场景出图机位并按当前宽度改高。建筑仅选择挂载物体'

    @classmethod
    def poll(cls, context):
        return current(context) is not None and context.mode == 'OBJECT'

    def execute(self, context):
        item = current(context)
        ob = context.view_layer.objects.get(item.target)
        if not ob:
            self.report({'WARNING'}, '请检查物体与视图层')
            return {'CANCELLED'}
        if ob.type == 'CAMERA':
            try:
                frame(context.scene, ob)
            except ValueError as err:
                self.report({'WARNING'}, str(err))
                return {'CANCELLED'}
        else:
            if ob.hide_select or not ob.visible_get():
                self.report({'WARNING'}, '请先允许该组在视图层内选择')
                return {'CANCELLED'}
            for obj in context.selected_objects:
                obj.select_set(False)
            ob.select_set(True)
            context.view_layer.objects.active = ob
        return {'FINISHED'}


class XIANLIN_PT_places(bpy.types.Panel):
    bl_label = '仙林校区'
    bl_category = '仙林'
    bl_idname = 'XIANLIN_PT_places'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'

    def draw(self, context):
        ui = self.layout
        if not primary(context.scene):
            ui.label(text='请切换到仙林主场景')
            return
        book = context.window_manager.nju_xianlin
        ui.operator('xianlin.read', icon='FILE_REFRESH')
        if not book.file or book.file != bpy.data.filepath:
            return
        ui.prop(book, 'mode', expand=True)
        ui.prop(book, 'find', text='', icon='VIEWZOOM')
        place = book.mode == 'PLACE'
        series = 'places' if place else 'cameras'
        rows, attr = listing(book)
        n = sum(matches(r, book.find) for r in rows)
        ui.label(text=f'匹配 {n} / {len(rows)}')
        item = current(context)
        if not n:
            ui.label(text='可用编号或简称查找')
            return
        ui.template_list('XIANLIN_UL_rows', series, book, series, book, attr, rows=6)
        if not item:
            return
        ui.label(text=item.title)
        ui.label(text=item.target)
        if place:
            ui.label(text=item.source)
            ui.label(text=item.detail)
            ui.label(text='定位点为推定包围盒中心')
        else:
            obj = context.scene.objects.get(item.target)
            if obj:
                ui.label(text=f'{obj.data.lens:.2f} mm    {aspect(obj):.3f} ∶ 1')
            ui.label(text='预览沿用场景比例')
        row = ui.row(align=True)
        row.operator('xianlin.aim', text='转到此处' if place else '预览')
        row.operator('xianlin.use', text='选中挂点' if place else '设为出图机位')
        if not place:
            ui.label(text='出图机位会同步改画幅')


CLASSES = (
    XIANLIN_PG_record,
    XIANLIN_PG_book,
    XIANLIN_UL_rows,
    XIANLIN_OT_read,
    XIANLIN_OT_aim,
    XIANLIN_OT_use,
    XIANLIN_PT_places,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.nju_xianlin = PointerProperty(type=XIANLIN_PG_book, options={'SKIP_SAVE'})


def unregister():
    del bpy.types.WindowManager.nju_xianlin
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == '__main__':
    register()
