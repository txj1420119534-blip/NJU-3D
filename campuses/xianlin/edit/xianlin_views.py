"""Xianlin campus navigator. Optional Blender single-file add-on.

Reads the two UTF-8 index tables after an explicit click. A separate
undoable operator accepts a local JSON camera or path from the miniature.
No file writes, network access, script loading or frame-change handlers.
"""

bl_info = {
    'name': 'NJU-3D · 仙林定位',
    'author': 'NJU-3D',
    'version': (1, 2, 0),
    'blender': (4, 5, 0),
    'location': '3D Viewport > Sidebar > 仙林',
    'description': '从底图编号定位楼群、主场景物体与库，搜索机位并还原画幅',
    'category': '3D View',
}

import csv
import math
import json
import re
from pathlib import Path

import bpy
from bpy.props import CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty
from bpy.props import IntProperty, PointerProperty, StringProperty
from mathutils import Vector, Matrix
from bpy_extras.io_utils import ImportHelper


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


def scalar(value, low, high):
    if type(value) not in (float, int) or not low <= value <= high:
        raise ValueError('机位参数超出范围')
    return float(value)


def load_export(path, kind, limit):
    if not path.is_file() or path.stat().st_size > limit:
        raise ValueError('请选择沙盘保存的机位或路线 JSON')
    raw = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(raw, dict) or raw.get('format') != 'NJU-3D/Xianlin/' + kind:
        raise ValueError('导入类型与文件不符')
    if raw.get('coordinates') != 'EPSG:32650/n1985941955/ENU-m' or raw.get('frame') != 580:
        raise ValueError('请核对仙林局部原点和沙盘时间线')
    if not isinstance(raw.get('model'), str) or not re.fullmatch('[a-f0-9]{64}', raw['model']):
        raise ValueError('缺少沙盘模型摘要')
    return raw


def projection(raw):
    size = raw.get('pixels')
    if (
        not isinstance(size, list)
        or len(size) != 2
        or any(type(v) is not int or not 4 <= v <= 8192 for v in size)
    ):
        raise ValueError('无效的画面尺寸')
    ratio = scalar(size[0] / size[1], 0.16, 6.0)
    fov = math.radians(scalar(raw.get('fov_y_deg'), 20, 90))
    lens = scalar(18 / (math.tan(fov * 0.5) * ratio), 1.01, 5000)
    return size, ratio, lens


def new_camera(scene, shot, label, near, far):
    data = bpy.data.cameras.new(label)
    data.type = 'PERSP'
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = 36.0
    data.lens = shot['lens']
    data.clip_end = far
    data.clip_start = near
    obj = bpy.data.objects.new(label, data)
    scene.collection.objects.link(obj)
    obj['aspect'] = shot['ratio']
    obj['source_glb'] = shot['model']
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = shot['pixels']
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0
    scene.render.resolution_percentage = 100
    return obj


def read_frame(path):
    raw = load_export(path, 'Camera-1', 16384)
    size, ratio, lens = projection(raw)

    def vector(field, bound):
        a = raw.get(field)
        if not isinstance(a, list) or len(a) != 3:
            raise ValueError('机位缺失向量 ' + field)
        return Vector(tuple(scalar(v, -bound, bound) for v in a))

    pos = vector('eye', 10000.0)
    right, up, front = (vector(k, 1.0001) for k in ('right', 'up', 'front'))
    rot = Matrix((right, up, -front)).transposed()
    if (
        not rot.is_orthogonal
        or abs(rot.determinant() - 1) > 1e-5
        or any(abs(v.length - 1) > 1e-5 for v in rot)
    ):
        raise ValueError('机位需要单位正交朝向')
    if abs(lens - scalar(raw.get('lens_mm'), 1.01, 5000)) > 0.0001:
        raise ValueError('横向 36 毫米画幅的焦距与视角不符')
    near = scalar(raw.get('near_m'), 0.01, 8000.0)
    far = scalar(raw.get('far_m'), near + 0.1, 50000.0)
    month = raw.get('month')
    if type(month) is not int or month not in range(1, 13):
        raise ValueError('无效的太阳月序')
    hour = scalar(raw.get('solar_hour'), 5.0, 19.75)
    direction = vector('sun', 1.0001)
    if abs(direction.length - 1.0) > 0.00001:
        raise ValueError('无效的太阳朝向')
    bearing = math.degrees(math.atan2(direction.x, direction.y)) % 360.0
    height = math.degrees(math.asin(max(-1.0, min(1.0, direction.z))))
    clock = None
    if height >= 3:
        clock = dict(
            bearing=bearing,
            elevation=height,
            true_az=(bearing + 1.0396802) % 360.0,
            shadow_m=1.0 / math.tan(math.radians(height)),
            local=f'XL {month:02d}-15, solar hours {hour:.5f}',
        )
    return dict(
        matrix=Matrix.Translation(pos) @ rot.to_4x4(),
        pixels=size,
        ratio=ratio,
        lens=lens,
        near=near,
        far=far,
        model=raw['model'],
        month=month,
        hour=hour,
        height=height,
        sun=direction,
        clock=clock,
    )


