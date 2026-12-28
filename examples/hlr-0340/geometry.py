"""SOURCE-ONLY 0340; not executed against CAD or production qualified."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent
RAW_SHA='ce62c9e3e11d5cb6495c71a70a91afde1f824bd181192b761e70da1741b968e6'
def validate_authority(path=ROOT/'requirements.json'):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
    return json.loads(raw)
def make_model(path,mode=None,authority_path=ROOT/'requirements.json'):
    validate_authority(authority_path)
    import cadquery as cq
    from cadquery import Vector as V
    def cyl(r,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,V(0,0,z0))
    def cone(r0,r1,z0,z1):return cq.Solid.makeCone(r0,r1,z1-z0,V(0,0,z0))
    l=33 if mode=='swapped_shoulders' else 36;r=36 if mode=='swapped_shoulders' else 33
    lz=9 if mode=='left_shoulder_length' else 8;rz=50 if mode=='right_shoulder_length' else 52
    body=(cyl(l,0,1) if mode=='missing_left_chamfer' else cone(l-1,l,0,1)).fuse(cyl(l,1,lz)).fuse(cyl(29,lz,rz)).fuse(cyl(r,rz,62.5)).fuse(cyl(r,62.5,64) if mode=='missing_right_chamfer' else cone(r,r-1.5,62.5,64))
    body=body.cut(cyl(10 if mode!='central_d' else 11,-1,65))
    a=8 if mode=='swap_seat_depths' else 12;b=52 if mode=='swap_seat_depths' else 56
    d1=22 if mode!='left_step_depth' else 23;d2=44 if mode!='right_step_depth' else 43
    body=body.cut(cyl(18 if mode!='left_seat_d' else 18.5,-1,a));body=body.cut(cyl(18 if mode!='right_seat_d' else 18.5,b,65))
    if mode=='one_seat_through':body=body.cut(cyl(18,-1,65))
    if mode!='left_step_missing':body=body.cut(cyl(14,a,d1))
    if mode!='right_step_missing':body=body.cut(cyl(14,d2,b))
    if mode!='missing_relief':
        c,d=(46,49) if mode=='relief_relocated_right' else (18,21) # same-volume wrong address fully within the other intermediate bore
        if mode=='relief_width':d+=.5
        if mode=='relief_shift':c+=.5;d+=.5
        body=body.cut(cyl(16 if mode!='relief_radius' else 16.5,c,d))
    body=body.clean()
    if not body.isValid() or len(body.Solids())!=1:raise ValueError('invalid single civil carrier')
    cq.exporters.export(body,str(path),exportType='STEP')
if __name__=='__main__':make_model(ROOT/'SPURV-0340.step')

def views(s):
    from section_geometry import hlr,cut_projection
    return (hlr(s,(0,-1,0),(0,0,1)),cut_projection(s,1,0,-1,(0,0,1)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(0,0,1),(1,0,0)))
