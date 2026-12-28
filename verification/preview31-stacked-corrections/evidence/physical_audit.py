"""Actual old/current PDF comparison, selected stacked deviations. Read-only inputs."""
from pathlib import Path
import tempfile,sys,json,hashlib,math
import fitz,numpy as np
from scipy.ndimage import distance_transform_edt
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'preview30-final298'
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_glyph_collision_screen import layers
sys.path.insert(0,str(ROOT.parent/"deviation-stacked-screen"));from screen import scan
U=72/25.4
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(t):return ''.join(chr(c[0]) for c in t['chars'])
def render(p,box,dpi):
 q=p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=box,colorspace=fitz.csGRAY,alpha=False);return (q.x,q.y,q.width,q.height),np.frombuffer(q.samples,dtype=np.uint8).reshape(q.height,q.width)
def locality(a,b,allowed,dpi):
 # All pages tiled. Half-open allowed bounds enlarged by 1 pixel for crop rounding.
 px_per_pt=dpi/72;factor=px_per_pt;n=outside=0
 for y in range(0,math.ceil(a.rect.height),150):
  box=fitz.Rect(0,y,a.rect.width,min(y+150,a.rect.height));g,x=render(a,box,dpi);h,z=render(b,box,dpi);assert g==h
  diff=x!=z
  ny,nx=np.where(diff);n+=len(nx)
  if len(nx):
   xx=(nx+g[0]+.5)/factor;yy=(ny+g[1]+.5)/factor
   in_allowed=np.zeros(len(nx),dtype=bool)
   for r in allowed:in_allowed|=(xx>=r.x0-.1)&(xx<=r.x1+.1)&(yy>=r.y0-.1)&(yy<=r.y1+.1)
   outside+=int((~in_allowed).sum())
   if (~in_allowed).any():print('outside bbox mm',dpi,[round(float(q)/U,4) for q in (xx[~in_allowed].min(),yy[~in_allowed].min(),xx[~in_allowed].max(),yy[~in_allowed].max())],flush=True)
 return {'dpi':dpi,'changed_pixels':n,'outside':outside}
def run(sid,upper,lower):
 b=BASE/'examples'/f'hlr-{sid}';h=ROOT/'examples'/f'hlr-{sid}';old=b/f'SPURV-{sid}.pdf';new=h/f'SPURV-{sid}.pdf';step=b/f'SPURV-{sid}.step'
 assert sha(step)==sha(h/step.name) and sha(b/'requirements.json')==sha(h/'requirements.json')
 with fitz.open(old) as a,fitz.open(new) as z:
  aa,zz=a[0],z[0];oldrows=scan(aa);newrows=scan(zz)
  o=next(r for r in oldrows if r['upper']==upper and r['lower']==lower);v=next(r for r in newrows if r['upper']==upper and r['lower']==lower);assert o['candidate_white_band_mm']==0 and abs(v['baseline_mm']-3.95)<.002 and v['candidate_white_band_mm']>=.4
  atr=aa.get_texttrace();ztr=zz.get_texttrace();assert len(atr)==len(ztr) and all(norm(p)==norm(q) for p,q in zip(atr,ztr))
  changed=[(i,p,q) for i,(p,q) in enumerate(zip(atr,ztr)) if p!=q]
  expected=[upper] if sid!='0102' else ['⌀80',upper,lower];assert [norm(p) for i,p,q in changed]==expected,[(i,norm(p)) for i,p,q in changed]
  allowed=[];textchanges=[]
  for i,p,q in changed:
   assert p['size']==q['size'] and p['font']==q['font'] and p['dir']==q['dir']
   r=(fitz.Rect(p['bbox'])|fitz.Rect(q['bbox']))+(-.85,-.85,.85,.85);allowed.append(r)
   textchanges.append({'text':norm(p),'dx_mm':(q['chars'][0][2][0]-p['chars'][0][2][0])/U,'dy_mm':(q['chars'][0][2][1]-p['chars'][0][2][1])/U})
  da,dz=aa.get_drawings(),zz.get_drawings();assert len(da)==len(dz)
  paths=[(i,p,q) for i,(p,q) in enumerate(zip(da,dz)) if p!=q]
  assert len(paths)==(1 if sid=='0132' else 0),len(paths)
  pathchanges=[]
  for i,p,q in paths:
   assert len(p['items'])==len(q['items'])==1 and p['items'][0][0]==q['items'][0][0]=='l' and abs(p['width']/U-.2)<.01 and p['width']==q['width']
   a0,b0=p['items'][0][1:];a1,b1=q['items'][0][1:]
   assert a0==a1 and abs(b0.y-b1.y)<.02 and b1.x<b0.x and abs((b0.x-b1.x)/U-1.19)<.002
   allowed.append(fitz.Rect(b1.x,b1.y-p['width'],b0.x,b0.y+p['width'])+(-.2,-.2,.2,.2));pathchanges.append({'axis_endpoint_old_mm':b0.x/U,'axis_endpoint_new_mm':b1.x/U})
  loc=[locality(aa,zz,allowed,dpi) for dpi in (300,600)];assert all(x['changed_pixels'] and x['outside']==0 for x in loc),loc
  # Selected tolerance-only vector text and strokes, 1200dpi; all contiguous glyph ink around the pair.
  with tempfile.TemporaryDirectory() as td:
   t=Path(td)/'text.pdf';s=Path(td)/'stroke.pdf';layers(new,t,s)
   with fitz.open(t) as ti,fitz.open(s) as si:
    box=fitz.Rect(v['clip_pt'])+(-2,-2,2,2);k,tx=render(ti[0],box,1200);l,gr=render(si[0],box,1200);assert k==l
    mask=tx<200;ink=gr<200;dist=distance_transform_edt(~ink);overlap=int((mask&ink).sum());gap=float(dist[mask].min())*25.4/1200;assert overlap==0 and gap>=.4,(overlap,gap)
   # Deliver before/current visual crops from same union, not screenshots of manually redrawn geometry.
   box=(fitz.Rect(o['clip_pt'])|fitz.Rect(v['clip_pt']))+(-10,-5,10,5)
   for pg,n in [(aa,'old'),(zz,'new')]:pg.get_pixmap(matrix=fitz.Matrix(1200/72,1200/72),clip=box,colorspace=fitz.csGRAY,alpha=False).save(ROOT/f'{sid}-{n}-1200.png')
 return {'id':sid,'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'step_sha256':sha(step),'requirements_sha256':sha(b/'requirements.json'),'white_band_before_mm':o['candidate_white_band_mm'],'white_band_after_mm':v['candidate_white_band_mm'],'baseline_mm':v['baseline_mm'],'text_graphic_overlap_px_at1200':overlap,'min_sampled_text_graphic_gap_mm':gap,'changed_text':textchanges,'changed_paths':pathchanges,'locality':loc}
if __name__=='__main__':
 results=[run(*s) for s in [('0102','+0,01','-0,03'),('0132','+0,02','-0,03'),('0215','+0,10','-0,05')]]
 (ROOT/'physical-audit.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n');print(json.dumps(results,ensure_ascii=False,indent=2))
