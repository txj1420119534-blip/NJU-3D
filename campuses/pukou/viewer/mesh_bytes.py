"""Reversible preprocessing of the offline viewer's indexed geometry.

Each coordinate, palette number and index is an unsigned word. Difference
successive rows modulo the word size. Store equal-significance bytes together
so a normal gzip stream can represent repeated high bytes compactly.
"""
from hashlib import sha256
import numpy as np

NAME="delta-columns-le-v1"


def fields(scene):
    for m in scene["mesh"]:
        yield m["v"],m["nv"],4,2
        yield m["i"],m["ni"]+m.get("nlo",0)+m.get("nwide",0),1,m["word"]


def transform(body,scene,*,decode):
    last=0
    for start,n,cols,size in fields(scene):
        count=n*cols*size
        if size not in (2,4) or n<=0 or start<last or start%size or start+count>len(body):
            raise ValueError(("Invalid or overlapping geometry spans",start,n,cols,size))
        data=np.frombuffer(body,dtype=np.uint8,count=count,offset=start)
        dtype=np.dtype("<u"+str(size))
        if decode:
            words=data.reshape(cols*size,n).T.copy().view(dtype).reshape(n,cols)
            np.cumsum(words,axis=0,dtype=dtype,out=words)
            data[:]=words.view(np.uint8).ravel()
        else:
            words=data.view(dtype).reshape(n,cols)
            delta=np.empty_like(words)
            delta[:1]=words[:1]
            np.subtract(words[1:],words[:-1],out=delta[1:])
            data[:]=delta.view(np.uint8).T.ravel()
        last=start+count


def encode(body,scene):
    scene["meshCodec"]=NAME
    scene["bodySha256"]=sha256(body).hexdigest()
    transform(body,scene,decode=False)


def restore(body,scene):
    if "meshCodec" not in scene:return body
    if scene["meshCodec"]!=NAME:raise ValueError("Unknown mesh encoding")
    result=bytearray(body)
    transform(result,scene,decode=True)
    if sha256(result).hexdigest()!=scene["bodySha256"]:
        raise ValueError("Mesh byte recovery failed")
    return memoryview(result)
