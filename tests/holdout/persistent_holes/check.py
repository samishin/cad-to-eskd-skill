#!/usr/bin/env python3
"""Synthetic FreeCAD STEP + external manifest: logical hole and revision identity.
Not an AP242 PID reader, vendor interoperability certification or production gate.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
from uuid import UUID, uuid5

sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else '/usr/lib/freecad/lib')
import FreeCAD as App
import Part

V=App.Vector
EPS=1e-6
TAU=2*math.pi
NS=UUID('70261b05-fc2a-4716-981c-e03594893457')
ROLES=('wall','lower','upper')
PRODUCT=str(uuid5(NS,'fixture-product'))


def require(ok,message):
    if not ok:
        raise ValueError(message)


def near(a,b,epsilon=EPS):
    return abs(a-b)<=epsilon


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shape_valid(s):
    require(s.isValid() and len(s.Solids)==1 and not s.check(True),'invalid BRep')


def coverage(elements,x,y,r,z):
    # Supplement the analytical area/arc-length and full-span checks with
    # interior samples around the circle. Not proof for arbitrary NURBS.
    for i in range(72):
        a=(i+.371)*TAU/72
        p=Part.Vertex(V(x+r*math.cos(a),y+r*math.sin(a),z))
        require(sum(e.distToShape(p)[0]<EPS for e in elements)==1,'incomplete or overlapping circular coverage')


def census(s):
    shape_valid(s)
    box=s.BoundBox
    require(all(near(x,y) for x,y in zip((box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax),(0,0,0,60,40,12))), 'unsupported fixture envelope')
    groups={}
    for i,f in enumerate(s.Faces,1):
        c=f.Surface
        require(isinstance(c,(Part.Plane,Part.Cylinder)), 'unsupported surface type')
        if not isinstance(c,Part.Cylinder):
            continue
        require(f.Orientation=='Reversed' and near(abs(c.Axis.z),1),'unsupported cylinder')
        require(near(f.BoundBox.ZMin,0) and near(f.BoundBox.ZMax,12),'unsupported partial axial span')
        k=tuple(round(n,6) for n in (c.Center.x,c.Center.y,c.Radius))
        groups.setdefault(k,[]).append((i,f))
    result=[]
    for (x,y,r),items in sorted(groups.items()):
        require(near(r,4),'unexpected diameter')
        faces=[f for _,f in items]
        require(near(sum(f.Area for f in faces),TAU*r*12),'wrong wall area')
        coverage(faces,x,y,r,6)
        roles={'wall':[i for i,_ in items],'lower':[],'upper':[]}
        edge_groups={role:[] for role in ('lower','upper')}
        all_edges=s.Edges
        for f in faces:
            for e in f.Edges:
                c=e.Curve
                if not isinstance(c,Part.Circle):
                    # seam lines are not logical mouth edges
                    continue
                require(near(c.Center.x,x) and near(c.Center.y,y) and near(c.Radius,r) and near(abs(c.Axis.z),1),'wrong mouth circle')
                role='lower' if near(c.Center.z,0) else 'upper' if near(c.Center.z,12) else None
                require(role is not None,'wrong mouth plane')
                idx=[i for i,a in enumerate(all_edges,1) if a.isSame(e)]
                require(len(idx)==1,'missing or ambiguous edge address')
                if idx[0] not in roles[role]:
                    roles[role].append(idx[0]);edge_groups[role].append(e)
        for role,z in (('lower',0),('upper',12)):
            e=edge_groups[role]
            require(near(sum(q.Length for q in e),TAU*r),'wrong mouth arc sum')
            coverage(e,x,y,r,z)
            roles[role].sort()
        require(all(not s.isInside(V(x,y,z),EPS,True) for z in (0.1,6,11.9)),'axis not through void')
        result.append({'nominal':[x,y,2*r,0,12],'targets':roles})
    return result


def make(centres,split=False,chamfer=False):
    s=Part.makeBox(60,40,12)
    for x,y in centres:
        if split:
            h=Part.makeCylinder(4,12,V(x,y,0),V(0,0,1),180)
            g=h.copy();g.rotate(V(x,y,0),V(0,0,1),180)
            s=s.cut(h).cut(g)
        else:
            s=s.cut(Part.makeCylinder(4,12,V(x,y,0)))
    if chamfer:
        x,y=centres[0]
        s=s.cut(Part.makeCone(4,5,1,V(x,y,11),V(0,0,1)))
    shape_valid(s)
    return s


def ids(name):
    return {role:str(uuid5(NS,f'{name}/{role}')) for role in ROLES}


def snapshot(path,version,names,centre_map):
    # Fixture author supplies the identity names and associations. They are
    # not inferred from geometric proximity and not read from STEP syntax.
    s=Part.read(str(path))
    logical=census(s)
    require(len(logical)==len(names),'fixture mapping count')
    entries=[]
    for name in names:
        hits=[h for h in logical if h['nominal'][:2]==list(centre_map[name])]
        require(len(hits)==1,'fixture mapping address')
        entries.append({'ids':ids(name),**deepcopy(hits[0])})
    return {'product':PRODUCT,'version':version,'sha256':digest(path),'features':entries}


def identity_map(path,manifest,tombstones=()):
    actual=census(Part.read(str(path)))
    require(manifest['product']==PRODUCT,'product mismatch')
    require(manifest['sha256']==digest(path),'file binding mismatch')
    require(len(manifest['features'])==len(actual),'feature mapping incomplete')
    seen=set(); used=set(); wall_map={}
    for row in manifest['features']:
        require(set(row['ids'])==set(ROLES) and set(row['targets'])==set(ROLES),'role mapping incomplete')
        for role in ROLES:
            u=str(UUID(row['ids'][role]));require(u not in seen and u not in tombstones,'duplicate or retired ID');seen.add(u)
        hits=[i for i,h in enumerate(actual) if h['nominal']==row['nominal'] and h['targets']==row['targets']]
        require(len(hits)==1 and hits[0] not in used,'geometry / target binding mismatch');used.add(hits[0])
        wall_map[row['ids']['wall']]=row['nominal']
    return wall_map


def check(path,manifest,request,tombstones=()):
    # Orthogonal output dimensions: exact explicit identity; address values;
    # document/model revision. Never synthesize a PID from matching geometry.
    try:
        seen=identity_map(path,manifest,tombstones)
    except (ValueError,TypeError,KeyError) as e:
        return {'result':'manual_review','reason':str(e)}
    pid=request['wall']
    identity='bound' if pid in seen else 'missing'
    values='unknown' if pid not in seen else 'match' if seen[pid]==request['nominal'] else 'changed'
    revision='match' if request['version']==manifest['version'] else 'stale'
    return {'result':'selected_check_pass' if identity=='bound' and values=='match' and revision=='match' else 'manual_review',
            'identity':identity,'nominals':values,'revision':revision}


def compare(s,t):
    # Closed-volume consistency: no acceptance by volume alone.
    a,b=s.Volume,t.Volume
    common=s.common(t).Volume; union=s.fuse(t).Volume
    ab=s.cut(t).Volume;ba=t.cut(s).Volume
    require(all(math.isfinite(x) and x>=0 for x in (a,b,common,union,ab,ba)),'boolean invalid')
    require(near(union+common,a+b,1e-5) and near(ab+common,a,1e-5) and near(ba+common,b,1e-5),'boolean not coherent')
    return {'common':common,'union':union,'cut_ab':ab,'cut_ba':ba,'equal_volume':near(a,b,1e-5)}


def main():
    scenarios=[]
    def expect(name,path,manifest,req,expected,tombs=()):
        result=check(path,manifest,req,tombs)
        require(all(result.get(k)==v for k,v in expected.items()),f'{name}: {result}')
        scenarios.append({'scenario':name,**result})
    good={'result':'selected_check_pass','identity':'bound','nominals':'match','revision':'match'}
    review={'result':'manual_review'}
    p0={'A':(15,20),'B':(43,20)};p1={'A':(17,20),'B':(43,20)};p3={'C':(17,20),'B':(43,20)}
    with tempfile.TemporaryDirectory() as d:
        paths={}
        for name,points,split,chamfer in [('full',p0,False,False),('split',p0,True,False),('moved',p1,True,False),('deleted',{'B':(43,20)},False,False),('recreated',p3,False,False),('chamfer',p3,False,True)]:
            path=Path(d)/(name+'.step');make(list(points.values()),split,chamfer).exportStep(str(path));shape_valid(Part.read(str(path)));paths[name]=path
        specs={'full':('R0',p0),'split':('R0',p0),'moved':('R1',p1),'deleted':('R2',{'B':(43,20)}),'recreated':('R3',p3)}
        m={name:snapshot(paths[name],rev,list(pts),pts) for name,(rev,pts) in specs.items()}
        r0={'wall':ids('A')['wall'],'nominal':[15,20,8,0,12],'version':'R0'}
        r1={**r0,'nominal':[17,20,8,0,12],'version':'R1'}
        r3={'wall':ids('C')['wall'],'nominal':[17,20,8,0,12],'version':'R3'}
        expect('one cylinder',paths['full'],m['full'],r0,good)
        expect('two half cylinders',paths['split'],m['split'],r0,good)
        expect('same PID moved; old address and version',paths['moved'],m['moved'],r0,{**review,'identity':'bound','nominals':'changed','revision':'stale'})
        expect('same PID moved; explicitly updated address/version',paths['moved'],m['moved'],r1,good)
        expect('old PID absent after deletion',paths['deleted'],m['deleted'],r1,{**review,'identity':'missing'})
        retired=set(ids('A').values())
        expect('same geometry recreated with new PID; old requirement',paths['recreated'],m['recreated'],r1,{**review,'identity':'missing'},retired)
        expect('new PID + explicitly new requirement',paths['recreated'],m['recreated'],r3,good,retired)
        bad=deepcopy(m['recreated']);bad['features'][0]['ids']=ids('A')
        expect('retired PID reused',paths['recreated'],bad,r3,review,retired)
        bad=deepcopy(m['split']);bad['features'][0]['targets']['wall'].pop()
        expect('one half omitted from wall ID group',paths['split'],bad,r0,review)
        bad=deepcopy(m['split']);roles=bad['features'][0]['targets'];roles['lower'],roles['upper']=roles['upper'],roles['lower']
        expect('lower and upper edge group exchanged',paths['split'],bad,r0,review)
        bad=deepcopy(m['split']);bad['features'][0]['ids'],bad['features'][1]['ids']=bad['features'][1]['ids'],bad['features'][0]['ids']
        expect('identities swapped between equal diameter holes',paths['split'],bad,r0,{**review,'identity':'bound','nominals':'changed'})
        bad=deepcopy(m['split']);bad['features'][1]['ids']['wall']=bad['features'][0]['ids']['wall']
        expect('duplicate PID',paths['split'],bad,r0,review)
        bad=deepcopy(m['split']);bad['product']=str(uuid5(NS,'foreign'))
        expect('same geometry different product',paths['split'],bad,r0,review)
        expect('old manifest with another file',paths['split'],m['full'],r0,review)
        expect('correct address with stale version',paths['moved'],m['moved'],{**r1,'version':'R0'},{**review,'identity':'bound','nominals':'match','revision':'stale'})
        bad=deepcopy(m['recreated']);bad['sha256']=digest(paths['chamfer']);bad['version']='R4'
        expect('unsupported chamfer topology',paths['chamfer'],bad,{**r3,'version':'R4'},review)
        s={name:Part.read(str(path)) for name,path in paths.items()}
        a,b,c=compare(s['full'],s['split']),compare(s['full'],s['moved']),compare(s['moved'],s['recreated'])
        require(near(a['cut_ab'],0) and near(a['cut_ba'],0),'split not same BRep region')
        require(b['equal_volume'] and b['cut_ab']>1 and b['cut_ba']>1,'moved did not change region')
        require(near(c['cut_ab'],0) and near(c['cut_ba'],0),'recreated not same BRep region')
        report={'freecad':App.Version()[:3],'cases':scenarios,'model_stats':{k:{'faces':len(q.Faces),'volume':q.Volume,'logical_holes':len(m[k]['features']) if k in m else None,'group_sizes':[{r:len(f['targets'][r]) for r in ROLES} for f in m[k]['features']] if k in m else None} for k,q in s.items()},'comparisons':{'full_split':a,'full_moved':b,'moved_recreated':c},'actual_ap242_pid_parser':False,'vendor_exports_tested':False,'manufacturing_release_allowed':False}
        print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
