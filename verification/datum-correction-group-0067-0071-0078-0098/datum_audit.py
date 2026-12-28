"""Address-limited review of four full-element planar datum signs, §6.4.
Does not infer derived axes or classify arbitrary drawing signs.
"""
import fitz,numpy as np,math,json,hashlib,tempfile
from pathlib import Path
U=72/25.4
XY={'0067':(190,110),'0071':(388,165),'0078':(483,125),'0098':(412,130)}
def need(b,msg):
 if not b:raise AssertionError(msg)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def pts(dr):
 vv=[]
 if dr['type']!='f' or len(dr['items'])!=3:return []
 for it in dr['items']:
  if it[0]!='l':return []
  for p in it[1:]:
   q=(p.x/U,p.y/U)
   if not any(math.dist(q,r)<.01 for r in vv):vv.append(q)
 return vv if len(vv)==3 else []
def match(dr,expected):
 v=pts(dr);return len(v)==3 and all(any(math.dist(q,p)<.025 for p in v) for q in expected)
def exactline(dr,a,b,ww):
 if not dr.get('width') or abs(dr['width']/U-ww)>.005:return False
 return any(it[0]=='l' and ((math.dist((it[1].x/U,it[1].y/U),a)<.025 and math.dist((it[2].x/U,it[2].y/U),b)<.025) or (math.dist((it[2].x/U,it[2].y/U),a)<.025 and math.dist((it[1].x/U,it[1].y/U),b)<.025)) for it in dr['items'])
def point_dark(p,q,dpi=600):
 z=p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=fitz.Rect((q[0]-.09)*U,(q[1]-.09)*U,(q[0]+.09)*U,(q[1]+.09)*U),colorspace=fitz.csGRAY,alpha=False)
 return sum(v<128 for v in z.samples)/len(z.samples)
def verify(path,i):
 x,y=XY[i];exp=[(x,y+3.1),(x-1.7,y),(x+1.7,y)]
 with fitz.open(path) as d:
  p=d[0];ds=p.get_drawings()
  need(sum(match(dr,exp) for dr in ds)==1,'planar datum base on real contour, apex to frame')
  need(any(exactline(dr,(x,y+3.1),(x,y+8),.22) for dr in ds),'unchanged stem from apex')
  support=[]
  for dr in ds:
   if not dr.get('width') or abs(dr['width']/U-.6)>.005:continue
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=it[1:];a=(a.x/U,a.y/U);b=(b.x/U,b.y/U)
    if abs(a[1]-y)<.025 and abs(b[1]-y)<.025 and min(a[0],b[0])<x-1.71 and max(a[0],b[0])>x+1.71:support.append((a,b))
  need(bool(support),'actual heavy plane support along triangle base')
  dark=[point_dark(p,(x+dx,y+dy)) for dx,dy in ((-1.0,.73),(1.0,.73),(0,2.4))]
  white=[point_dark(p,(x+dx,y+2.4)) for dx in(-1.0,1.0)]
  need(min(dark)>.8 and max(white)<.2,('actual filled triangle physical orientation',dark,white))
  return {'support_mm':support,'triangle_mm':exp,'ink_witness_dark':dark,'ink_witness_white':white}
def compare(old,new,i):
 x,y=XY[i];a,b=fitz.open(old),fitz.open(new);p,q=a[0],b[0]
 oldv=[(x,y),(x-1.7,y+3.1),(x+1.7,y+3.1)];newv=[(x,y+3.1),(x-1.7,y),(x+1.7,y)]
 da=p.get_drawings(extended=True);db=q.get_drawings(extended=True)
 ra=[z for z in da if not match(z,oldv)];rb=[z for z in db if not match(z,newv)]
 need(len(da)==len(ra)+1 and len(db)==len(rb)+1,'only addressed triangle isolated')
 need(ra==rb,'every other path and clipping object byte-value exact')
 need(p.get_texttrace()==q.get_texttrace(),'every text trace identity')
 # Tile page raster 300/600dpi for bounded memory, local region slightly enlarged to include anti-aliased boundary.
 crops={};roi=fitz.Rect((x-2)*U,(y-.35)*U,(x+2)*U,(y+3.45)*U)
 for dpi in (300,600):
  z=dpi/72;mat=fitz.Matrix(z,z);outside=inside=0
  pw,ph=p.rect.width,p.rect.height
  for yy in range(0,math.ceil(ph),90):
   clip=fitz.Rect(0,yy,pw,min(yy+90,ph))
   r0=p.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);r1=q.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False)
   need((r0.x,r0.y,r0.width,r0.height)==(r1.x,r1.y,r1.width,r1.height),'raster tiles identical geometry')
   diff=np.frombuffer(r0.samples,dtype=np.uint8).reshape(r0.height,r0.width)!=np.frombuffer(r1.samples,dtype=np.uint8).reshape(r1.height,r1.width)
   tot=int(diff.sum());a0=max(0,math.floor(roi.x0*z)-r0.x);a1=min(r0.width,math.ceil(roi.x1*z)-r0.x);b0=max(0,math.floor(roi.y0*z)-r0.y);b1=min(r0.height,math.ceil(roi.y1*z)-r0.y)
   inn=int(diff[b0:b1,a0:a1].sum()) if a0<a1 and b0<b1 else 0;outside+=tot-inn;inside+=inn
  need(outside==0 and inside>0,('actual raster only local triangle',dpi,inside,outside));crops[dpi]={'inside_pixels':inside,'outside_pixels':outside}
 return {'all_other_paths_and_clips_identical':True,'all_text_traces_identical':True,'raster':crops,'roi_mm':[x-2,y-.35,x+2,y+3.45]}
def proof(old,new,i):
 r=verify(new,i);r.update(compare(old,new,i));rejected={}
 try:verify(old,i)
 except AssertionError as e:rejected['old_orientation']=str(e)
 else:raise AssertionError('old orientation accepted')
 x,y=XY[i]
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'masked.pdf'
  with fitz.open(new) as d:
   d[0].draw_rect(fitz.Rect((x-1.6)*U,(y+.4)*U,(x+1.6)*U,(y+2.8)*U),fill=(1,1,1),color=None,overlay=True);d.save(f)
  try:verify(f,i)
  except AssertionError as e:rejected['white_mask']=str(e)
  else:raise AssertionError('white mask accepted')
 r['rejected']=rejected;r['old_pdf_sha256']=sha(old);r['new_pdf_sha256']=sha(new);r['scope']='full-element underside planar datum only, not derived axis; no manufacturing release'
 return r
if __name__=='__main__':
 root=Path(__file__).parent
 for i in XY:
  p=root/'examples'/('hlr-'+i);r=proof(root/'originals'/('SPURV-'+i+'.pdf'),p/('SPURV-'+i+'.pdf'),i);(p/'datum-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(i,r,flush=True)
