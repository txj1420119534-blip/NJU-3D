"""Build the Xianlin sports, classroom and residence landmark library."""
from pathlib import Path
import json
import sys
import time

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import Kit, Batch, uv0
from lettering import contour_mesh
import courts
import sports
import administration
import residences
import departments
import conference


def build(data, dest, keys, *, detailed=False, gym_survey=False, classroom=False,
          conference_survey=False, dorm_survey=False):
    if gym_survey and not detailed:
        raise ValueError("--gym-survey requires --film")
    if classroom:
        if not detailed:
            raise ValueError("--classroom requires --film")
        sys.path.insert(0, str(HERE.parent / 'teaching'))
        import lecture_halls
    if conference_survey:
        if not detailed:
            raise ValueError("--conference requires --film")
        sys.path.insert(0, str(HERE.parent / 'east' / 'museum'))
        import xingyun
    if dorm_survey:
        if not detailed:
            raise ValueError("--dorm-survey requires --film")
        import dorm_north
    if dest.exists():
        raise FileExistsError(dest)
    started = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Xianlin 01 | Courts and sport'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    scene['attribution'] = data['index']['attribution']
    scene['source_sha256'] = data['index']['source_sha256']
    kit = Kit(data)
    if detailed:
        import film
        kit.film = film
        scene['xl_edition'] = 'Film 02'
    for info in data['index']['groups']:
        key = info['key']
        if keys and key not in keys:
            continue
        rows = [data['buildings'][i] for i in info['ids']]
        g = kit.begin(info)
        if key == 'conference':
            if conference_survey:
                xingyun.build(g, rows)
                scene['xl_conference'] = 'Survey 01'
            else:
                conference.complex_building(g, rows)
            g.emit(key)
        elif key == 'res26_27' and dorm_survey:
            dorm_north.build(g, rows)
            scene['xl_dorm_north'] = 'Survey 01'
        elif key == 'gym':
            sports.gym(g, rows, surveyed=gym_survey)
            if gym_survey:
                scene["xl_gym"] = "Survey 01"
            g.emit(key)
        elif key in ('weihua', 'track2'):
            sports.stands(g, info)
            g.emit(key)
        elif key in ('sports2', 'pool'):
            (sports.swimming_pool if key == 'pool' else sports.second_hall)(g, rows[0])
            g.emit(key)
        else:
            for j, row in enumerate(rows):
                g = Batch(kit)
                if key in departments.WEST:
                    departments.university(g, row, key)
                elif key == 'changzhou':
                    departments.changzhou(g, row)
                elif key.startswith('res'):
                    if j == 0:
                        residences.residence(g, row, key)
                    else:
                        residences.connector(g, row, int(key[-2:]), rows[0])
                elif key == 'admin' and j == 0:
                    administration.north(g, row)
                elif key == 'office':
                    administration.office(g, row)
                elif key.startswith('dining'):
                    residences.dining(g, row, key)
                elif key.startswith('teach'):
                    if classroom:
                        lecture_halls.build(g, row, j, info)
                        scene['xl_classroom'] = 'Study 01'
                    elif j == 0:
                        courts.teach(g, row, j, key == 'teach1')
                    else:
                        courts.local_block(g, row, 'court', j)
                else:
                    courts.local_block(g, row, key, j)
                ob = g.emit(row['id'])
                ob['osm_id'] = row['id']
        print(key, len(kit.collection.objects), round(time.monotonic()-started, 2), flush=True)
    for ob in scene.objects:
        if 'label' in ob:
            contour_mesh(ob.data, uv0)
    if kit.font:
        bpy.data.fonts.remove(kit.font)
    bpy.context.view_layer.update()
    meshes = {ob.data for ob in scene.objects}
    report = dict(unique_triangles=sum(len(m.loop_triangles) for m in meshes), objects=len(scene.objects),
                  expanded_triangles=sum(len(ob.data.loop_triangles) for ob in scene.objects),
                  materials=len(kit.materials), meshes=len(meshes))
    print(report, flush=True)
    if report['unique_triangles'] > 3000000:
        raise ValueError('Review geometry budget')
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()), compress=True)
    print('Built', time.monotonic()-started, flush=True)


if __name__ == '__main__':
    src, name, *subset = sys.argv[1:]
    detailed = '--film' in subset
    if detailed:
        subset.remove('--film')
    gym_survey = '--gym-survey' in subset
    if gym_survey:
        subset.remove('--gym-survey')
    classroom = '--classroom' in subset
    if classroom:
        subset.remove('--classroom')
    conference_survey = '--conference' in subset
    if conference_survey:
        subset.remove('--conference')
    dorm_survey = '--dorm-survey' in subset
    if dorm_survey:
        subset.remove('--dorm-survey')
    build(json.loads(Path(src).read_text()), Path(name), subset,
          detailed=detailed, gym_survey=gym_survey, classroom=classroom, dorm_survey=dorm_survey,
          conference_survey=conference_survey)
