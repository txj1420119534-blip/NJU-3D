"""A local QGIS project for the model and unadjusted map records.

Use the Python linked to QGIS 3.40, with QT_QPA_PLATFORM=offscreen. No
online basemap, project macro, authentication entry or user plugin required.
"""

from pathlib import Path
import argparse
import json
import os
from tempfile import TemporaryDirectory

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from qgis.core import (
    Qgis,
    QgsApplication,
    QgsProject,
    QgsCoordinateReferenceSystem,
    QgsRectangle,
    QgsReferencedRectangle,
    QgsBookmark,
    QgsRasterLayer,
    QgsRasterShader,
    QgsHillshadeRenderer,
    QgsColorRampShader,
    QgsSingleBandPseudoColorRenderer,
    QgsVectorLayer,
    QgsFillSymbol,
    QgsLineSymbol,
    QgsMarkerSymbol,
    QgsProperty,
    QgsSymbolLayer,
    QgsRendererCategory,
    QgsCategorizedSymbolRenderer,
    QgsSingleSymbolRenderer,
    QgsPalLayerSettings,
    QgsVectorLayerSimpleLabeling,
    QgsTextFormat,
    QgsTextBufferSettings,
    QgsMapSettings,
    QgsMapRendererSequentialJob,
)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor, QPainter, QFont, QImage

BASIS = 'EPSG:32650'
PROJECT = 'Xianlin.qgz'
MAP = '© OpenStreetMap contributors • ODbL 1.0'
TITLE = '南京大学仙林校区   /   地形与空间校核'
INK = '#17433d'
VIEWS = [
    ('全校区', (-170, 328, 2260)),
    ('南门与教学区', (27, -290, 575)),
    ('杜厦与藜照湖', (28, 13, 288)),
    ('方肇周体育馆', (-294, -181, 506)),
    ('敬文与西侧生活区', (-366, 28, 590)),
    ('西门与院系', (-647, 393, 562)),
    ('南雍山与天文台', (15, 892, 720)),
]
FEATURES = {
    'panoramas': '全景站号',
    'shot_starts': '镜头起点',
    'shot_paths': '摄影机路径',
    'section_axes': '剖切线 A–F',
    'grid_origin': '底图原点',
    'library_doors': '图书馆门位',
    'placenames': '独立地标与地名',
    'campus_boundary': '校界参考',
    'group_anchors': '建筑组锚点',
    'working_footprints': '建筑平面与替代基座',
    'bridge_axes': '桥与栈道轴线',
    'road_axes': '道路与步行线',
    'water': '水系',
    'stream': '水道线',
    'outdoor': '活动场地、铺装与绿地',
    'tunnel_axes': '隧道轴线',
    'contours': '模型等高线 · 5 m',
    'map_point': '底图点',
    'map_line': '底图线',
    'map_area': '底图面',
}
GROUPS = [
    ('摄影与模型校核', 'panoramas shot_starts shot_paths section_axes grid_origin library_doors'),
    (
        '空间复原',
        'placenames group_anchors campus_boundary working_footprints bridge_axes tunnel_axes road_axes water stream outdoor contours',
    ),
    ('未调整的底图记录', 'map_point map_line map_area'),
]
PALETTE = {
    '重点': '#bd6341',
    '教学': '#7796a8',
    '文体': '#ab8d54',
    '生活': '#a38696',
    '院系': '#96927d',
    '其他': '#b7b3a8',
}


def bounds(origin, view):
    x, y, h = view
    e, n = origin
    return QgsRectangle(e + x - h * 0.395, n + y - h * 0.5, e + x + h * 0.395, n + y + h * 0.5)


