"""Future actual job only after heavy slot. No render/CAD within this driver.
Compare the upstream actual old PDF, the actual new PDF, and actual rendered
undersized negative. Assert only the selected widths changed, all other PDF
paths/clip geometry/text unchanged, plus 300/600dpi outside-region locality.
"""
import sys,fitz,hashlib,math,json,numpy as np
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from center_width_contract import check_a1_centerlines,read_authority
from centerlines import is_nominal_a1_centerline_width
old,new,negative=map(Path,sys.argv[2:5]);U=72/25.4;A=read_authority();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(old)==A['old_pdf_sha256']
# Restoring only the historical widths by actual renderer must reproduce original PDF bytes.
assert sha(negative)==sha(old),'undersize source mutation must replay exact old PDF'
with fitz.open(old)as a,fitz.open(new)as b,fitz.open(negative)as c:
 for p in (a[0],c[0]):
  try:check_a1_centerlines(p)
  except AssertionError as e:assert 'nominal .30 physical stroke width'in str(e),e
  else:raise AssertionError('actual .28 incorrect accepted')
 receipt=check_a1_centerlines(b[0]);assert receipt['all_50_checked'];x,y=a[0],b[0];assert x.get_texttrace()==y.get_texttrace();X,Y=x.get_drawings(),y.get_drawings();assert len(X)==len(Y);allowed={r['index']for r in A['segments']};changes=[];boxes=[]
 for i,(l,k)in enumerate(zip(X,Y)):
  if l==k:continue
  assert i in allowed and set(l)==set(k) and all(l[key]==k[key]for key in l if key!='width'),('unexpected actual path mutation',i)
  assert abs(l['width']/U-.28)<1e-6 and is_nominal_a1_centerline_width(k['width']/U);changes.append(i);rect=k['rect'];boxes.append([rect.x0/U-.25,rect.y0/U-.25,rect.x1/U+.25,rect.y1/U+.25])
 assert set(changes)==allowed
 # Extended geometry incl clips must be identical after removing width alone from same selected line paths.
 ex,ey=x.get_drawings(extended=True),y.get_drawings(extended=True);assert len(ex)==len(ey);ediff=0
 for l,k in zip(ex,ey):
  if l==k:continue
  assert set(l)==set(k) and all(l[key]==k[key]for key in l if key!='width') and abs(l['width']/U-.28)<1e-6 and is_nominal_a1_centerline_width(k['width']/U);ediff+=1
 assert ediff==50
 ras=[]
 for dpi in (300,600):
  sc=dpi/25.4;changed=other=checked=0
  for y0 in range(0,594,60):
   box=fitz.Rect(0,y0*U,841*U,min(y0+60,594)*U);q=x.get_pixmap(dpi=dpi,clip=box,colorspace=fitz.csGRAY,alpha=False);v=y.get_pixmap(dpi=dpi,clip=box,colorspace=fitz.csGRAY,alpha=False);assert (q.x,q.y,q.width,q.height)==(v.x,v.y,v.width,v.height);m=np.frombuffer(q.samples_mv,dtype=np.uint8).reshape((q.height,q.stride))!=np.frombuffer(v.samples_mv,dtype=np.uint8).reshape((v.height,v.stride));checked+=m.size;changed+=int(m.sum())
   for bb in boxes:
    i0=max(0,math.floor(bb[0]*sc)-q.x);i1=min(q.width,math.ceil(bb[2]*sc)-q.x);j0=max(0,math.floor(bb[1]*sc)-q.y);j1=min(q.height,math.ceil(bb[3]*sc)-q.y)
    if i1>i0 and j1>j0:m[j0:j1,i0:i1]=False
   other+=int(m.sum())
  assert changed>0 and other==0,(dpi,changed,other);ras.append({'dpi':dpi,'pixels':checked,'changed':changed,'outside':other})
print(json.dumps({'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'negative_replay_exact_old':True,'actual_selected_width_only_path_changes':changes,'exact_other_path_count':len(X)-len(changes),'exact_texttrace':True,'raster_locality':ras,'nominal_centerline_receipt':receipt,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
