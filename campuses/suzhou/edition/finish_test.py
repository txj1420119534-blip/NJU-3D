"""Check the material presets on glTF, a saved .blend, and the N8 palette."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from installed import check,read
from finishes import PANES,BACK,opacity,editable,static


def validate(mat,key):
    check(mat.name=='suzhou_mat_'+key+'_01' and mat.use_nodes,'mat '+key)
    nodes=mat.node_tree.nodes
    mix,=[n for n in nodes if n.type=='MIX_SHADER']
    factor=mix.inputs[0].links[0].from_node
    inner=factor.inputs[0].links[0].from_node
    body=mix.inputs[1].links[0].from_node
    trans=mix.inputs[2].links[0].from_node
    a,b=[factor.inputs[i].default_value for i in (1,2)]
    v,w=PANES[key]
    check(factor.operation=='MULTIPLY_ADD' and inner.operation=='MAXIMUM' and
          set(x.links[0].from_socket.name for x in [inner.inputs[0],inner.inputs[1]])==
          {'Backfacing','Is Shadow Ray'} and trans.type=='BSDF_TRANSPARENT' and
          body.type=='BSDF_PRINCIPLED' and abs(a+b-BACK)<1.e-6 and abs((a+b)*b-v)<1.e-6 and
          abs(trans.inputs['Color'].default_value[1]-1.)<1.e-6 and
          abs(body.inputs['Metallic'].default_value-w)<1.e-6 and
          abs(mat['estimated_transmission_two_faces']-v)<1.e-6,'network '+key)


def check_static(palette):
    import glb
    def extract():
        data=glb.Container(palette,None,with_textures=False)
        for i in range(len(palette)):
            check(data.material(i)==data.material(i)==i,'material index')
        return data.g['materials']
    base=extract()
    with static(glb):
        revised=extract()
        changes={palette[i][0] for i,p in enumerate(revised) if p!=base[i]}
        check(changes==set(PANES),'only revised glazing')
        for i,row in enumerate(palette):
            key=row[0]
            if key not in PANES:continue
            values=revised[i]['pbrMetallicRoughness']
            check(values['baseColorFactor'][3]==opacity(key) and
                  values['metallicFactor']==PANES[key][1] and
                  abs((1.-opacity(key))**2-PANES[key][0])<1.e-7,key)
    check(extract()==base,'restore GLB palette')
    print('GLB',len(base),'changed',len(changes),flush=True)


def check_blender(palette,scratch):
    import geometry
    import blender
    import bpy
    check(bpy.app.version[:3]==(4,5,16),'Blender version')
    old=geometry.NAMES,geometry.COLOR,geometry.MATS,blender.shade
    with editable(blender,palette):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for row in palette:
            key=row[0]
            if key not in PANES:continue
            mat=blender.shade(row)
            mat.use_fake_user=True
            validate(mat,key)
        with TemporaryDirectory(dir=scratch,prefix='sz-lights-') as td:
            path=str(Path(td)/'plate.blend')
            check('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=path,compress=True),'save')
            bpy.ops.wm.read_factory_settings(use_empty=True)
            check('FINISHED' in bpy.ops.wm.open_mainfile(filepath=path,load_ui=False,
                                                        use_scripts=False),'reopen')
            for key in PANES:validate(bpy.data.materials['suzhou_mat_'+key+'_01'],key)
    check(all(a is b for a,b in zip(old,(geometry.NAMES,geometry.COLOR,geometry.MATS,
                                         blender.shade),strict=True)),'N8 palette restored')
    print('Blender',len(palette),'changed',len(PANES),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','delta'):cli.add_argument(k,type=Path)
    cli.add_argument('--blender',type=Path,metavar='SCRATCH')
    args=cli.parse_args()
    palette=read(args.site/'campus.json')['materials']+read(args.delta/'campus.json')['append']
    if args.blender:check_blender(palette,args.blender)
    else:check_static(palette)
