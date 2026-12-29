"""Bundle the two editable window sets and the original 24 fps camera rows."""
from pathlib import Path
import argparse,hashlib,json,sys,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest

NOTICE="""鼓楼校区第六稿    /    两扇窗

直接以 Blender 4.5 LTS 分别打开 jia.blend 和 wu.blend。工程均自带几何、材质和光照。
文件停在各自镜头的中间帧。按小键盘 0 切换摄影机视角，空格播放，F12 进行 Cycles 渲染。

甲乙楼的 90 帧对应 F2700 至 F2789。木地板上有床和书桌，格窗和纱帘在相邻两面墙上。
戊己庚楼的 78 帧对应 F2790 至 F2867。顺着白色办公隔柜，窗外可见原总装的树冠。
移动轨迹、窗口尺寸及近处树木取自鼓楼第六稿。原点位于所选开间中心线与建筑纵向轴线的交点，
高程取该层地面。场景属性 local_to_ENU 按行存放 3×4 矩阵，把房间坐标转到鼓楼局部坐标。
两个房间只建了镜头需要的开间。请与完整校区分开打开，不要在已有家具上直接叠加。
档案中的竣工时间、图纸年代与两次摄影设定并不相同。布置、窗外远景、灯光和陈设都含推定。
照片和展板内容未收入。屏幕、笔记和图纸为原创的几何线条。

校史资料见南京大学档案馆《筑言·鼓楼》宿舍楼群篇
https://dawww.nju.edu.cn/info/1201/10641.htm
底图和衍生资料 © OpenStreetMap contributors   ODbL 1.0
https://www.openstreetmap.org/copyright
复拍源码见 NJU-3D 的 campuses/gulou/campus6/chamber6.py、roomlens6.py。
"""


def pack(o):
    rows=(o.take/'camera.txt').read_bytes().splitlines(keepends=True)
    track=digest(o.take/'camera.txt')
    entries={'阅读说明.txt':NOTICE.encode('utf8'),'同机位对照.jpg':o.proof.read_bytes()}
    for name,start,count in [('jia',2700,90),('wu',2790,78)]:
        f=o.source/(name+'.blend')
        p=f.with_suffix('.json')
        m=json.loads(p.read_text())
        if (m['sha256']!=digest(f) or m['blend']!=f.name or m['script']!=track
                or max(m['reopened'])>1e-5 or (m['first'],m['frames'])!=(start,count)):
            raise ValueError('Re-open the exact scene')
        entries[f.name]=f.read_bytes()
        entries[p.name]=p.read_bytes()
        entries[name+'-camera.txt']=b''.join(rows[start:start+count])
    keys={n:hashlib.sha256(b).hexdigest() for n,b in entries.items()}
    entries['SHA256SUMS.txt']=''.join(v+'  '+n+'\n' for n,v in keys.items()).encode('utf8')
    with zipfile.ZipFile(o.out,'x',compression=zipfile.ZIP_STORED) as file:
        for n,b in entries.items():
            entry=zipfile.ZipInfo(n,(2026,12,29,0,0,0))
            entry.external_attr=0o100644<<16
            file.writestr(entry,b)
    with zipfile.ZipFile(o.out) as file:
        if file.testzip() or set(file.namelist())!=set(entries) or any(file.read(n)!=b for n,b in entries.items()):
            raise ValueError('Zip changed')
    print(o.out,o.out.stat().st_size,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['take','source','proof','out']:p.add_argument(k,type=Path)
    pack(p.parse_args())
