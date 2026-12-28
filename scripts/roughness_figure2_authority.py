"""Narrow, explicit-authority synthetic roughness fixture contract. Not a CAD/production router."""
from decimal import Decimal
import re,json,math
from pathlib import Path
EDITION='ГОСТ 2.309-73 (изд. 2007, изм. 1–3)'
SCHEMA='spurv_roughness_figure2_v1'
METHODS=('not_set_by_designer','remove_layer_required','no_removal_required')
class Blocked(ValueError):pass
def require(ok,msg):
    if not ok:raise Blocked(msg)
def keys(obj,allowed):
    require(isinstance(obj,dict) and set(obj)==set(allowed),'unexpected or missing authority field: '+str(sorted(set(allowed)-set(obj) if isinstance(obj,dict) else set(allowed))))
def num(v):
    require(isinstance(v,str) and re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?',v) is not None,'parameter value must be an explicit decimal string')
    d=Decimal(v);require(d>0 and len(v)<=9,'parameter value out of fixture text bounds');return d
def specification(v):
    keys(v,('parameter','method','source_id'));require(v['method'] in METHODS,'method not set by evidence; ask designer')
    require(isinstance(v['source_id'],str) and bool(v['source_id'].strip()),'missing parameter/method source')
    p=v['parameter'];require(isinstance(p,dict) and p.get('kind') in ('Ra','Rz'),'unsupported roughness parameter; no conversion')
    mode=p.get('mode')
    if mode in ('max','min'):keys(p,('kind','mode','value'));num(p['value'])
    elif mode=='range':
        keys(p,('kind','mode','upper','lower'));require(num(p['upper'])>num(p['lower']),'coarser upper value must exceed lower')
    else:raise Blocked('unsupported parameter mode; ask designer')
    return v
def point(v):
    require(isinstance(v,list) and len(v)==2 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in v),'invalid physical position')
    return tuple(v)
def validated(a):
    keys(a,('schema','edition','source_kind','source_id','manufacturing_release_allowed','paper_mm','contour','surfaces','locals','general'))
    require(a['schema']==SCHEMA and a['edition']==EDITION,'unsupported edition/scope; 2026 edition needs a separate explicit contract')
    require(a['source_kind']=='synthetic_educational_authority' and isinstance(a['source_id'],str) and a['source_id'].strip(),'missing explicit synthetic authority')
    require(a['manufacturing_release_allowed'] is False,'not a manufacturing release')
    require(a['paper_mm']==[297,210],'only A4 landscape in this fixture')
    contour=a['contour'];require(isinstance(contour,list) and len(contour)>=4,'missing explicit contour')
    edges={}
    for e in contour:
        keys(e,('surface_id','start','end'));sid=e['surface_id'];require(isinstance(sid,str) and sid and sid not in edges,'duplicate/empty surface address')
        p,q=point(e['start']),point(e['end']);require(p!=q and all(22<x<290 and 50<y<160 for x,y in (p,q)),'contour outside fixture bounds')
        require(p[0]==q[0] or p[1]==q[1],'only axis-aligned fixture contours supported')
        edges[sid]=(p,q)
    es=list(edges.values());require(all(es[i][1]==es[(i+1)%len(es)][0] for i in range(len(es))),'fixture outline must be closed and ordered')
    # Single simple rectilinear loop: reject non-adjacent intersections/touches.
    def overlap(a,b,c,d):
        return max(min(a,b),min(c,d))<=min(max(a,b),max(c,d))
    for i,(p,q) in enumerate(es):
        for j,(r,s) in enumerate(es[i+1:],i+1):
            if j in (i+1,) or (i==0 and j==len(es)-1):continue
            if overlap(p[0],q[0],r[0],s[0]) and overlap(p[1],q[1],r[1],s[1]):raise Blocked('self-intersecting fixture contour')
    # In y-down coordinates clockwise outline means interior is right of oriented top edges.
    area=sum(p[0]*q[1]-q[0]*p[1] for p,q in es)/2;require(area>0,'outline orientation not clockwise')
    specs=a['surfaces'];require(isinstance(specs,dict) and set(specs)==set(edges),'surface inventory must exhaust explicit contour')
    for sid,v in specs.items():
        require(isinstance(v,dict),'missing roughness authority')
        if v.get('state')=='specified':keys(v,('state','specification'));specification(v['specification'])
        elif v.get('state')=='unregulated':
            keys(v,('state','reason','source_id'));require(isinstance(v['reason'],str) and v['reason'].strip() and isinstance(v['source_id'],str) and v['source_id'].strip(),'unregulated must be explicit')
        else:raise Blocked('unknown surface roughness: ask designer, never infer')
    local={};local_boxes=[]
    for e in a['locals']:
        keys(e,('surface_id','anchor'));sid=e['surface_id'];require(sid in edges and sid not in local,'local surface not unique/known')
        require(specs[sid]['state']=='specified','cannot label an unknown/unregulated surface')
        x,y=point(e['anchor']);p,q=edges[sid];require(p[1]==q[1]==y and p[0]+5<=x<=q[0]-5,'direct symbol must touch its addressed outward top contour')
        # All local direct signs in this controlled fixture must have white clearance above surface.
        require(x>30 and x<240 and y>=65,'local anchor out of controlled layout')
        h=3.5;H=h*(3.5 if specs[sid]['specification']['parameter']['mode']=='range' else 2.5)
        box=(x-h/math.sqrt(3)-.2,y-H-.2,x+H/math.sqrt(3)+24+.2,y-.25)
        require(22<box[0]<box[2]<290 and 40<box[1]<box[3]<160,'symbol outside controlled clear area')
        for other,(r,s) in edges.items():
            if other==sid:continue
            require(not (overlap(r[0],s[0],box[0],box[2]) and overlap(r[1],s[1],box[1],box[3])),'local symbol would overlap another contour; reposition')
        require(not any(overlap(g[0],g[2],box[0],box[2]) and overlap(g[1],g[3],box[1],box[3]) for g in local_boxes),'local symbols would overlap; reposition')
        local_boxes.append(box);local[sid]=(x,y)
    g=a['general'];specified={s for s,v in specs.items() if v['state']=='specified'}
    if g is None:require(set(local)==specified,'every specified surface needs local or authorized general mark')
    else:
        keys(g,('scope','surface_ids','specification','anchor','bracket_anchor'))
        require(len(specified)==len(specs),'§2.7 general prohibited with any explicitly unregulated surface')
        require(g['scope'] in ('all','remaining'),'general scope must be explicit')
        require(isinstance(g['surface_ids'],list) and len(g['surface_ids'])==len(set(g['surface_ids'])),'duplicate general addresses')
        remaining=specified-set(local);require(set(g['surface_ids'])==remaining and len(remaining)>0,'general scope must exactly cover remaining explicit surfaces')
        specification(g['specification']);require(all(specs[s]['specification']==g['specification'] for s in remaining),'general cannot substitute/convert any parameter or method')
        x,y=point(g['anchor']);require(205<=x<=245 and 20<=y<=40,'general must be in upper-right frame zone')
        if g['scope']=='all':require(not local and g['bracket_anchor'] is None,'all surfaces: no local signs or bracket')
        else:
            require(bool(local),'remaining scope requires explicit local exception')
            bx,by=point(g['bracket_anchor']);require(x+45<=bx<=282 and abs(by-y)<4,'remaining scope requires bare bracket mark in corner')
    return a
def read(path):return validated(json.loads(Path(path).read_text()))
