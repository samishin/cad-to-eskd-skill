"""Conservative one-family sketch intake. No OCR, pixel-to-mm conversion or release."""
from pathlib import Path
import json,hashlib,math,re,tempfile
from decimal import Decimal
from PIL import Image
FIELDS=('length','width','thickness','diameter','x','y')
NOTE_FIELDS=('notes','through','datum','edge')
OBS_FIELDS=set(FIELDS+NOTE_FIELDS)
EXPECTED={'family':'rectangular_plate_one_round_hole','units':'mm','top_view':True,'hole_count':1,'hole_termination':'through','hole_axis':'normal_to_plate','origin':'bottom_left_top_view','x_direction':'right','y_direction':'up','edge_geometry':'square_no_chamfers_no_rounds','other_features':'none_confirmed'}
class Blocked(ValueError):pass
def require(c,msg):
    if not c:raise Blocked(msg)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(data):return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def decimal(raw):
    require(type(raw) is str and bool(re.fullmatch(r'[0-9]+(?:[.,][0-9]{1,6})?',raw)),'explicit decimal string in mm required')
    d=Decimal(raw.replace(',','.'));require(d>0 and d<=Decimal('100000'),'positive finite nominal')
    return d
def review(image,data):
    require(type(data) is dict,'intake must be an object')
    require(set(data)=={'image_sha256','image_size_px','mode','observations'},'unknown/missing intake fields (including pixel scale inference)')
    require(sha(image)==data['image_sha256'],'photo hash mismatch')
    with Image.open(image) as im:W,H=im.size
    require(data['image_size_px']==[W,H],'pixel size mismatch')
    require(data['mode'] in ('synthetic_test_only','manual_review_required'),'unsupported extraction mode')
    obs=data['observations'];require(type(obs) is list,'observations list required')
    by={};boxes=[]
    for o in obs:
        require(type(o) is dict and set(o)=={'field','raw_text','nominal_mm','pixel_box','source','state'},'observation schema')
        k=o['field'];require(type(k) is str and k in OBS_FIELDS,'unsupported feature/field')
        require(o['state']=='explicit_read','ambiguous or missing '+k)
        require(o['source'] in ('synthetic_manual_transcription','human_transcription','vision_candidate'),'source must not be pixel-derived')
        require(type(o['raw_text']) is str and bool(o['raw_text'].strip()),'empty or invalid transcription')
        b=o['pixel_box'];require(type(b) is list and len(b)==4 and all(type(v) is int for v in b),'bbox integer pixel')
        x0,y0,x1,y1=b;require(0<=x0<x1<=W and 0<=y0<y1<=H,'crop outside exact image')
        # One visible evidence region must not be reused to invent another number.
        for j,q in boxes:
            intersect=max(0,min(x1,q[2])-max(x0,q[0]))*max(0,min(y1,q[3])-max(y0,q[1]))
            require(not (j!=k and intersect/min((x1-x0)*(y1-y0),(q[2]-q[0])*(q[3]-q[1]))>.8),'same pixel evidence reused for distinct fields')
        boxes.append((k,b))
        if k in FIELDS:
            val=decimal(o['nominal_mm'])
            raw=o['raw_text'].strip()
            if k=='diameter':
                require(raw[:1] in ('Ø','⌀','∅'),'explicit diameter notation required')
                raw=raw[1:].strip()
            if k=='thickness':
                require(raw.startswith('s='),'explicit thickness notation required')
                raw=raw[2:].strip()
            require(decimal(raw)==val,'raw transcription vs nominal conflict '+k)
        else:require(o['nominal_mm'] is None,'notes cannot be inferred as nominal');val=o['raw_text']
        if k in by:require(val==by[k],'conflicting observations for '+k)
        by[k]=val
    absent=sorted(OBS_FIELDS-set(by));require(not absent,'missing explicit evidence: '+', '.join(absent))
    L,Wd,T,D,X,Y=(by[k] for k in FIELDS);r=D/2
    require(r<X<L-r and r<Y<Wd-r,'round hole intersects/touches nominal plate perimeter')
    nums={k:format(by[k],'f') for k in FIELDS}
    return {'status':'requires_explicit_confirmation','source_image_sha256':data['image_sha256'],'observations_sha256':digest(data),'nominals_mm':nums,'proposed_geometry_contract':EXPECTED.copy(),
            'unassigned':{'material':None,'tolerances':None,'roughness':None,'heat_treatment':None,'manufacturing_process':None},
            'geometry_requires_confirmation':True,'manufacturing_release_allowed':False,'pixel_scale_inference_used':False}
