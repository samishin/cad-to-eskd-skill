"""SOURCE-ONLY 0334 prototype, not yet exercised against CAD. Explicitly civil nominal educational."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).parent
RAW_SHA='3fe82acff44777a6510b549b3ad32ec5be9d632516e62d0ea744779f37de177c'
def validate_authority(path=ROOT/'requirements.json'):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
    return json.loads(raw)
def make_model(path,mode=None,authority_path=ROOT/'requirements.json'):
    validate_authority(authority_path)
    import cadquery as cq
    from cadquery import Vector as V
    def box(x0,x1,y0,y1,z0=0,z1=14):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
    def cyly(r,ya,yb,x=39,z=7):return cq.Solid.makeCylinder(r,abs(ya-yb),V(x,ya,z),V(0,1 if yb>ya else -1,0))
    ro=33 if mode=='outer' else 32;ri=19 if mode=='bore' else 20
    body=cq.Solid.makeCylinder(ro,14).cut(cq.Solid.makeCylinder(ri,14))
    upper_end=49 if mode=='swap_ears' else 45;lower_end=45 if mode=='swap_ears' else 49
    body=body.fuse(box(22,upper_end,3,17)).fuse(box(22,lower_end,-19,-3))
    if mode!='closed_gap':
        y0,y1=(-3,3) if mode!='shift_gap' else (-2,4)
        body=body.cut(box(0,60,y0,y1,-1,15))
    # Bore axes are physically distinct from the main cylinder axis, and common only after independent verification.
    if mode=='swap_passages':
        body=body.cut(cyly(2.5,3,14)).cut(cyly(3,-20,-2)).cut(cyly(5,-20,-15))
    else:
        body=body.cut(cyly(3,18,6 if mode=='P1_blind' else 2))
        if mode!='missing_counterbore':body=body.cut(cyly(5.5 if mode=='counterbore_d' else 5,18,12 if mode=='counterbore_depth' else 13))
        x=40 if mode=='P2_axis' else 39
        if mode=='P2_from_outer':body=body.cut(cyly(2.5,-20,-8,x))
        elif mode=='P2_through':body=body.cut(cyly(2.5,-2,-20,x))
        elif mode=='P2_cone':
            body=body.cut(cyly(2.5,-2,-12,x)).cut(cq.Solid.makeCone(2.5,0,2,V(x,-12,7),V(0,-1,0)))
        else:body=body.cut(cyly(2.5 if mode!='P2_d' else 3,-2,-13 if mode=='P2_depth' else -14,x))
    body=body.clean()
    if not body.isValid() or len(body.Solids())!=1:raise ValueError('invalid single civil carrier')
    cq.exporters.export(body,str(path),exportType='STEP')
if __name__=='__main__':make_model(ROOT/'SPURV-0334.step')

def views(s):
    from section_geometry import hlr,cut_projection
    return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,1,0),(-1,0,0)),cut_projection(s,0,39,1,(0,1,0)),cut_projection(s,1,15,-1,(1,0,0)),cut_projection(s,1,-8,1,(-1,0,0)))
