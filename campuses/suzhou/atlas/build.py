"""Stage a checked offline Suzhou atlas, keeping every source file intact."""
from pathlib import Path
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from records import BASE, digest, index_data, read, require

GH='https://github.com/txj1420119534-blip/NJU-3D'
SCOPE='campuses/suzhou'


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def relpath(relative):
    path=Path(relative)
    if ('..' in path.parts or path.is_absolute() or str(path)!=relative or
            not re.fullmatch(r'[A-Za-z0-9_./-]+',relative)):
        raise ValueError(relative)
    return path


class Files:
    def __init__(self,directory,preview,full,archive_input=False):
        require(not archive_input or not(preview or full),'ZIP input is restricted to the visitor edition')
        self.directory=directory
        self.preview=preview
        self.full=full
        self.archive_input=archive_input
        self.items={}
        self.directory.mkdir(parents=True,exist_ok=False)

    def destination(self,name):
        p=self.directory/relpath(name)
        if name in self.items or p.exists() or p.is_symlink():raise FileExistsError(p)
        p.parent.mkdir(parents=True,exist_ok=True)
        return p

    def take(self,name,expected=None):
        p=self.directory/relpath(name)
        if name in self.items or p.is_symlink() or not p.is_file() or not p.stat().st_size:
            raise ValueError(name)
        sha=digest(p)
        if expected is not None:require(sha==expected,(name,sha,expected))
        self.items[name]=dict(sha256=sha,bytes=p.stat().st_size)
        return name

    def add(self,src,name,expected=None):
        if src.is_symlink() or not src.is_file():raise ValueError(src)
        dst=self.destination(name)
        # Real copies for delivery. Only the internal layout or ZIP staging
        # tree can reference rendered media. Never link an editable project.
        generated=(self.archive_input and not src.resolve().is_relative_to(BASE) and
                   src.suffix.lower() in {'.mp4','.jpg','.png','.html','.webp'})
        if self.preview or generated:
            try:os.link(src,dst)
            except OSError:shutil.copyfile(src,dst)
        else:
            with src.open('rb') as source,dst.open('xb') as target:
                shutil.copyfileobj(source,target,1024*1024)
        return self.take(name,expected)

    def glb_member(self,pack,key,record):
        # No extractall and no archive-supplied destination. Stream to the
        # independent editable copy, then compare with the importer receipt.
        require(self.full and not self.preview and not self.archive_input and
                re.fullmatch(r'(?:Suzhou|suzhou_[a-z0-9_]+)\.glb',key),'GLB entry')
        item=pack.getinfo(key)
        require(item.file_size==record['bytes']>12 and not item.is_dir() and
                (item.external_attr>>16)&0o170000 in (0,0o100000),'GLB file type or length')
        name='GLB/'+key
        dest=self.destination(name)
        with pack.open(item) as source,dest.open('xb') as target:
            head=source.read(12)
            require(head[:8]==b'glTF\x02\0\0\0' and
                    int.from_bytes(head[8:12],'little')==item.file_size,'glTF 2 header')
            target.write(head)
            shutil.copyfileobj(source,target,1024*1024)
        require(dest.stat().st_size==item.file_size,'GLB short copy')
        return self.take(name,record['sha256'])

    def write(self,name,body):
        with self.destination(name).open('x',encoding='utf8',newline='\n') as f:f.write(body)
        return self.take(name)

    def link(self,key,label,download=False):
        b=self.items[key]['bytes']
        return dict(label=label,file=key,download=download,
                    size=(f'{b/2**20:.1f} MiB' if b>=1048576 else f'{max(1,round(b/1024))} KiB'))

    def finish(self):
        names=sorted(self.items)
        self.write('SHA256SUMS',''.join(self.items[k]['sha256']+'  '+k+'\n' for k in names))
        print(self.directory,len(self.items),'files',sum(i['bytes'] for i in self.items.values()),
              'bytes',self.items['SHA256SUMS']['sha256'],flush=True)


