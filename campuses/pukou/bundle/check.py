"""Small round-trip and damaged-input tests. No original assets required."""
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import File,words
import restore as r


def fixture(name=r.NATIVE,payload=b"campus",tail=b""):
    """A two-stream main-only fixture with a cross-file dependency."""
    stream=io.BytesIO()
    docs={n:n.encode() for n in r.ATTACHMENTS}
    def row(group,path,steps):
        return dict(group=group,name=path,size=6,sha256=sha256(b"campus").hexdigest(),steps=steps)
    table={"format":r.VERSION,"files":[row("campus",name,[]),row("interchange",r.GLTF,[["copy",0,6,0]])],
           "reports":{n:sha256(b).hexdigest() for n,b in docs.items()}}
    with ZipFile(stream,"w") as z:
        for n,b in docs.items():z.writestr(n,b)
        z.writestr("data/index.json.xz",lzma.compress(json.dumps(table).encode()))
        z.writestr("data/campus.xz",lzma.compress(payload+tail))
        z.writestr("data/interchange.xz",lzma.compress(bytes(6)))
    stream.seek(0)
    return stream


class Tests(unittest.TestCase):
    def test_columns(self):
        rng=np.random.default_rng(461)
        for word in (1,2,4):
            for cols in (1,2,3):
                for count in (1,2,19,1024):
                    raw=rng.bytes(word*cols*count)
                    result=r.from_words(words(raw,word,cols),word,cols)
                    self.assertEqual(result.tobytes(),raw)

    def test_geometry(self):
        # Horizontal triangles with both signs of zero and repeated normals.
        vertices=np.array([[0.,-0.,1.],[1.,0.,1.],[0.,1.,1.]],dtype="<f4")
        loops=np.tile(np.arange(3,dtype="<u4"),18)
        normal=np.tile(np.array([[-0.,0.,1.],[0.,0.,1.]],dtype="<f4"),(27,1))
        uvs=vertices[loops,:2]
        raw=vertices.tobytes()+loops.tobytes()+uvs.tobytes()+normal.tobytes()
        start=vertices.nbytes+loops.nbytes
        row=File(raw)
        mesh=(0,3,vertices.nbytes,18,None,start)
        row.delta(0,vertices.nbytes,4,3)
        row.delta(vertices.nbytes,loops.nbytes,4,1)
        row.texture(start,uvs.nbytes,mesh)
        row.normals(start+uvs.nbytes,normal.nbytes)
        self.assertEqual([s[0] for s in row.steps],["words","words","texture","palette"])
        self.assertEqual(r.decode(row.out,row.steps),raw)
        ids=np.arange(54,dtype="<u2")
        p,t=r.encode_axes(vertices[loops],uvs)
        glb=ids.tobytes()+p.tobytes()+t.tobytes()
        buf=File(glb)
        buf.primitive(raw,mesh,0,{"INDICES":(0,ids.nbytes,2),"POSITION":(ids.nbytes,p.nbytes,4),
                                  "TEXCOORD_0":(ids.nbytes+p.nbytes,t.nbytes,4)})
        self.assertEqual(buf.steps[0][0],"primitive")
        self.assertEqual(r.decode(buf.out,buf.steps,raw),glb)

    def test_subset(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out"
            result=r.restore(fixture(),root,True)
            self.assertEqual(result["bytes"],12)
            self.assertEqual((root/r.GLTF).read_bytes(),b"campus")
            self.assertFalse((root/"exchange/source").exists())
            with self.assertRaises(FileExistsError):r.restore(fixture(),root,True)

    def test_damaged(self):
        for params,issue in [({"name":"../file"},"Unexpected name"),
                             ({"payload":b"campuX"},"Checksum"),({"payload":b"cam"},"Truncated"),
                             ({"tail":b"x"},"Extra stream")]:
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaisesRegex(ValueError,issue):
                    r.restore(fixture(**params),Path(d)/"out",True)
        with self.assertRaisesRegex(ValueError,"Bad copy"):
            r.decode(bytearray(16),[["copy",0,16,2]],bytes(16))


if __name__=="__main__":unittest.main()