def import_frame(scene, shot):
    """Create one independent camera. Keep the surveyed collection and its CSV untouched."""
    if not primary(scene):
        raise ValueError('请打开仙林主场景')
    obj = new_camera(scene, shot, 'XL_Scout', shot['near'], shot['far'])
    obj.rotation_mode = 'QUATERNION'
    obj.matrix_world = shot['matrix']
    obj['aim'] = list(shot['matrix'] @ Vector((0.0, 0.0, -10.0)))
    obj['sun_direction'] = list(shot['sun'])
    obj['solar_month'] = shot['month']
    obj['solar_hour'] = shot['hour']
    obj['mood'] = 'day' if shot['clock'] else 'dusk'
    return obj


def read_walk(path):
    """Validate a bounded, data-only path. Positions are metres in local grid ENU."""
    import numpy as np

    raw = load_export(path, 'Walk-1', 8 * 1024 * 1024)
    size, ratio, lens = projection(raw)
    if raw.get('eye_m') != 1.64 or raw['fov_y_deg'] != (79 if ratio < 0.8 else 63):
        raise ValueError('请导入固定视角、人眼高度的沙盘路线')
    for endpoint in ('source', 'goal'):
        key = raw.get(endpoint)
        if not isinstance(key, str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}', key):
            raise ValueError('无效的路线端点')
    target = raw.get('target')
    if target is not None:
        if not isinstance(target, list) or len(target) != 2:
            raise ValueError('无效的终点朝向')
        target = tuple(math.radians(scalar(v, -m, m)) for v, m in zip(target, (720, 85)))
    total = scalar(raw.get('metres'), 0.1, 6000)
    points = raw.get('floor')
    if not isinstance(points, list) or not 2 <= len(points) <= 50000:
        raise ValueError('路线需要 2 至 50,000 个地面采样点')
    xyz = np.empty((len(points), 3))
    for i, p in enumerate(points):
        if not isinstance(p, list) or len(p) != 3:
            raise ValueError('缺少三维地面坐标')
        xyz[i] = scalar(p[0], -3000, 3000), scalar(p[1], -3000, 3000), scalar(p[2], -40, 150)
    dx, dy, dz = np.diff(xyz, axis=0).T
    step = np.hypot(dx, dy)
    along = np.r_[0.0, np.cumsum(step)]
    if step.max() > 0.16001 or np.abs(dz).max() > 0.36 or abs(total - along[-1]) > 0.0001:
        raise ValueError('步长、台阶或累计里程与沙盘不符')
    if np.any((step < 1e-7) & (abs(dz) > 1e-5)):
        raise ValueError('路线出现垂直跳变')
    keep = np.r_[True, step >= 1e-7]
    return dict(
        points=xyz[keep],
        along=along[keep],
        pixels=size,
        ratio=ratio,
        lens=lens,
        source=raw['source'],
        goal=raw['goal'],
        target=target,
        model=raw['model'],
    )


def walk_curves(route, fps, speed):
    """Retain plan coordinates. Ease speed at both ends and limit pitch and yaw."""
    import numpy as np

    fps = scalar(fps, 12, 60.001)
    speed = scalar(speed, 0.74, 2.41)
    x, y, z = route['points'].T
    s = route['along']
    metres = s[-1]
    cruise = metres / speed
    accel = min(0.68, cruise)
    duration = cruise + accel
    steps = math.ceil(duration * fps)
    rest = math.ceil((3.6 if route['target'] else 0.8) * fps)
    if steps + 1 + rest > 160000:
        raise ValueError('路线超过 16 万帧，请分段导入，或降低帧率')
    # A linear ramp up to cruise speed, mirrored before the final stop.
    t = np.linspace(0, duration, steps + 1)
    dt = np.minimum(t, duration - t)
    a = np.maximum(0, accel - dt)
    dist = speed * (dt - 0.5 * accel + 0.5 * a * a / accel)
    dist = np.where(t <= duration * 0.5, dist, metres - dist).clip(0, metres)

    def smooth(values, sigma):
        width = max(1, math.ceil(3 * sigma * fps))
        wt = np.exp(-0.5 * (np.arange(-width, width + 1) / (sigma * fps)) ** 2)
        return np.convolve(np.pad(values, width, mode='edge'), wt / wt.sum(), 'valid')

    # Height smoothing leaves at most 5 cm of error at steps, none at rest.
    pos = np.column_stack([np.interp(dist, s, v) for v in (x, y, z)])
    level = pos[:, 2]
    level += np.clip(smooth(level, 0.115) - level, -0.05, 0.05) * np.minimum(dt / 0.45, 1) + 1.64
    # Symmetric chord for steering, slightly biased to see into bends.
    begin = np.maximum(0, dist - 0.45)
    end = np.minimum(metres, dist + 1.12)
    east, north = [np.interp(end, s, v) - np.interp(begin, s, v) for v in (x, y)]
    yaw = smooth(np.unwrap(np.arctan2(east, north)), 0.51)
    limit = math.radians(94) / fps
    for i in range(1, len(yaw)):
        yaw[i] = min(yaw[i - 1] + limit, max(yaw[i - 1] - limit, yaw[i]))
    # Smooth the final steering limit as well, then turn by the shorter arc.
    yaw = smooth(yaw, 0.155)
    pitch = math.radians(1.68)
    az, down = route['target'] or (yaw[-1], pitch)
    t = np.minimum(1, np.arange(1, rest + 1) / (rest * 0.9))
    ease = t * t * (3 - 2 * t)
    yaw = np.r_[yaw, yaw[-1] + math.remainder(az - yaw[-1], math.tau) * ease]
    tilt = np.r_[np.full(steps + 1, pitch), pitch + (down - pitch) * ease]
    return np.pad(pos, ((0, rest), (0, 0)), mode='edge'), math.pi / 2 - tilt, -yaw


