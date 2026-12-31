"""Share the survey glazing estimates across the editable and glTF editions.

These are display approximations. The seven surfaces are modeled as closed
thin solids. The glTF core fallback divides the attenuation over both faces.
The Blender mix distinguishes the outer face from the back and shadow rays.
"""
from contextlib import contextmanager
from math import sqrt
from unittest.mock import patch

# Effective direct transmission near normal incidence. Values approximate
# the green channel of the matching CPU presentation. No measured photometry.
# The second value is a presentation weight for the metallic lobe.
PANES={
    'return_coat':(.072,.61),
    'eave_silver':(.311*.952*.8,.79),
    'eave_recess':(.311*.952*.8,.69),
    'eave_upper':(.311*.952*.69,.76),
    'eave_well':(.311*.952*.66,.57),
    'slot_smoke':(.025,.19),
    'slot_light':(.034,.57),
}
BACK=.912


def opacity(key):
    return round(1.-sqrt(PANES[key][0]),7)


@contextmanager
def static(glb):
    base=glb.Container.material
    def material(self,index):
        result=base(self,index)
        key=self.colors[int(index)][0]
        if key in PANES:
            doc=self.g['materials'][result]
            if doc['alphaMode']!='BLEND' or not doc['doubleSided']:raise ValueError(key)
            values=doc['pbrMetallicRoughness']
            values['baseColorFactor'][3]=opacity(key)
            values['metallicFactor']=PANES[key][1]
            doc['extras']['estimated_transmission_two_faces']=PANES[key][0]
        return result
    with patch.object(glb.Container,'material',material):yield


def custom_shade(default,params):
    key,color,rough,kind=params
    if key not in PANES:return default(params)
    if kind!='clear':raise ValueError(key)
    # Reuse the model's silver-pane network, with a different front
    # transmission per finish. The dark, external teaching windows are not
    # the clear overhead skylights or the interior balustrades.
    mat=default(('veilglass',color,rough,kind))
    mat.name='suzhou_mat_'+key+'_01'
    nodes=mat.node_tree.nodes
    mix,=[n for n in nodes if n.type=='MIX_SHADER']
    factor=mix.inputs[0].links[0].from_node
    if factor.operation!='MULTIPLY_ADD':raise ValueError(key)
    transmission,metal=PANES[key]
    front=transmission/BACK
    factor.inputs[1].default_value=BACK-front
    factor.inputs[2].default_value=front
    body=nodes.get('Principled BSDF')
    body.inputs['Metallic'].default_value=metal
    body.inputs['Coat Weight'].default_value=.08 if key=='slot_smoke' else .47
    glass,=[n for n in nodes if n.type=='BSDF_TRANSPARENT']
    glass.inputs['Color'].default_value=(.95,1.,.993,1.)
    mat['estimated_transmission_two_faces']=transmission
    return mat


@contextmanager
def editable(blender,palette):
    import geometry
    # The original compiler computes smooth normals from the global list.
    # Extend it in this process only, without writing into the baseline.
    table={k:(c,r,t) for k,c,r,t in palette}
    if (list(table)[:len(geometry.NAMES)]!=geometry.NAMES or
            any(tuple(table[k])!=tuple(v) for k,v in geometry.MATS.items()) or
            len(table)!=289 or not PANES.keys()<=table.keys()):
        raise ValueError('palette order')
    default=blender.shade
    with (patch.object(geometry,'MATS',table),patch.object(geometry,'NAMES',list(table)),
          patch.object(geometry,'COLOR',{k:i for i,k in enumerate(table)}),
          patch.object(blender,'shade',lambda params:custom_shade(default,params))):
        yield
