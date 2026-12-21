"""Dimensional evidence for the opposite-face shouldered cone fixture."""
import argparse, hashlib, json, math, sys
from pathlib import Path
ID='СПУРВ.0052'
FEATURES=[dict(id='1',x=22,y=27,face='верх',d=9,seat=2,length=3),
          dict(id='2',x=58,y=27,face='низ',d=10,seat=3,length=4)]
SIZE=[80,54,12]
def validate(req,path=None):
    if (req.get('designation'),req.get('features'),req.get('size'),req.get('through'),req.get('recess'))!=(ID,FEATURES,SIZE,4,12):
        raise ValueError('CONE_PASSPORT')
    if req.get('release') is not False or any(req.get(k) is not None for k in ('material','tolerance','roughness')):
        raise ValueError('CONE_RELEASE')
    if path and req['step_sha256']!=hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError('CONE_REVISION')

def audit_shape(path,req,check_hash=True):
    import FreeCAD,Part
    validate(req,path if check_hash else None)
    s=Part.read(str(path))
    if not s.isValid() or len(s.Solids)!=1:raise ValueError('CONE_BODY')
    bbox=s.optimalBoundingBox(False,False)
    box=(bbox.XMin,bbox.YMin,bbox.ZMin,bbox.XLength,bbox.YLength,bbox.ZLength)
    def near(a,b):return abs(a-b)<0.00005
    if not all(near(a,b) for a,b in zip(box,[0,0,0,*SIZE])):raise ValueError('CONE_SIZE')
    result=[]
    V=FreeCAD.Vector
    for f in FEATURES:
        x,y=f['x'],f['y']
        top=f['face']=='верх'
        face,sign=(12,-1) if top else (0,1)
        z=face+sign*f['seat']
        end=z+sign*f['length']
        found=[]
        for edge in s.Edges:
            c=edge.Curve
            if not isinstance(c,Part.Circle) or not all(near(a,b) for a,b in [
                (c.Center.x,x),(c.Center.y,y),(c.Center.z,z),(2*c.Radius,f['d']),(abs(c.Axis.z),1),
                (edge.LastParameter-edge.FirstParameter,2*math.pi)]):continue
            adj=[q.Surface for q in s.Faces if any(w.isSame(edge) for w in q.Edges)]
            if sorted(type(q).__name__ for q in adj)==['Cone','Plane']:found.append(edge)
        if len(found)!=1:raise ValueError('CONE_ADDRESS_'+f['id'])
        probes=[(face+(z-face)/2,12),((z+end)/2,(f['d']+4)/2),((end+(0 if top else 12))/2,4)]
        for p,d in probes:
            p0=Part.makePlane(100,70,V(-10,-8,p))
            measured={round(2*e.Curve.Radius,5) for e in s.section(p0).Edges if isinstance(e.Curve,Part.Circle) and near(e.Curve.Center.x,x) and near(e.Curve.Center.y,y)}
            if measured!={d}:raise ValueError('CONE_SECTION_'+f['id'])
        result.append(dict(f,shoulder_z=z,cone_end_z=end,probes=probes))
    return dict(features=result,volume=round(s.Volume,8),bbox=[round(q,7) for q in box])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('step',type=Path);p.add_argument('req',type=Path);p.add_argument('--freecad-lib',required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib)
    print(json.dumps(audit_shape(a.step,json.loads(a.req.read_text())),ensure_ascii=False))
