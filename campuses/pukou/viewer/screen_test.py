"""Exercise small-screen controls on the actual offline guide in Chromium."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke

MEASURE="""()=>{
 const rect=x=>x.getBoundingClientRect(),get=x=>document.querySelector(x);
 const group=['header','#map','#destination','nav','#actions','#credits','#pad'];
 const box={},partial=[],whole=[],overlap=[],outside=[],occluded=[];
 for(const name of group){
   const e=get(name),r=rect(e);
   if(!r.width)continue;
   box[name]=[r.left,r.top,r.width,r.height].map(Math.round);
   if(r.left<0||r.top<0||r.right>innerWidth+.1||r.bottom>innerHeight+.1)outside.push(name);
   for(const k of Object.keys(box)){
     if(name===k)continue;
     const a=rect(get(k));
     if(Math.min(a.right,r.right)-Math.max(a.left,r.left)>1&&
        Math.min(a.bottom,r.bottom)-Math.max(a.top,r.top)>1)overlap.push([k,name]);
   }
 }
 const bar=rect(get('#spots'));
 for(const b of get('#spots').children){
   const r=rect(b);
   if(!r.width||r.right<=bar.left||r.left>=bar.right)continue;
   if(r.left<bar.left-.5||r.right>bar.right+.5)partial.push(b.dataset.id);
   else whole.push(b.dataset.id);
 }
 for(const e of document.querySelectorAll('header button,nav>button,#actions button,#surroundings,#phase,#fold,#all,#pad button')){
   const r=rect(e);if(!r.width)continue;
   if(!e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)))occluded.push(e.id||e.dataset.key);
 }
 return {whole,partial,overlap,outside,occluded,box};
}"""


def check_zoom(page,shot,report):
    """Check both components of a diagonal drag against the projected scale."""
    from math import hypot
    def location(key):
        fields=report["views"][key]["coords"].split()
        return tuple(float(fields[i]) for i in (1,3,5))
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#all").select_option("StarFrontOrtho")
    for _ in range(3):page.locator("#zoomIn").click()
    shot("zoom")
    before=location("zoom")
    sx,sy=page.evaluate("""()=>{
      const c=document.querySelector('#campus'),data=window.testSheets;
      data.elevation='StarFrontOrtho';
      const aspect=c.width/c.height;
      const span=sheetPadding(c,data,aspect)*data.cameras[data.elevation].ortho*.75**3;
      return [span/c.clientWidth,span/(aspect*c.clientHeight)];
    }""")
    page.mouse.move(155,356)
    page.mouse.down()
    page.mouse.move(223,408,steps=5)
    page.mouse.up()
    shot("pan")
    a,b,h=location("pan")
    dx=hypot(a-before[0],b-before[1])
    dz=h-before[2]
    report["pan"]={"observed_m":[dx,dz],"expected_m":[68*sx,52*sy]}
    if a>=before[0] or abs(dx-68*sx)>.15 or abs(dz-52*sy)>.11:
        raise ValueError("Check orthographic drag")


def shortcuts(page,report):
    """Use the actual paging control until the first group returns."""
    first=None
    visited=set()
    pages=[]
    for _ in range(12):
        info=page.evaluate(MEASURE)
        names=info["whole"]
        if info["partial"] or not names:raise ValueError(("Clipped shortcut",info))
        if names==first:break
        if first is None:first=names
        pages.append(names)
        visited.update(names)
        page.locator("#moreSpots").click()
    else:raise ValueError("Did not return to the first group")
    expected=set(page.locator("#spots button").evaluate_all("q=>q.map(b=>b.dataset.id)"))
    if visited!=expected:raise ValueError(("Missing shortcut",expected-visited))
    report["shortcut_groups"]=pages


def check_projection(page):
    # Evaluate the compact set of bounds for every elevation. Use the
    # page's actual projection and controls at this window size.
    return page.evaluate("""()=>{
      const c=document.querySelector('#campus');
      const h=c.clientHeight,w=c.clientWidth,r=c.width/c.height;
      const top=Math.max(document.querySelector('header').getBoundingClientRect().bottom,
                         document.querySelector('#destination').getBoundingClientRect().bottom);
      const floor=document.querySelector('nav').getBoundingClientRect().top;
      const tools=document.querySelector('#actions').getBoundingClientRect();
      const data=window.testSheets;
      let worst=Infinity,where,count=0;
      for(const [id,[l,a,d,t]] of Object.entries(data.sheets)){
       data.elevation=id;
       const k=sheetPadding(c,data,r);
       const m=data.cameras[id].ortho*k,x=w/m,y=h*r/m;
       const gap=Math.min(w/2-l*x,w/2-a*x,h/2-t*y-top,floor-h/2-d*y,
         Math.max(tools.left-w/2-a*x,tools.top-h/2-d*y));
       if(gap<worst){worst=gap;where=id;}
       count++;
      }
      return {worst,where,count};
    }""")


def cases(page,shot,report,*,guide):
    import base64,gzip,json,struct
    from io import BytesIO
    data=guide.read_text().split('<script id="data" type="application/octet-stream">',1)[1]
    with gzip.open(BytesIO(base64.b64decode(data.split('</script>',1)[0]))) as stream:
        meta=json.loads(stream.read(struct.unpack("<I",stream.read(4))[0]))
    page.evaluate("(data)=>{window.testSheets=data;}",{"cameras":meta["cameras"],"sheets":meta["sheets"]})
    all_views=page.locator("#all")
    def check(w,h,key):
        page.set_viewport_size(dict(width=w,height=h))
        name=f"{key}{w}x{h}"
        shot(name)
        data=page.evaluate(MEASURE)
        if key in ("star","poly","gym","clinic","steps"):
            data["projections"]=check_projection(page)
        report["views"][name].update(data)
    all_views.select_option("StarFrontOrtho")
    for w,h in ((320,568),(375,812),(390,844),(568,320),(667,375),(844,390),
                (900,641),(960,540),(1200,800)):
        check(w,h,"star")
        if w==375:shortcuts(page,report)
    all_views.select_option("PolySide")
    for w,h in ((837,642),(720,375),(320,568)):check(w,h,"poly")
    for k,v in (("gym","GymEastOrtho"),("clinic","ClinicNOrtho"),("steps","DormNorthOrtho")):
        all_views.select_option(v)
        check(960,540,k)
    check_zoom(page,shot,report)
    all_views.select_option("Stone")
    check(320,568,"gate")
    page.locator("#mode").click()
    for w,h in ((320,568),(390,844),(568,320),(667,375),(844,390)):check(w,h,"walk")
    page.locator("#mode").click()
    all_views.select_option("Platform")
    check(390,844,"works")
    page.locator("#guide").click()
    page.locator("#query").fill("科学会堂")
    shot("search")
    page.keyboard.press("Escape")


def verify(out):
    import json
    views=json.loads((out/"test.json").read_text())["views"]
    for key,view in views.items():
        if "box" not in view:continue
        if not view["whole"] or any(view[k] for k in ("partial","overlap","occluded","outside")):
            raise ValueError(("Controls",key,view))
        if "projections" in view and view["projections"]["worst"]<8.9:
            raise ValueError(("Elevation crop",key,view["projections"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    from functools import partial
    smoke.test(args.file,args.out,"/usr/bin/chromium",extra=partial(cases,guide=args.file))
    verify(args.out)