def import_walk(scene, route, speed):
    import numpy as np

    if not primary(scene):
        raise ValueError('请打开仙林主场景')
    fps = scene.render.fps / scene.render.fps_base
    pos, rx, rz = walk_curves(route, fps, speed)
    frames = np.arange(1, len(pos) + 1)
    obj = new_camera(scene, route, 'XL_Walk', 0.12, 4980)
    obj.rotation_mode = 'XYZ'
    obj['source_stop'] = route['source']
    obj['last_stop'] = route['goal']
    obj['walk_m'] = float(route['along'][-1])
    obj['speed_mps'] = speed
    obj['fps_at_import'] = fps
    obj['last_moving_frame'] = len(pos) - math.ceil((3.6 if route['target'] else 0.8) * fps)
    obj.animation_data_create()
    act = bpy.data.actions.new('XL_Walk · ' + route['source'] + ' · ' + route['goal'])
    obj.animation_data.action = act
    linear = bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    mode = np.full(len(pos), linear, dtype='i')
    for path, axis, values in (
        ('location', 0, pos[:, 0]),
        ('location', 1, pos[:, 1]),
        ('location', 2, pos[:, 2]),
        ('rotation_euler', 0, rx),
        ('rotation_euler', 2, rz),
    ):
        curve = act.fcurves.new(path, index=axis)
        keys = curve.keyframe_points
        keys.add(len(pos))
        keys.foreach_set('co', np.column_stack((frames, values)).astype('f').ravel())
        keys.foreach_set('interpolation', mode)
        curve.update()
    obj.animation_data.action_slot = act.slots[0]
    scene.use_preview_range = False
    scene.frame_start = 1
    scene.frame_end = len(pos)
    scene.frame_step = 1
    scene.frame_set(1)
    return obj


def camera_view(context, obj):
    area = context.area
    if area and area.type == 'VIEW_3D':
        space = area.spaces.active
        if not space.region_quadviews:
            space.use_local_camera = True
            space.camera = obj
            space.region_3d.view_perspective = 'CAMERA'
            space.region_3d.view_camera_zoom = 0.0
            space.region_3d.view_camera_offset = (0.0, 0.0)


class XIANLIN_OT_import_walk(bpy.types.Operator, ImportHelper):
    bl_idname = 'xianlin.import_walk'
    bl_label = '导入漫步并设置帧范围'
    bl_description = '从沙盘路线 JSON 新增相机动画，设置画幅、起止帧与步长，关闭预览范围。保留现有灯光'
    bl_options = {'REGISTER', 'UNDO'}
    filename_ext = '.json'
    filter_glob: StringProperty(default='*.json', options={'HIDDEN'})
    speed: FloatProperty(name='巡航步速 (m/s)', min=0.75, max=2.4, default=1.42, precision=2)

    def execute(self, context):
        try:
            route = read_walk(Path(self.filepath))
            obj = import_walk(context.scene, route, self.speed)
        except (ValueError, OSError, RecursionError) as err:
            self.report({'ERROR'}, str(err))
            return {'CANCELLED'}
        camera_view(context, obj)
        self.report({'INFO'}, f'已添加 {obj.name}，共 {context.scene.frame_end} 帧。按 Ctrl+Z 撤销。')
        return {'FINISHED'}


class XIANLIN_OT_import_frame(bpy.types.Operator, ImportHelper):
    bl_idname = 'xianlin.import_frame'
    bl_label = '导入沙盘机位'
    bl_description = '选取沙盘 JSON，新增出图相机并同步画幅。保留工程光照与时间线'
    bl_options = {'REGISTER', 'UNDO'}
    filename_ext = '.json'
    filter_glob: StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, context):
        try:
            shot = read_frame(Path(self.filepath))
            obj = import_frame(context.scene, shot)
        except (ValueError, OSError, RecursionError) as err:
            self.report({'ERROR'}, str(err))
            return {'CANCELLED'}
        camera_view(context, obj)
        self.report({'INFO'}, '已添加 ' + obj.name + '。按 Ctrl+Z 撤销。')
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
        ui.operator('xianlin.import_frame', icon='CAMERA_DATA')
        ui.operator('xianlin.import_walk', icon='ACTION')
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
    XIANLIN_OT_import_frame,
    XIANLIN_OT_import_walk,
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