def approve(image,data,confirmation,*,allow_synthetic_fixture=False):
    reviewed=review(image,data)
    require(type(confirmation) is dict,'confirmation must be an object')
    require(set(confirmation)=={'purpose','review_sha256','nominals_mm','geometry_contract','explicit_reviewed_by','affirm_all_visible_labels_and_hidden_geometry','manufacturing_release_allowed'},'confirmation schema')
    require(confirmation['purpose'] in ('model_review_only','synthetic_fixture_only'),'invalid purpose')
    if data['mode']=='synthetic_test_only':
        require(allow_synthetic_fixture and confirmation['purpose']=='synthetic_fixture_only','synthetic fixture not a user approval')
    else:
        require(confirmation['purpose']=='model_review_only' and all(o['source']!='synthetic_manual_transcription' for o in data['observations']),'real review cannot be a synthetic fixture')
    require(confirmation['review_sha256']==digest(reviewed),'stale/wrong review confirmation')
    require(confirmation['nominals_mm']==reviewed['nominals_mm'],'nominals changed; re-review evidence')
    require(confirmation['geometry_contract']==EXPECTED,'unconfirmed/unsupported geometry: ask, do not infer')
    require(confirmation['affirm_all_visible_labels_and_hidden_geometry'] is True and isinstance(confirmation['explicit_reviewed_by'],str) and bool(confirmation['explicit_reviewed_by'].strip()),'explicit reviewer confirmation required')
    require(confirmation['manufacturing_release_allowed'] is False,'no manufacturing release')
    return {**reviewed,'status':'confirmed_nominal_geometry_only','geometry_requires_confirmation':False,'confirmation_sha256':digest(confirmation),'reviewer_claim':confirmation['explicit_reviewed_by'],'approval_is_local_claim_not_authenticated':True}
def create_step(image,data,confirmation,path,*,allow_synthetic_fixture=False):
    ready=approve(image,data,confirmation,allow_synthetic_fixture=allow_synthetic_fixture)
    import cadquery as cq
    L,W,T,D,X,Y=map(lambda k:float(ready['nominals_mm'][k]),FIELDS)
    plate=cq.Solid.makeBox(L,W,T).cut(cq.Solid.makeCylinder(D/2,T+2,cq.Vector(X,Y,-1))).clean()
    require(plate.isValid() and len(plate.Solids())==1,'invalid nominal body')
    path=Path(path);require(not path.exists(),'refusing overwrite output')
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        tmpstep=Path(tmp)/'candidate.step';cq.exporters.export(plate,str(tmpstep),exportType='STEP')
        proof=verify_step(tmpstep,ready['nominals_mm'])
        tmpstep.replace(path)
    return {**ready,'step_sha256':sha(path),'step_roundtrip':proof}
def verify_step(path,nums):
    import cadquery as cq
    L,W,T,D,X,Y=(float(nums[k]) for k in FIELDS)
    ss=cq.importers.importStep(str(path)).vals();require(len(ss)==1,'single STEP root')
    s=ss[0];require(s.isValid() and len(s.Solids())==1,'single valid body')
    def eq(a,b):return abs(a-b)<1e-5
    b=s.BoundingBox()
    require(all(eq(a,b) for a,b in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,L,0,W,0,T))),'plate dimensions/placement')
    faces=s.Faces();cy=[f for f in faces if f.geomType()=='CYLINDER'];pl=[f for f in faces if f.geomType()=='PLANE']
    require(len(faces)==7 and len(cy)==1 and len(pl)==6,'extra/missing geometry')
    f=cy[0];c=f._geomAdaptor().Cylinder();a=c.Axis();pos=a.Location();z=a.Direction()
    require(eq(c.Radius(),D/2) and eq(pos.X(),X) and eq(pos.Y(),Y) and abs(z.Z())>1-1e-7,'hole size/offset/axis')
    bb=f.BoundingBox();require(eq(bb.zmin,0) and eq(bb.zmax,T),'hole not through')
    vol=(L*W-math.pi*(D/2)**2)*T
    require(abs(s.Volume()-vol)<1e-5*max(1,vol),'analytic volume mismatch')
    return {'one_valid_solid':True,'face_count':7,'cylinder_diameter_mm':2*c.Radius(),'hole_center_xy_mm':[pos.X(),pos.Y()],'hole_extent_z_mm':[bb.zmin,bb.zmax],'volume_mm3':s.Volume(),'analytic_volume_mm3':vol}
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['review','build']);ap.add_argument('image');ap.add_argument('observations');ap.add_argument('--confirmation');ap.add_argument('--step');ap.add_argument('--synthetic-fixture',action='store_true');a=ap.parse_args()
    try:
        d=json.loads(Path(a.observations).read_text());r=review(a.image,d) if a.mode=='review' else create_step(a.image,d,json.loads(Path(a.confirmation).read_text()),a.step,allow_synthetic_fixture=a.synthetic_fixture)
        print(json.dumps(r,ensure_ascii=False,indent=2))
    except (Blocked,ValueError,TypeError,OSError) as exc:print(json.dumps({'status':'blocked','reason':str(exc)},ensure_ascii=False));raise SystemExit(2)
