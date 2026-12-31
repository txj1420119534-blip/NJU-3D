"""Shared finish assignments for Blender and the Xianlin photographic pass.

Material names repeat across linked buildings. Use canonical names with a
known purpose or the exported surface category. Never attach by index alone.
"""

import json
from pathlib import Path
import re

# File order in the optional XLfinish cache. Keep in step with texture.hpp.
SCANS = (
    'rough_linen',
    'brown_leather',
    'black_walnut_veneer_01',
    'granular_concrete',
    'blue_metal_plate',
    'dirty_concrete',
    'plaster_grey_04',
    'rust_coarse_01',
    'red_brick_03',
    'concrete_floor_worn_02',
    'brushed_concrete_2',
    'clean_asphalt',
    'concrete_floor_01',
)
MANIFEST = json.loads(Path(__file__).with_name('swatches.json').read_text(encoding='utf-8'))
if set(MANIFEST) != set(SCANS):
    raise ValueError('Scan register mismatch')
FINISHES = (
    'Keep',
    'Tablet',
    'Gate',
    'Stone',
    'Lime',
    'Plinth',
    'Terracotta',
    'Wood',
    'Lacquer',
    'Fabric',
    'Hide',
    'Paper',
    'Covers',
    'Pane',
    'Glass',
    'Brushed',
    'Gold',
    'Bronze',
    'Ground',
    'Terrazzo',
    'Leaves',
    'Lake',
    'Bitumen',
    'Brickwork',
    'Linoleum',
    'Facade',
    'Louvres',
)
KINDS = 'Matte Leaf Glaze Sheet Pond Gold Bark Masonry Timber Paver Brick Skyline Emitter Alloy Curtain Polished Aggregate Meadow Cloth'.split()


# Twelve samples on the first board and ten on the second.
# The keys are also the CC0 finish groups in the editable scene.
CHIPS = {
    'Wood': ('胡桃木', '5e3725', 0),
    'Lacquer': ('朱漆', '792b26', 0.08),
    'Bronze': ('铸铜', 'bc8546', 0.89),
    'Louvres': ('遮阳翼片', '9aa3a8', 0.82),
    'Gate': ('校门石墙', '777d84', 0),
    'Brickwork': ('砖墙', '905344', 0),
    'Lime': ('灰泥', 'd8cdb4', 0),
    'Terrazzo': ('磨石', '4d575a', 0.08),
    'Covers': ('书衣', '963449', 0),
    'Fabric': ('粗亚麻', '466266', 0),
    'Hide': ('皮面', '763f21', 0),
    'Gold': ('贴金', 'ffd25d', 0.96),
    'Brushed': ('拉丝金属', 'adb7bd', 0.74),
    'Ground': ('石铺地', '868484', 0),
    'Stone': ('细面石', '8b8174', 0),
    'Plinth': ('石基', '737179', 0),
    'Terracotta': ('陶板', '994e3a', 0),
    'Tablet': ('校名石面', '636570', 0),
    'Bitumen': ('柏油', '343436', 0),
    'Paper': ('纸', 'decea7', 0),
    'Linoleum': ('弹性地材', '847256', 0.02),
    'Facade': ('饰面板', '787c82', 0.03),
}


def identity(name):
    label = re.sub(r'\.\d{3}$', '', name.lower())
    for prefix in ('xl_mat_hero_', 'xl_mat_northcourt_', 'xianlin_mat_duxia_', 'xl_mat_', 'xl_arc_'):
        if label.startswith(prefix):
            return label[len(prefix) :].removesuffix('_01')
    return label


