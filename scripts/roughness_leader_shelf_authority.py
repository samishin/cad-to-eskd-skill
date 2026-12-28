"""Explicit authority for a narrow leader-shelf synthetic fixture, no CAD routing."""
import math,copy,json
from pathlib import Path
from roughness_figure2_authority import validated as direct_validated,require,keys,point,Blocked,EDITION
SCHEMA='spurv_roughness_leader_shelf_v1'
OUTLINE=[(35,125),(90,125),(90,108),(160,108),(160,132),(240,132),(240,150),(35,150)]
def proxy(a,placement='tip'):
    q={k:copy.deepcopy(v) for k,v in a.items() if k not in ('section_hatched','broken_view')};q['schema']='spurv_roughness_figure2_v1'
    q['locals']=[{'surface_id':e['surface_id'],'anchor':list(e['tip'] if placement=='tip' else anchor(e))} for e in a['locals']];return q
def anchor(e):return (e['shelf_start'][0]+4,e['shelf_start'][1])
def bbox_overlap(a,b,margin=0):return a[0]-margin<=b[2] and b[0]-margin<=a[2] and a[1]-margin<=b[3] and b[1]-margin<=a[3]
def segment_bbox(p,q):return (min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1]))
def inter(p,q,a,b):
    def cross(u,v):return u[0]*v[1]-u[1]*v[0]
    r=(q[0]-p[0],q[1]-p[1]);s=(b[0]-a[0],b[1]-a[1]);w=(a[0]-p[0],a[1]-p[1]);d=cross(r,s)
    if abs(d)<1e-10:return bbox_overlap(segment_bbox(p,q),segment_bbox(a,b)) and abs(cross(w,r))<1e-8
    t=cross(w,s)/d;u=cross(w,r)/d;return -1e-8<=t<=1+1e-8 and -1e-8<=u<=1+1e-8

def validated(a):
    keys(a,('schema','edition','source_kind','source_id','manufacturing_release_allowed','paper_mm','contour','surfaces','locals','general','section_hatched','broken_view'))
    require(a['schema']==SCHEMA and a['edition']==EDITION,'unsupported edition/schema')
    require(type(a['section_hatched']) is bool,'section_hatched must be explicit')
    require(a['broken_view'] is False,'broken-view placement §2.5 unsupported by this focused fixture')
    require(isinstance(a['locals'],list),'local placements must be an explicit list')
    for e in a['locals']:
        keys(e,('surface_id','visibility','placement','tip','elbow','shelf_start','shelf_end'))
        require(e['visibility']=='visible','§2.2 hidden contour requires dimension; hidden placement unsupported by this contract')
        require(e['placement']=='leader_shelf','only explicit leader shelf placement is supported')
        for k in ('tip','elbow','shelf_start','shelf_end'):point(e[k])
    # Reuse the older fully validated inventory/parameter/method/general scope at true contour points.
    direct_validated(proxy(a));require([tuple(e['start']) for e in a['contour']]==OUTLINE,'only independently defined synthetic stepped contour supported')
    es={e['surface_id']:(tuple(e['start']),tuple(e['end'])) for e in a['contour']};occupied=[]
    for e in a['locals']:
        t=tuple(e['tip']);b=tuple(e['elbow']);l=tuple(e['shelf_start']);r=tuple(e['shelf_end']);c=anchor(e);sid=e['surface_id']
        require(l[1]==r[1] and r[0]-l[0]==43 and b in (l,r),'leader shelf must be one horizontal 43 mm segment from actual elbow (fixture layout)')
        require(abs(t[0]-b[0])>=8 and t[1]-b[1]>=15,'leader shaft must be genuinely inclined, with exterior clearance')
        require(30<l[0]<r[0]<260 and 55<l[1]<115,'leader shelf outside controlled local region')
        h=3.5;spec=a['surfaces'][sid]['specification'];H=(3.5 if spec['parameter']['mode']=='range' else 2.5)*h
        sign=(c[0]-h/math.sqrt(3)-.2,c[1]-H-.2,c[0]+H/math.sqrt(3)+24+.2,c[1]+.2)
        require(sign[0]>l[0]+.5 and sign[2]<r[0]-.5 and sign[1]>45,'symbol does not fit baseline shelf with clearance')
        require(all(not bbox_overlap(sign,segment_bbox(p,q),.3) for p,q in es.values()),'symbol collides with real contour')
        for other,(p,q) in es.items():
            if other!=sid:require(not inter(b,t,p,q),'leader crosses unrelated surface')
            require(not inter(l,r,p,q),'leader shelf touches unrelated contour')
        # Authorized shaft meets shelf only at endpoint, V only touches horizontal baseline at apex.
        reqbox=(min(l[0],t[0]),min(sign[1],t[1]),max(r[0],t[0]),max(l[1],t[1]))
        require(not any(bbox_overlap(reqbox,q,1) for q in occupied),'annotation corridors overlap; reposition')
        occupied.append(reqbox)
    if a['general']:
        g=a['general'];x,y=g['anchor'];H=5.25*(3.5 if g['specification']['parameter']['mode']=='range' else 2.5)
        require(5<=y-H-5<=10,'general upper shelf must remain 5–10 mm below frame in this fixture (Fig.12)')
        if g['scope']=='all':require(5<=292-(x+H/math.sqrt(3)+36)<=10,'general right shelf must remain 5–10 mm from frame (Fig.12)')
    return a

def read(path):return validated(json.loads(Path(path).read_text()))