def short_cut(root,files,data,count):
    """Private typography/seek test using an already verified prefix only."""
    require(0<count<=len(data['chapters']),'sample length')
    clips=[]
    for i,p in enumerate(data['chapters'][:count],1):
        docs=sorted((root/'film').glob(f"{i:02d}_{p['key']}_??/verified.json"))
        require(len(docs)==1,('verified clip required',p['key']))
        f=docs[0].parent/'shot.mp4'
        meta=read(docs[0])
        require(digest(f)==meta['sha256'] and int(meta['nb_frames'])==p['last']-p['first']+1,f)
        require(re.fullmatch(r'[a-z_0-9]+',f.parent.name),f)
        clips.append(f.parent.name+'/shot.mp4')
    mp4=files.destination('Suzhou.mp4').resolve()
    command=['ffmpeg','-nostdin','-v','error','-n','-f','concat','-safe','0','-protocol_whitelist',
             'file,pipe','-i','pipe:0','-map','0:v:0','-c','copy','-movflags','+faststart',mp4]
    # Absolute file URLs are needed because the concat list is supplied by pipe.
    lines=''.join("file '"+(root/'film'/c).resolve().as_uri()+"'\n" for c in clips)
    subprocess.run(command,input=lines,text=True,check=True)
    files.take('Suzhou.mp4')
    data['chapters']=data['chapters'][:count]


def feature(root,files,data,args):
    source=read(root/'film/source.json')
    require(source['mesh']==data['model'] and source['scene']==data['scene'] and
            [source[k] for k in ('width','height','fps','samples','frames')]==
            [1920,1080,24,4 if data['north'] else 9,6330],
            'movie source')
    if files.preview:
        short_cut(root,files,data,args.sample)
        return
    folder=root/'film'/args.cut
    result=read(folder/'verified.json')
    require(int(result['nb_frames'])==6330 and result['r_frame_rate']=='24/1' and
            abs(float(result['duration'])-263.75)<1e-4 and result['width']==1920 and
            result['height']==1080 and result['pix_fmt']=='yuv420p','film format')
    decoded=read(root/'qa/decoded/decoded.json')
    require(decoded['assembled'] and decoded['total']==6330,'full decode required')
    for meta,shot,seen in zip(data['chapters'],read(folder/'shots.json'),decoded['shots'],strict=True):
        require(meta['key']==seen['shot'] and all(shot[k]==meta[k] for k in meta) and
                seen['frames']==meta['last']-meta['first']+1 and
                seen['first']==meta['first'] and seen['last']==meta['last'],meta)
    files.add(folder/'Suzhou.mp4','Suzhou.mp4',result['sha256'])
    for file,name in [(folder/'verified.json','film'),(root/'film/source.json','render'),
                      (folder/'shots.json','shots'),(root/'qa/decoded/decoded.json','decoded')]:
        files.add(file,'proof/'+name+'.json')


def pictures(root,files,data,site,args):
    # Only imagery authored by the project. Do not copy a reference folder.
    out=[]
    def entry(src,title,section,note,camera=None,thumb=None):
        if camera is not None:require(camera in site['cameras'],camera)
        out.append(dict(src=src,title=title,category=section,note=note,camera=camera,thumb=thumb))
    gallery=args.stills or root/'gallery'
    if not files.preview or (gallery/'index.json').is_file():
        doc=read(gallery/'index.json')
        from gallery import SETS
        engine='Cycles CPU'
        catalogue=SETS
        if data['north']:
            from daylight import ENGINE,groups,batches
            batches(site)
            engine,catalogue=ENGINE,groups()
            require(doc['renderer']==read(root/'film/source.json')['renderer'] and
                    doc['render_source']==digest(BASE/'film/preview.cpp') and
                    doc['frame_source']==digest(BASE/'film/frame.py'),'film and stills differ')
        data['renderer']=engine
        require(doc['scene']==data['scene'] and doc['model']==data['model'] and
                doc['engine']==engine,'gallery')
        if not files.preview:
            require(not doc['preview'] and [im['camera'] for im in doc['items']]==
                    [k for batch in catalogue.values() for k in batch.names()],'missing view')
        for image in doc['items']:
            require(image['pose']==site['cameras'][image['camera']],'wrong camera')
            src=files.add(gallery/relpath(image['file']),'views/'+image['file'],image['sha256'])
            small=files.add(gallery/relpath(image['thumb']),'views/'+image['thumb'],image['thumb_sha256'])
            entry(src,image['title'],image['category'],image['note'],image.get('camera'),small)
        files.add(gallery/'index.json','proof/gallery.json')
        if data['north'] and (not files.preview or
                              ((root/'revisit/index.json').is_file() and not doc['preview'])):
            from pairing import attach
            attach(root/'revisit',gallery,doc,out,files)
        precise=root/'qa/precise'
        default=precise if data['north'] and (precise/'index.json').is_file() else root/'qa/picking'
        measurements(root,args.picks or default,files,data,doc,site)
    entry(data['plan']['src'],'两区与庄里山','整校正射',
          '上方为格网北。每像素对应地面 0.5 m。放大查看道路、两区和山体间的关系。')
    for key,title,note in [
        ('links','连桥与下沉庭院','接管时与第一轮跨层调整的同角度对照。此后还按实景重新核对了连桥。'),
        ('seventeen-turn','十七食堂的扭转曲面','左列为旧体量，右列为修订的双厅、桥下通道和转角立面。'),
        ('polar','山腰路与俯视相机','相同机位，左侧为原先导出的 Blender 方向，右侧为修正后。'),
        ('clearance','座凳旁的去程与回程','右侧为座凳局部平面。绿色表示新测线及其探测带，红点是原线停下的位置。'),
        ('indoor-pass','从座椅走向中庭南端','每行保持楼内纵向位置、视高和朝向。横向位置按路线调整，人物与立柱均未移动。')
    ]:
        name=key+'.jpg'
        entry(files.add(BASE/'evidence'/name,'views/compare-'+name),title,'模型对照',note)
    data['pictures']=out
    data['movie']=dict(src='Suzhou.mp4',poster=out[0]['src'])