def terrain(path, hill):
    layer = QgsRasterLayer(str(path), '坡面明暗' if hill else '地形 · 杜厦底层为 0 m')
    if not layer.isValid() or layer.crs().authid() != BASIS:
        raise ValueError('Terrain not found')
    dp = layer.dataProvider()
    if hill:
        renderer = QgsHillshadeRenderer(dp, 1, 307, 40)
        renderer.setZFactor(2.8)
        renderer.setOpacity(0.27)
        layer.setBlendMode(QPainter.CompositionMode_Multiply)
    else:
        ramp = QgsColorRampShader()
        ramp.setColorRampType(QgsColorRampShader.Interpolated)
        stops = [
            (-11, '#e6e5cc'),
            (-5, '#f6f3dc'),
            (0, '#eaeed5'),
            (7, '#ceddbf'),
            (20, '#aac7a5'),
            (43, '#8cb499'),
            (74, '#588f7f'),
            (108, '#38756c'),
        ]
        ramp.setColorRampItemList(
            [QgsColorRampShader.ColorRampItem(n, QColor(v), f'{n} m') for n, v in stops]
        )
        shader = QgsRasterShader()
        shader.setRasterShaderFunction(ramp)
        renderer = QgsSingleBandPseudoColorRenderer(dp, 1, shader)
        renderer.setClassificationMin(-11)
        renderer.setClassificationMax(108)
    layer.setRenderer(renderer)
    layer.serverProperties().setAttribution('模型地形 · Copernicus WorldDEM-30 · 引用和限制见 NOTICE.txt')
    return layer


def stamp(colour, size=2.1):
    return QgsMarkerSymbol.createSimple(
        dict(name='circle', size=str(size), color=colour, outline_color='#fff9ed', outline_width='0.27')
    )


def track(colour, width=0.25, field=None):
    line = QgsLineSymbol.createSimple(
        dict(line_color=colour, line_width=str(width), capstyle='round', joinstyle='round')
    )
    if field:
        line.setOutputUnit(Qgis.RenderUnit.MapUnits)
        prop = QgsProperty.fromExpression(f'coalesce("{field}",2.5)')
        line.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth, prop)
    return line


def block(fill, border=INK):
    return QgsFillSymbol.createSimple(
        dict(color=fill, outline_color=border, outline_width='0.115', joinstyle='round')
    )


def labels(layer, field, colour=INK, size=8, priority=6, is_line=False):
    ls = QgsPalLayerSettings()
    ls.fieldName = field
    ls.priority = priority
    ls.placement = Qgis.LabelPlacement.Line if is_line else Qgis.LabelPlacement.AroundPoint
    ls.dist = 1.0
    fmt = QgsTextFormat()
    fmt.setFont(QFont('Noto Sans CJK SC'))
    fmt.setSize(size)
    fmt.setColor(QColor(colour))
    edge = QgsTextBufferSettings()
    edge.setEnabled(True)
    edge.setColor(QColor('#fffdf3'))
    edge.setSize(0.54)
    fmt.setBuffer(edge)
    ls.setFormat(fmt)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(ls))
    layer.setLabelsEnabled(True)


