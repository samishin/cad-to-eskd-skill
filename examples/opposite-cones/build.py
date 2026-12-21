"""Author fixture: two conical passages with the shoulder on opposite sides."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from opposite_cones_geometry import ID, FEATURES, SIZE, audit_shape
import FreeCAD,Part
V=FreeCAD.Vector
def body(mode='original'):
    s=Part.makeBox(*SIZE)
    for f in FEATURES:
        x,y=f['x'],f['y'];top=f['face']=='верх'
        if mode=='reverse':top=not top
        sign=-1 if top else 1
        face=12 if top else 0
        z=face+sign*f['seat']
        axis=V(0,0,sign)
        d=f['d']+(.2 if mode=='edge' and f['id']=='1' else 0)
        s=s.cut(Part.makeCylinder(2,14,V(x,y,-1)))
        s=s.cut(Part.makeCylinder(6,f['seat']+1,V(x,y,face-sign),axis))
        s=s.cut(Part.makeCone(d/2,2,f['length'],V(x,y,z),axis))
    return s.removeSplitter()
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    for m in ['original','reverse','edge']:
        p=out/(m+'.step');body(m).exportStep(str(p))
    p=out/'original.step'
    req=dict(designation=ID,features=FEATURES,size=SIZE,through=4,recess=12,
             material=None,tolerance=None,roughness=None,release=False,
             step_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    (out/'requirements.json').write_text(json.dumps(req,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(audit_shape(p,req),ensure_ascii=False))