def measurements(root,folder,files,data,gallery,site):
    if not (folder/'index.json').is_file() and files.preview:return
    source=read(folder/'index.json')
    require(all(source[q]==gallery[q] for q in ('model','scene','project','blender')),
            'measurements and gallery from different projects')
    project=read(root/'qa/blend_site/checks.json')['items'][0]
    require(project['sha256']==source['project'],'wrong Blender project')
    rows=source['parts']
    require(len(rows)==data['summary']['parts'] and
            sum(v['count'] for v in rows)==data['summary']['instances'],'instance coverage')
    cursor=1
    for row,prototype in zip(rows,site['parts'],strict=True):
        require(row['key']==prototype['key'] and row['count']==prototype['instances']
                and row['first']==cursor,'model and placement index disagree')
        row['asset_id']=prototype['asset_id']
        cursor+=row['count']
    info={}
    planes={}
    for item in gallery['items']:
        key=item['camera']
        require(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',key) and key not in planes,key)
        meta=source['frames'][key]
        require(all(item['capture'][k]==meta[k] for k in ('width','height')) and
                meta['matches']>=50 and meta['surface_gap_m']<.02,key)
        raw=(folder/(key+'.z'))
        require(not raw.is_symlink() and meta['sha256']==digest(raw),key)
        files.add(folder/(key+'.json'),'proof/measures/'+key+'.json',meta['witnesses'])
        # Separate inert elements keep compressed maps out of JSON.parse.
        # Reading file:// directly never requires fetch or a second origin.
        planes[key]=base64.b64encode(raw.read_bytes()).decode('ascii')
        info[key]=meta
    if not files.preview:require(info.keys()==source['frames'].keys(),'incomplete measurement maps')
    files.add(folder/'index.json','proof/measures/index.json')
    data.update(surfaces=rows,measures=info,streams=planes)
    survey=root/'qa/calibration.json'
    if files.preview and not survey.exists():return
    marks=read(survey)
    require(all(marks[k]==source[k] for k in ('project','model','scene')),'survey and renders disagree')
    require((len(marks['cameras']),marks['stats']['observations'])==
            ((16,498) if data['north'] else (10,311)),'photo gates')
    data['calibration']={k:r for k,r in marks['cameras'].items() if k in info}
    if not files.preview:
        from observations import observations
        require(marks['cameras'].keys()<=info.keys(),'missing surveyed images')
        native=root/'qa/relocation.json'
        report=read(native)
        require(all(report[k]==source[k] for k in ('project','model','scene')) and
                report['index']==digest(folder/'index.json') and
                report['calibration']['source']==digest(survey) and
                report['calibration']['maximum_px']<.15 and
                report['audit']['samples']==sum(v['matches'] for v in info.values()) and
                report['audit']['cameras']==len(info) and
                report['audit']['screen_px']['value']<.35 and
                max(report[k] for k in ('before_save_m','readback_m','edited_in_memory_m'))<.002,
                'camera and marker readback')
        files.add(native,'proof/relocation.json')
        files.write('proof/observations.json',encode(observations(root,folder))+'\n')
    files.add(survey,'proof/calibration.json')
    if files.full:files.add(HERE/'relocate.py','Blender/relocate.py')


def mobility(q,files,north):
    folder=q/'access1' if north else q
    if files.preview and not (folder/'mobility.json').is_file():
        return '校样。独立往返和障碍测试未汇编。'
    evidence=read(folder/'mobility.json')
    if north:
        sys.path.append(str(BASE/'web'))
        from walkreport import summarize
        require(summarize(folder)==evidence and
                all(digest(folder/(a+'.json'))==digest(q/(b+'.json')) for a,b in
                    [('walk-full','walk'),('film-walk','reverse'),('figures','people2')]),
                'north mobility sources')
    for name,sha in evidence['reports'].items():
        files.add(folder/(name+'.json'),'proof/'+name+'.json',sha)
    for name in ['mobility','seats/distances']:
        files.add(folder/(name+'.json'),'proof/'+name+'.json')
    for name in (['bearing','site','toe1'] if north else ['bearing','site','residences']):
        files.add(q/(name+'.json'),'proof/'+name+'.json')
    return ('无台阶、步行与障碍测试共 '+format(evidence['walk']['cases'],',')+
                   ' 项，其中 '+format(evidence['walk']['complete'],',')+' 项抵达终点，'+
                   str(evidence['walk']['stopped'])+' 项在障碍处停下。另测四条乘梯往返路线，'
                   '并以两档速度复核八条乘梯行程。'+
                   ('天枢楼、文正楼另测四条同层与三条楼梯行程。' if north else '')+
                   '模型未在 Unity 或 Unreal Engine 实机验证。')


def proof(root,files,data):
    q=root/'qa'
    data['proof']=mobility(q,files,data['north'])
    if not files.preview:
        for name in ['survey','browser','exchange','film']:
            src=q/('final-'+name+'.json')
            report=read(src)
            require(report['scene']==data['scene'] and report['model']==data['model'],
                    ('scene differs',name))
            if name=='browser':
                require(report['transfer']['cases']==24 and report['layout_cases']==38 and
                        len(report['tests'])>=39,'incomplete browser coverage')
                key='v3-transfer' if data['north'] else 'transfer'
                files.add(q/(key+'.json'),'proof/transfer.json',report['inputs'][key])
            if name=='film':
                require(report['movie']['sha256']==files.items['Suzhou.mp4']['sha256'],
                        'different film')
            files.add(src,'proof/final-'+name+'.json')
    # ODbL-derived source tables accompany both editions.
    for name in ['roads.json','city.json','tram.json','flanks.json','places.csv']:
        files.add(BASE/'survey'/name,'source/'+name)
    files.add(BASE/'survey/NOTICE.txt','NOTICE.txt')


def git(*options):
    return subprocess.check_output(['git',*options],cwd=BASE,encoding='utf8').strip()


def source(files):
    root=Path(git('rev-parse','--show-toplevel'))
    rev=git('rev-parse','HEAD')
    require(re.fullmatch(r'[0-9a-f]{40}',rev) and (root/SCOPE).resolve()==BASE,'source tree')
    if not files.preview:
        require(not git('status','--porcelain','--','.'),'commit the selected campus sources first')
    if files.full:
        name='Suzhou-Source.zip'
        out=files.destination(name).resolve()
        subprocess.run(['git','archive','--format=zip','--output',out,rev,'--',SCOPE],cwd=root,check=True)
        with zipfile.ZipFile(out) as z:
            require(z.comment.decode('ascii')==rev and z.testzip() is None,'source archive integrity')
            actual={s for s in z.namelist() if not s.endswith('/')}
            paths={SCOPE+'/'+p for p in git('ls-files','-z').split('\0') if p}
            require(paths==actual and all(s.startswith(SCOPE+'/') for s in actual),'source archive scope')
        files.take(name)
    return rev


def page(data):
    html=(HERE/'index.html').read_text()
    planes=data.pop('streams',{})
    slots={'DATA':encode(data).replace('<','\\u003c'),'STYLE':(HERE/'style.css').read_text(),
           'PLANES':'\n'.join('<script type="application/octet-stream" id="depth-'+k+'">'+v+
                                '</script>' for k,v in planes.items()),
           'APP':'\n'.join(p.read_text() for p in (BASE/'web/path.js',BASE/'web/floorplan.js',
                                                     HERE/'floors.js',HERE/'calibration.js',
                                                     HERE/'measure.js',HERE/'compare.js',HERE/'app.js'))}
    for key,value in slots.items():
        placeholder='@@'+key+'@@'
        require(html.count(placeholder)==1,key)
        html=html.replace(placeholder,value)
    return html


def stage(args):
    root=args.root.resolve()
    html=args.html or root/'Suzhou.html'
    require(not args.preview or not args.full,'a layout check cannot be a full package')
    files=Files(args.out,args.preview,args.full,args.archive_input)
    data,site=index_data(root,html,files)
    files.add(html,'Suzhou.html')
    feature(root,files,data,args)
    pictures(root,files,data,site,args)
    proof(root,files,data)
    if not files.preview:
        report=read(root/'qa/final-browser.json')
        require(report['sha256']==files.items['Suzhou.html']['sha256'],'different browser test build')
    rev=source(files)
    link=GH+'/tree/'+rev+'/'+SCOPE
    data['revision']=rev
    data['sources']=[dict(href=link,label='GitHub 源码 ↗'),
                     dict(href=link+'/survey',label='资料核对 ↗'),
                     dict(href=link+'/notes',label='专题记录 ↗')]
    links=[('Suzhou.html','交互沙盘'),('Suzhou.mp4','摄影路线'),('starts/positions.csv','站位与标点'),
           ('Blender/Suzhou.blend','Blender 整校工程'),('GLB/Suzhou.glb','GLB 整校模型'),
           ('Blender/relocate.py','Blender 取点回读工具'),
           ('proof/relocation.json','Blender 机位与取点复验'),('proof/calibration.json','实景机位与遮挡'),
           ('proof/observations.json','照片分组与两种镜头估计'),
           ('Blender/catalog.json','分栋坐标与组合关系'),('Suzhou-Source.zip','苏州源码和数据'),
           ('proof/mobility.json','步行测试摘要'),('proof/final-exchange.json','资产回读摘要'),
           ('proof/final-survey.json','模型与控制量复核'),('proof/final-browser.json','桌面与触屏仿真'),
           ('proof/final-guide.json','两区逐段与完整行程'),
           ('proof/final-indoor.json','跨层行程与净距'),('proof/final-figures.json','人物与步行距离'),
           ('proof/entrance.json','天枢楼和文正楼七条行程'),
           ('proof/final-film.json','影片逐章复验')]
    data['files']=[files.link(k,title,True) for k,title in links if k in files.items]
    files.write('index.html',page(data))
    versions=dict(revision=rev,source=link,mesh_sha256=data['model'],scene_sha256=data['scene'],
                  edition='preview' if files.preview else 'full' if files.full else 'visit',
                  chapters=data['chapters'],frame=data['frame'],counts=site['summary'],
                  marks=len(data['places']),assets=len(data['assets']),pictures=len(data['pictures']))
    files.write('edition.json',json.dumps(versions,ensure_ascii=False,indent=1)+'\n')
    extra=('天枢楼、文正楼另有四条同层路线、三条楼梯路线。\n'
           '楼梯行程可拖动全程标高图换层。金点标示切换底图处。\n'
           '分段处可回看同一落点，树池、折窗、家具位置含推断。\n') if data['north'] else ''
    renderer='日光图' if data['north'] else 'Cycles 图'
    if any(p.get('earlier') for p in data['pictures']):
        extra+=('“实渲”里点“东门对照”。左边是旧版，右边是现版。拖动白线，或选择“各半”。\n'
                '切到“原大”后可平移画面。点“查看现版”返回该幅日光图，再选“识别与量距”。\n')
    files.write('README.txt',(HERE/'readme.txt').read_text().replace('@@REVISION@@',link)
                .replace('@@ENTRANCE@@',extra).replace('@@STILLS@@',renderer))
    files.finish()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--html',type=Path)
    ap.add_argument('--stills',type=Path)
    ap.add_argument('--picks',type=Path)
    ap.add_argument('--cut',default='cut_01')
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--preview',action='store_true',help='Internal layout check. Partial media only.')
    mode.add_argument('--archive-input',action='store_true',
                      help='Private, read-only staging for package.py. Deliver only its verified ZIP.')
    mode.add_argument('--full',action='store_true',help='Include all Blender and GLB files and sources.')
    ap.add_argument('--sample',type=int,default=2,help='Verified movie chapters in a layout check')
    args=ap.parse_args()
    if not re.fullmatch(r'cut_\d+',args.cut):ap.error('cut_NN required')
    stage(args)