def style(layer, key):
    if key == 'working_footprints':
        renderer = QgsCategorizedSymbolRenderer(
            'category', [QgsRendererCategory(k, block(c), k) for k, c in PALETTE.items()]
        )
    elif key == 'outdoor':
        areas = {
            'green': ('绿地', '#96c688'),
            'plaza': ('广场', '#fffbf1'),
            'pitch': ('球场', '#89b58d'),
            'track': ('跑道', '#dd8652'),
            'stadium': ('运动场地', '#cf996d'),
            'parking': ('停车', '#dad2bc'),
            'construction': ('施工区域', '#c8b79e'),
        }
        renderer = QgsCategorizedSymbolRenderer(
            'kind',
            [QgsRendererCategory(k, block(colour, '#9f9a80'), name) for k, (name, colour) in areas.items()],
        )
        layer.setOpacity(0.60)
    elif key == 'contours':
        renderer = QgsCategorizedSymbolRenderer(
            'major',
            [
                QgsRendererCategory(1, track('#497d6b', 0.22), '20 m'),
                QgsRendererCategory(0, track('#729c84', 0.105), '5 m'),
            ],
        )
        layer.setOpacity(0.55)
    else:
        symbol = {
            'panoramas': lambda: stamp('#297db3', 2.7),
            'shot_starts': lambda: stamp('#a72858', 2.4),
            'shot_paths': lambda: track('#b72250', 0.54),
            'grid_origin': lambda: stamp('#000000', 3.1),
            'library_doors': lambda: stamp('#178457', 2.3),
            'placenames': lambda: stamp('#ae4829', 1.36),
            'campus_boundary': lambda: QgsFillSymbol.createSimple(
                dict(style='no', outline_color=INK, outline_width='.38', outline_style='dash')
            ),
            'group_anchors': lambda: stamp('#434339', 0.93),
            'section_axes': lambda: track('#cd4e21', 0.5),
            'bridge_axes': lambda: track('#c39968', 3.0, 'width_m'),
            'road_axes': lambda: track('#fffcf2', 2.0, 'width_m'),
            'stream': lambda: track('#4d9bad', 0.45),
            'tunnel_axes': lambda: QgsLineSymbol.createSimple(
                dict(line_color='#806a63', line_style='dash', line_width='.42')
            ),
            'water': lambda: block('#70b6c4', '#397b8a'),
            'map_point': lambda: stamp('#805465'),
            'map_line': lambda: track('#806657'),
            'map_area': lambda: block('#d8c1a3', '#806657'),
        }[key]()
        renderer = QgsSingleSymbolRenderer(symbol)
    if key == 'placenames':
        labels(layer, 'title', INK, 10.2, 9)
    elif key == 'map_area':
        layer.setOpacity(0.36)
    elif key == 'group_anchors':
        labels(layer, 'label')
    elif key == 'panoramas':
        labels(layer, 'ref', '#1c536f', 9, 9)
    elif key in ('section_axes', 'shot_starts', 'library_doors'):
        labels(layer, 'ref', '#8b2820', 9, 9, key == 'section_axes')
    layer.setRenderer(renderer)


def create(directory, report):
    file = directory / PROJECT
    if file.exists():
        raise FileExistsError(file)
    project = QgsProject.instance()
    project.clear()
    project.setFileName(str(file))
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    project.setTitle(TITLE)
    crs = QgsCoordinateReferenceSystem(BASIS)
    project.setCrs(crs)
    root = project.layerTreeRoot()
    for group, keys in GROUPS:
        folder = root.addGroup(group)
        folder.setExpanded(group == GROUPS[1][0])
        for key in keys.split():
            if key not in report['features']:
                continue
            layer = QgsVectorLayer(
                str(directory / 'Xianlin.gpkg') + '|layername=' + key, FEATURES[key], 'ogr'
            )
            if not layer.isValid() or layer.crs() != crs or layer.featureCount() != report['features'][key]:
                raise ValueError(key)
            layer.setReadOnly(True)
            layer.serverProperties().setAttribution(MAP)
            layer.serverProperties().setAttributionUrl('https://www.openstreetmap.org/copyright')
            layer.setCustomProperty('xianlin/layer', key)
            style(layer, key)
            project.addMapLayer(layer, False)
            node = folder.addLayer(layer)
            node.setItemVisibilityChecked(group == GROUPS[1][0])
            node.setExpanded(False)
    folder = root.addGroup('模型地形')
    for hill in [True, False]:
        layer = terrain(directory / 'Ground.tif', hill)
        project.addMapLayer(layer, False)
        folder.addLayer(layer).setExpanded(False)
    for name, box in VIEWS:
        r = QgsReferencedRectangle(bounds(report['origin'], box), crs)
        if name == VIEWS[0][0]:
            project.viewSettings().setDefaultViewExtent(r)
        b = QgsBookmark()
        b.setName(name)
        b.setExtent(r)
        project.bookmarkManager().addBookmark(b)

    def strip_login(doc):
        root = doc.documentElement()
        for k in ('saveUser', 'saveUserFull', 'saveDateTime'):
            root.removeAttribute(k)

    project.writeProject.connect(strip_login)
    try:
        if not project.write():
            raise OSError(project.error())
    finally:
        project.writeProject.disconnect(strip_login)
    project.clear()


