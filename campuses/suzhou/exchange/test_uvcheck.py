"""Check the Suzhou exporter graph rules without any campus binaries."""
from copy import deepcopy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import unittest
from zipfile import ZipFile

sys.path.append(str(Path(__file__).resolve().parent))
from uvcheck import inspect,header


class Resources(unittest.TestCase):
    def setUp(self):
        def a(dim):
            return dict(count=3,componentType=5126,type=dim,bufferView=0)
        def prim(i):
            return dict(material=i,attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),
                        indices=3,mode=4)
        first=prim(0)
        second=prim(1)
        second['attributes']['TANGENT']=4
        flat=dict(pbrMetallicRoughness=dict(baseColorFactor=[.5,.4,.1,.6]),alphaMode='BLEND')
        tiled=dict(pbrMetallicRoughness=dict(baseColorFactor=[1.,1.,1.,1.],
                    baseColorTexture=dict(index=0)),normalTexture=dict(index=1))
        self.doc=dict(scene=0,scenes=[dict(nodes=[0])],nodes=[dict(children=[1,2]),
            dict(mesh=0),dict(mesh=0)],meshes=[dict(primitives=[first,second])],
            accessors=[a('VEC3'),a('VEC3'),a('VEC2'),
            dict(count=3,componentType=5123,type='SCALAR',bufferView=1),a('VEC4')],
            materials=[flat,tiled],textures=[dict(source=i,sampler=0) for i in range(2)],
            samplers=[{}],images=[dict(mimeType='image/png',bufferView=i) for i in (2,3)],
            bufferViews=[{} for _ in range(4)],buffers=[dict(byteLength=4)])
        self.entry=dict(name='sample.glb',sha256='test',primitives=2,materials=2,
                        meshes=1,instances=2,maps=2,vertices=6,unique_triangles=2,triangles=4)
        self.pointer='/meshes/0/primitives/0/attributes/TEXCOORD_0'
        info=dict(code='UNUSED_OBJECT',severity=2,pointer=self.pointer)
        self.report=dict(uri='sample.glb',mimeType='model/gltf-binary',
            validatorVersion='2.0.0-dev.3.10',issues=dict(numErrors=0,numWarnings=0,numHints=0,
                        numInfos=1,truncated=False,messages=[info]))

    def run_check(self):
        return inspect(self.doc,self.entry,self.report)

    def test_shared_mesh(self):
        r=self.run_check()
        self.assertEqual((r['uv_untextured'],r['uv_textured'],r['blend_primitives']),(1,1,1))
        self.assertEqual(r['triangles'],4)

    def test_inactive_mesh(self):
        self.doc['meshes'].append(deepcopy(self.doc['meshes'][0]))
        with self.assertRaises(ValueError):self.run_check()

    def test_orphan_image(self):
        self.doc['textures'][1]['source']=0
        with self.assertRaises(ValueError):self.run_check()

    def test_cycle(self):
        self.doc['nodes'][2]['children']=[0]
        with self.assertRaises(ValueError):self.run_check()

    def test_wrong_pointer(self):
        self.report['issues']['messages'][0]['pointer']=self.pointer.replace('primitives/0','primitives/1')
        with self.assertRaises(ValueError):self.run_check()

    def test_missing_notice(self):
        self.report['issues'].update(numInfos=0,messages=[])
        with self.assertRaises(ValueError):self.run_check()

    def test_wrong_uv_set(self):
        self.doc['materials'][1]['normalTexture']['texCoord']=1
        with self.assertRaises(ValueError):self.run_check()

    def test_unblended_alpha(self):
        del self.doc['materials'][0]['alphaMode']
        with self.assertRaises(ValueError):self.run_check()

    def test_truncated(self):
        self.report['issues']['truncated']=True
        with self.assertRaises(ValueError):self.run_check()

    def test_header_and_tail(self):
        raw=json.dumps(self.doc).encode()
        raw+=bytes([32])*(-len(raw)%4)
        glb=(struct.pack('<4sIIII',b'glTF',2,len(raw)+32,len(raw),0x4e4f534a)+raw+
             struct.pack('<II',4,0x004e4942)+b'abcd')
        self.entry.update(sha256=hashlib.sha256(glb).hexdigest(),bytes=len(glb))
        def read(data):
            memory=BytesIO()
            with ZipFile(memory,'w') as z:z.writestr('sample.glb',data)
            with ZipFile(memory) as z:return header(z,self.entry)
        self.assertEqual(read(glb),self.doc)
        with self.assertRaises(ValueError):read(glb[:-1]+b'e')
        with self.assertRaises(ValueError):read(glb[:-1])


if __name__=='__main__':
    unittest.main()