def classify(name, kind):
    tag = identity(name)
    if kind in ('Emitter', 'Skyline', 'Meadow', 'Bark'):
        return 'Keep'
    if kind == 'Sheet':
        return 'Pane'
    if kind == 'Glaze':
        return 'Glass'
    if kind == 'Pond':
        return 'Lake'
    if kind == 'Leaf':
        return 'Leaves'
    if kind == 'Aggregate':
        return 'Tablet'
    if tag in {'bronze', 'verdigris', 'brass', 'brass_old', 'course_bronze'}:
        return 'Bronze'
    if tag == 'foil' and name.startswith('xianlin_mat_duxia_'):
        return 'Louvres'
    if kind == 'Gold':
        return 'Gold'
    # In campus scenery 'charcoal' is a plinth. At Du Xia it is the
    # dark metal casing on the entrance barriers. Retain its factory finish.
    if tag == 'charcoal' and name.lower().startswith('xianlin_mat_duxia_'):
        return 'Keep'
    if tag in {'avenue', 'asphalt'}:
        return 'Bitumen'
    if tag in {'gate_wall', 'stone_838384'}:
        return 'Gate'
    if tag in {'tint_452629', 'tint_724340', 'tint_393536', 'lacquer', 'xiang_fin'}:
        return 'Lacquer'
    if tag in {'stone_e3dfd6', 'ivory', 'plaster', 'white', 'foyer_white', 'chalk', 'mineral', 'pan_ash'}:
        return 'Lime'
    if tag in {
        'quay',
        'lip',
        'border',
        'charcoal',
        'flint',
        'cement',
        'concrete',
        'treads',
        'grout',
        'stone_767375',
    }:
        return 'Plinth'
    if tag in {
        'aluminium',
        'anodized',
        'anode',
        'brushed',
        'silver',
        'nickel',
        'steel',
        'transom',
        'joinery',
    }:
        return 'Brushed'
    if name.lower().startswith('xianlin_mat_duxia_'):
        if tag in {'fin', 'profile'}:
            return 'Louvres'
        if tag in {'ashlar', 'slab', 'sill'}:
            return 'Facade'
        if tag in {
            'cover',
            'journal',
            'bound',
            'spines',
            'pine',
            'pine2',
            'madder',
            'rose',
            'wine',
            'cognac',
        }:
            return 'Covers'
        if tag in {'black_hide', 'suede'}:
            return 'Hide'
        if tag in {'flax', 'carpet', 'foliofelt', 'meshchair'}:
            return 'Fabric'
        if tag in {'paper', 'card', 'slip', 'index'}:
            return 'Paper'
    if tag == 'linoleum':
        return 'Linoleum'
    if tag in {
        'class_screen',
        'class_whiteboard',
        'class_blackboard',
        'class_green',
        'screen',
        'graphite',
        'lamp',
        'monitor',
    }:
        return 'Keep'
    if (
        tag
        in {
            'oak',
            'mahogany',
            'ebony',
            'honey',
            'maple',
            'walnut',
            'teak',
            'teak_cool',
            'teak_old',
            'bleached',
            'booth_table',
            'desktop',
            'boards2',
            'boards3',
        }
        or kind == 'Timber'
    ):
        return 'Wood'
    if tag in {'booth_cushion', 'terrace_cloth', 'foyer_lining', 'curtain', 'seat'} or kind in {
        'Cloth',
        'Curtain',
    }:
        return 'Fabric'
    if tag in ('terrace_reed', 'pearwood'):
        return 'Wood'
    if tag in ('class_linen', 'class_cashmere'):
        return 'Fabric'
    if tag in ('pewter', 'battens', 'panel'):
        return 'Brushed'
    if tag in ('xiang_terracotta', 'burgundy'):
        return 'Terracotta'
    if kind == 'Brick':
        if tag in {'course_grout', 'shale', 'terracotta', 'course_reveal'}:
            return 'Terracotta'
        return 'Brickwork'
    if kind == 'Masonry':
        return 'Stone'
    if kind == 'Alloy':
        return 'Keep' if tag.startswith(('paint_', 'rub_')) else 'Brushed'
    if kind == 'Paver' or tag in {'shaw_tile', 'foyer_cement'}:
        return 'Ground'
    if kind == 'Polished':
        return 'Terrazzo'
    if tag in {'tint_8b7258', 'oxide', 'slate'} or tag.startswith('grit_'):
        return 'Terracotta'
    return 'Keep'
