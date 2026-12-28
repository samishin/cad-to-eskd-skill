"""Old and new true vector/text/raster comparison; never infer or change geometry."""
import hashlib,json,math,sys
from collections import Counter
from pathlib import Path
import fitz,numpy as np
U=72/25.4
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
ROOT=Path(__file__).resolve().parent
if len(sys.argv)!=2:raise SystemExit('usage: python compare_correction.py OLD_PDF')
old=Path(sys.argv[1]).resolve();new=ROOT/'SPURV-0269.pdf'
assert sha(old)=='b58d0af38ed8fef7c05fd72d97c01e49de04e95057fcb4cb0d59a25f65ded3b6'
assert sha(ROOT/'SPURV-0269.step')=='bab7241bb9c4860928f27a00d513b71103bb4c6bd85eb5dd821852097798787c'
assert sha(ROOT/'requirements.json')=='12a707a93b318f4dedae4eb40830295d1d7756407cbdecb2be0e652a9a3f6fc1'
p=fitz.open(old)[0];q=fitz.open(new)[0]
assert p.rect==q.rect and p.rotation==q.rotation==0
def item(z):
 if isinstance(z,(fitz.Point,fitz.Rect)):return tuple(round(w/U,5) for w in z)
 if isinstance(z,(int,float)):return round(z,5)
 if isinstance(z,(list,tuple)):return tuple(item(w) for w in z)
 return z
def drawings(p):
 return Counter((d['type'],round((d['width'] or 0)/U,4),tuple(item(x) for x in d['items']),item(d.get('fill')),item(d.get('color'))) for d in p.get_drawings())
def clips(p):
 return Counter((d['type'],item(d.get('scissor')),tuple(item(x) for x in d.get('items',[]))) for d in p.get_drawings(extended=True) if d['type']=='clip')
a,b=drawings(p),drawings(q);added=b-a;removed=a-b
roi=((477,237,623,383),(672,237,818,383))
def inside(pt,r):return r[0]<=pt[0]<=r[2] and r[1]<=pt[1]<=r[3]
def targeted(z):
 typ,w,its,fill,color=z
 return typ=='s' and abs(w-.60)<.004 and len(its)==1 and its[0][0]=='l' and any(all(inside(pt,r) for pt in its[0][1:]) for r in roi)
assert all(targeted(z) for z in added+removed),('non-target vector change',[(z,n) for z,n in (added+removed).items() if not targeted(z)][:3])
assert clips(p)==clips(q),'hatch clipping paths altered'
def texts(p):
 return Counter((''.join(chr(c[0]) for c in r['chars']),item(r['bbox']),tuple(item(c[2]) for c in r['chars']),round(r['size'],5),r['font'],item(r['dir'])) for r in p.get_texttrace())
ta,tb=texts(p),texts(q)
tr=ta-tb;tn=tb-ta
assert sorted(z[0] for z in tr.elements())==sorted(['Сечение','Плоскости сечений от нижнего торца:'])
assert sorted(z[0] for z in tn.elements())==sorted(['Разрез/сечение','Плоскости разрезов и сечения от нижнего торца:'])
dpi=152;mx=dpi/72
pa=p.get_pixmap(matrix=fitz.Matrix(mx,mx),colorspace=fitz.csGRAY);pb=q.get_pixmap(matrix=fitz.Matrix(mx,mx),colorspace=fitz.csGRAY)
a=np.frombuffer(pa.samples,dtype=np.uint8).reshape(pa.height,pa.width);b=np.frombuffer(pb.samples,dtype=np.uint8).reshape(pb.height,pb.width);diff=a!=b
masks=[*roi,(533,424,595,435),(286,486,635,497)]
total=int(diff.sum());roi_counts=[]
for x0,y0,x1,y1 in masks:
 xs=max(0,math.floor(x0*U*mx)-3);ys=max(0,math.floor(y0*U*mx)-3);xe=math.ceil(x1*U*mx)+3;ye=math.ceil(y1*U*mx)+3
 part=diff[ys:ye,xs:xe];roi_counts.append(int(part.sum()));part[:]=False
assert int(diff.sum())==0,'raster changed outside intended regions'
# Actual old PDF must fail corrected checker (not merely metadata).
sys.path.insert(0,str(ROOT))
from check import check_model,check_pdf,views
s,_=check_model(ROOT/'SPURV-0269.step');gs=views(s)
try:check_pdf(old,s,gs)
except AssertionError as e:old_fail=str(e)
else:raise AssertionError('original disconnected removed sections accepted')
out={'status':'passed','old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'step_sha256':sha(ROOT/'SPURV-0269.step'),'requirements_sha256':sha(ROOT/'requirements.json'),'added_primary_vector_records':sum(added.values()),'removed_primary_vector_records':sum(removed.values()),'hatch_clip_paths_unchanged':True,'old_changed_texts':[z[0] for z in tr.elements()],'new_changed_texts':[z[0] for z in tn.elements()],'dpi':dpi,'changed_pixels':total,'intended_roi_counts':roi_counts,'outside_roi_changed_pixels':0,'actual_original_pdf_rejected':old_fail,'manufacturing_release_allowed':False}
(ROOT/'correction-comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
