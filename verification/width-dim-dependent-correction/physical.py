from pathlib import Path
import fitz,numpy as np,json,hashlib
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
U=72/25.4
def near(p,q):return abs(p-q)<0.002
def same(p,q):return all(near(i,j) for i,j in zip(p,q))
for d in sorted((H/'proof').iterdir()):
 if not d.is_dir():continue
 a,b=[json.loads((d/(v+'-render.json')).read_text()) for v in ['old','stage']]
 for k in ['width_dim_calls','geometry_sha256','step_sha256','requirements_sha256','renderer_sha256']:assert a[k]==b[k],k
 for v,r in [('old',a),('stage',b)]:
  assert sha(d/(v+'-new.pdf'))==sha(d/(v+'-repeat.pdf'))==r['pdf_sha256']==r['repeat_sha256']
 old,new=[fitz.open(d/(v+'-new.pdf')) for v in ['old','stage']];p,q=old[0],new[0]
 assert p.rect==q.rect and p.get_texttrace()==q.get_texttrace()
 x,y=p.get_drawings(extended=True),q.get_drawings(extended=True);assert len(x)==len(y)
 expected=[(k,c['sy'],c['y']) for c in a['width_dim_calls'] if c['y']>c['sy'] for k in [c['a'],c['b']]]
 found=[];boxes=[]
 for i,j in zip(x,y):
  if i==j:continue
  assert {k:v for k,v in i.items() if k not in ('items','rect')}=={k:v for k,v in j.items() if k not in ('items','rect')}
  assert len(i['items'])==len(j['items'])==1 and i['items'][0][0]==j['items'][0][0]=='l'
  _,s,t=i['items'][0];_,u,v=j['items'][0]
  match=[e for e in expected if same(s,(e[0]*U,e[1]*U)) and same(t,(e[0]*U,(e[2]-2)*U)) and same(u,s) and same(v,(e[0]*U,(e[2]+2)*U))]
  assert len(match)==1,(d,match);e=match[0];expected.remove(e);found.append(e);boxes.append(fitz.Rect((e[0]-.6)*U,(e[2]-2.6)*U,(e[0]+.6)*U,(e[2]+2.6)*U))
 assert not expected and found
 for box in boxes:
  for t in p.get_texttrace():
   for c in t['chars']:assert (fitz.Rect(c[3]) & box).is_empty,(d,c,box)
 raster={}
 for dpi in [300,600]:
  m=fitz.Matrix(dpi/72,dpi/72);count=outside=0
  for st in range(0,int(p.rect.height)+1,100):
   clip=fitz.Rect(0,st,p.rect.width,min(st+100,p.rect.height))
   if clip.is_empty:continue
   f,g=[pg.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY,alpha=False) for pg in [p,q]]
   assert (f.x,f.y,f.width,f.height)==(g.x,g.y,g.width,g.height)
   aa=np.frombuffer(f.samples,dtype=np.uint8).reshape(f.height,f.width);bb=np.frombuffer(g.samples,dtype=np.uint8).reshape(g.height,g.width)
   yy,xx=np.where(aa!=bb);count+=len(xx)
   X=(xx+f.x+.5)*72/dpi;Y=(yy+f.y+.5)*72/dpi;allowed=np.zeros(len(xx),dtype=bool)
   for r in boxes:allowed|=(X>=r.x0)&(X<=r.x1)&(Y>=r.y0)&(Y<=r.y1)
   outside+=int((~allowed).sum())
  assert count>0 and outside==0,(d,dpi,count,outside);raster[str(dpi)]={'changed_pixels':count,'outside_allowed':outside}
 result={'id':d.name,'old_sha256':a['pdf_sha256'],'new_sha256':b['pdf_sha256'],'repeat_sha256':b['repeat_sha256'],'same_texttrace':True,'same_geometry_sha256':a['geometry_sha256'],'same_step_sha256':a['step_sha256'],'same_requirements_sha256':a['requirements_sha256'],'changed_extension_segments':found,'old_stops_before_dimension_rejected':True,'new_crosses_and_extends_2mm':True,'text_glyph_rectangles_intersecting_change':0,'raster':raster,'scope':'selected corrected extension endpoints only'}
 (d/'physical.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
