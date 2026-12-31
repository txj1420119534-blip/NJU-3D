"""Bind selected earlier full-campus renders to the matching gallery files."""
from PIL import Image

from records import BASE,digest,read,require
from revisit import EARLIER

NOTES={
    'Approach78':'从草坪西边沿柱廊向远处看。比较高厅端头的折线、草坪边界和尽端楼翼。',
    'Passage786':'看左侧折窗下缘。桁架和檐廊之间露出的空隙，是核对高厅标高的线索。',
    'Approach792':'近端折窗遮住更多立面。沿玻璃下缘往后看，核对檐角和远侧竖向分格的位置。',
    'PorchF818':'沿柱头看三道砖墙的错位，再对照门口铺地与草坪的交界。',
    'HallA17':'从玻璃颈部往上看折板的高度和节距，再看高厅下方的横向通道。',
    'PondG14':'旧版有一部分前景距镜头不足 0.6 米。比较镜池边缘、校训和折窗。倒影随模型改变。',
    'GardenHole':'仰看树冠与檐口的关系。对照树池上空的开口和高厅底部。',
    'TianshuPass':'向山侧望去，沿两旁红墙核对穿堂开口和远处光线。',
    'TianshuRead':'从桌列之间看向树池，比较阅览空间的采光和通行净宽。家具位置为推定。',
    'GardenDoor':'在阅览室门口观察门洞、红墙与连桥之间的视线。',
    'GardenBridge':'此处旧版构件挡住了镜头，画面中央的交点仅约 0.30 米远。保留遮挡，向左拖动查看现版通道。',
    'TianshuStair':'从梯底看踏面、扶手和楼板开口。可在「跨层」里沿回旋梯走到上层。',
    'TianshuHall':'从桌边向上看桁架、折窗和吊灯。室内陈设与灯位为推定。',
    'PorchDoor':'由草坪走向文正楼，检查砖墙、檐下阴影和门前通廊。',
    'Wenzheng':'沿檐下的柱列看近处墙边和转角，再对照远处开间。',
    'PorchReturn':'从南廊回望天枢楼。比较两栋楼之间的开口与遮挡。',
    'WenzhengHall':'沿内廊对照两侧房间的入口和走道尽端。室内隔断为推定。',
    'PorchOffice':'由二层平台往内廊看。比较楼梯口、栏杆和转身空间。',
    'PorchAbove':'从北翼上方对照屋面转折和檐口。设备平台和屋顶材料仍需现场核实。'
}


def match(key,row,item,projection):
    capture=item['capture']
    require(item['camera']==key and row['file']==item['file']==key+'.jpg' and
            row['after']==item['sha256'] and row['current_rgb24']==capture['rgb24_sha256'] and
            row['pose']==item['pose']==projection['pose'] and
            all(row[k]==capture[k]==projection[k] for k in ('width','height','samples')),
            ('different camera or current image',key))
    depth=row['earlier']
    change=row['change']
    require(depth==projection['earlier'] and
            depth['pixels']==change['pixels']==row['width']*row['height'] and
            0<=depth['close']<depth['covered']<=depth['pixels'] and
            0<depth['nearest_m']<=depth['centre_m'] and
            0<=change['over16']<=change['pixels'] and 0<=change['mean_abs']<=255 and
            0<=change['max_channel']<=255,('pixel records',key))
    if key=='GardenBridge':
        require(.29<depth['centre_m']<.31 and depth['close']>depth['pixels']*.6,
                'revisit obstruction note')
    elif key=='PondG14':
        require(depth['close']>0,'revisit foreground note')
    else:require(depth['close']==0,('unreported foreground',key))


def attach(where,gallery,doc,pictures,files):
    index=where/'index.json'
    rays=where/'sightlines.json'
    data=read(index)
    probe=read(rays)
    require(data['previous']==probe['previous']==dict(**EARLIER,renderer=doc['renderer']) and
            data['current']==probe['current']==dict(mesh=doc['model'],scene=doc['scene'],
                                                   renderer=doc['renderer']) and
            data['engine']==doc['render_source']==digest(BASE/'film/preview.cpp') and
            data['gallery']==digest(gallery/'index.json') and data['threshold']==16 and
            data['preflight']==digest(rays) and
            probe['implementation']==digest(BASE/'atlas/pick.cpp'),'inconsistent comparison')
    require(len(NOTES)==19 and data['items'].keys()==probe['views'].keys()==NOTES.keys(),
            'incomplete comparisons')
    done=set()
    for p,item in zip(pictures,doc['items'],strict=True):
        key=item['camera']
        if key not in NOTES:continue
        row=data['items'][key]
        require(key==p['camera'] and key not in done and p['src']=='views/'+key+'.jpg',key)
        match(key,row,item,probe['views'][key])
        before=where/row['file']
        for src in (before,gallery/item['file']):
            require(not src.is_symlink() and src.is_file(),src)
            with Image.open(src) as photo:
                require(photo.size==(row['width'],row['height']) and photo.format=='JPEG' and
                        photo.mode=='RGB',('different comparison size',src))
                photo.load()
        earlier=files.add(before,'views/earlier/'+row['file'],row['sha256'])
        p['earlier']=dict(src=earlier,note=NOTES[key],**{k:row[k] for k in
                         ('width','height','sha256','after')})
        done.add(key)
    require(done==NOTES.keys(),'comparison missing from gallery')
    files.add(index,'proof/revisit.json')
    files.add(rays,'proof/sightlines.json',data['preflight'])