def draw(project, view, out):
    if out.exists():
        raise FileExistsError(out)
    ms = QgsMapSettings()
    ms.setBackgroundColor(QColor('#f8f7eb'))
    ms.setDestinationCrs(project.crs())
    ms.setExtent(view)
    ms.setOutputDpi(144)
    w, h = 1856, 2352
    ms.setOutputSize(QSize(w, h))
    ms.setLayers(project.layerTreeRoot().checkedLayers())
    job = QgsMapRendererSequentialJob(ms)
    job.start()
    job.waitForFinished()
    if job.errors():
        raise ValueError([i.message for i in job.errors()])
    im = job.renderedImage()
    if im.isNull():
        raise ValueError('Missing QGIS output')
    paper = QImage(w + 112, h + 292, QImage.Format_RGB32)
    paper.fill(QColor('#faf8f1'))
    p = QPainter(paper)

    def text(x, y, c, px, s):
        p.setPen(QColor(c))
        f = QFont('Noto Sans CJK SC')
        f.setPixelSize(px)
        p.setFont(f)
        p.drawText(x, y, s)

    text(56, 79, INK, 45, TITLE)
    text(1436, 74, INK, 24, 'NJU-3D      /      XIANLIN      ·      01')
    p.drawImage(56, 124, im)
    y = h + 179
    for i, (name, colour) in enumerate([*PALETTE.items(), ('水系', '#70b6c4')]):
        a = 60 + i * 156
        p.fillRect(a, y - 26, 36, 28, QColor(colour))
        text(a + 48, y, INK, 25, name)
    length = 200 if ms.mapUnitsPerPixel() > 0.55 else 50
    px = round(length / ms.mapUnitsPerPixel())
    p.fillRect(w + 52 - px, y - 15, px, 6, QColor(INK))
    text(w + 52 - px - 99, y, INK, 22, str(length) + ' m')
    text(
        56,
        y + 48,
        INK,
        24,
        '格网北 ↑     WGS 84 / UTM 50N     等高距 5 m     杜厦图书馆底层为相对零高     仅供模型研究',
    )
    text(
        56,
        y + 84,
        INK,
        22,
        MAP
        + '    |    Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018    |    NOTICE.txt',
    )
    p.end()
    if not paper.save(str(out)):
        raise OSError(out)


def check(directory, report, preview):
    project = QgsProject.instance()
    if not project.read(str(directory / PROJECT)):
        raise OSError(project.error())
    if project.crs().authid() != BASIS or project.filePathStorage() != Qgis.FilePathType.Relative:
        raise ValueError('Project CRS or paths')
    seen = {}
    for layer in project.mapLayers().values():
        if not layer.isValid() or Path(layer.source().split('|')[0]).resolve().parent != directory:
            raise ValueError('Missing or non-portable layer ' + layer.name())
        if isinstance(layer, QgsVectorLayer):
            seen[layer.customProperty('xianlin/layer')] = layer.featureCount()
    if seen != report['features'] or len(project.mapLayers()) != len(seen) + 2:
        raise ValueError('Layer mismatch')
    if len(project.bookmarkManager().bookmarks()) != len(VIEWS):
        raise ValueError('Missing bookmarks')
    if preview:
        draw(project, project.viewSettings().defaultViewExtent(), preview)
    print(
        Qgis.QGIS_VERSION,
        len(seen),
        'vectors, 2 rasters,',
        sum(seen.values()),
        'records,',
        len(VIEWS),
        'bookmarks',
    )
    project.clear()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--prefix', default='/usr')
    p.add_argument('--preview', type=Path)
    p.add_argument('--check', action='store_true', help='Read a relocated copy without changing it')
    a = p.parse_args()
    location = a.directory.resolve()
    report = json.loads((location / 'check.json').read_text(encoding='utf8'))
    QgsApplication.setPrefixPath(a.prefix, True)
    # Keep our application settings, projects and recent paths out of the
    # interactive user's profile.
    with TemporaryDirectory() as path:
        app = QgsApplication([], False, path)
        app.initQgis()
        try:
            if not a.check:
                create(location, report)
            check(location, report, a.preview)
        finally:
            app.exitQgis()


if __name__ == '__main__':
    main()
