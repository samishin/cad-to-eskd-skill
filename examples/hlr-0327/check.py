"""Independent actual plane normals, stepped boundary, exact analytical volume, projection/section checks."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,A,B,C,D
from paper_form1_layout import verify_form1
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='c3a3b12efcba7c4628a6f9d7dddfc38ee60f391e1b4b08248bfb17b5a02133af'
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0327' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def law(x,right):
 # Independent formulas, do not call source geometry helpers.
 return 40+.12*x+4*right,28+.06*x,60+.16*x
def area(x,right):
 W,H,S=law(x,right);return W*H-(W+H-S)**2/2
def polygon(x,right):
 W,H,S=law(x,right);return [(0,0),(W,0),(W,S-W),(S-H,H),(0,H)]
def shoelace(p):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1])))/2
def check_model(path):
 check_authority(ROOT/'requirements.json')
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,56,0,34))),'bounds'
 # Quadratic area, Simpson integral is algebraically exact on each interval.
 intervals=[(0,50,False),(50,100,True)]
 volumes=[(b0-a)/6*(area(a,r)+4*area((a+b0)/2,r)+area(b0,r)) for a,b0,r in intervals]
 vol=sum(volumes);assert near(s.Volume(),vol,.005),('independent integrated volume',s.Volume(),vol)
 expected=[((-1,0,0),0),((1,0,0),100),((-1,0,0),-50),((-.12,1,0),40),((-.12,1,0),44),((-.06,0,1),28),((-.16,1,1),60),((0,-1,0),0),((0,0,-1),0)]
 def key(n,k):
  norm=math.sqrt(sum(i*i for i in n));n=[i/norm for i in n];k/=norm
  if next(i for i in n if abs(i)>1e-8)<0:n=[-i for i in n];k=-k
  return (*n,k)
 groups=[]
 for f in s.Faces():
  assert f.geomType()=='PLANE','nonanalytic visible face'
  v=f.normalAt();p=f.Center();n=(v.x,v.y,v.z);z=key(n,v.dot(p));groups.append((z,f.Area()))
 for nn,cc in expected:
  k=key(nn,cc);assert sum(all(near(i,j) for i,j in zip(z,k)) for z,_ in groups)==1,('missing true plane',k)
 assert len(groups)==len(expected),'unexpected boundary plane'
 step_area=next(a for n,a in groups if all(near(i,j) for i,j in zip(n,key((-1,0,0),-50))))
 assert near(step_area,area(50,True)-area(50,False),.002),('actual step face area',step_area)
 count=0
 def test(p,w):
  nonlocal count
  assert s.isInside(cq.Vector(*p),1e-7)==w,('material/void',p,w);count+=1
 for x in (.1,10,20,45,49.95,50.05,55,80,99.9):
  W,H,S=law(x,x>50)
  for q in (.2,.45,.65):
   for t,w in ((-.05,True),(.05,False)):
    test((x,W+t,5+(S-W-5)*q),w)
    test((x,5+(S-H-5)*q,H+t),w)
    yy=(S-H)+(W-(S-H))*q;test((x,yy,S-yy+t),w)
    test((x,-t,H*q),w);test((x,W*q,-t),w)
 for z in (2,8,12,16):
  for y in (46.5,47.5,49):
   test((49.95,y,z),False);test((50.05,y,z),True)
   test((49.95,y-7,z),True);test((50.05,y-7,z),True)
 v=views(s);sections=[]
 for i,x in enumerate((20,45,80),2):
  loops=closed_loops(v[i]['section']);assert len(loops)==1
  p=loops[0][:-1];ex=polygon(x,x>50);assert near(shoelace(p),area(x,x>50),.003)
  assert len(p)==5 and all(any(math.dist(q,z)<.005 for z in p) for q in ex),('actual station profile',x,p)
  sections.append({'x_mm':x,'vertices_yz_mm':p,'area_mm2':shoelace(p)})
 loops=closed_loops(v[5]['section']);assert len(loops)==1
 p=loops[0][:-1];ex=[(0,0),(100,0),(100,56),(50,50),(50,46),(0,40)]
 assert len(p)==6 and all(any(math.dist(q,z)<.005 for z in p) for q in ex),('actual longitudinal step polygon',p)
 return s,{'solid_volume_mm3':s.Volume(),'integrated_volume_mm3':vol,'integrated_intervals_mm3':volumes,'plane_equations_and_areas':groups,'step_area_mm2':step_area,'material_void_probes':count,'actual_removed_sections':sections,'actual_longitudinal_section':p,'actual_longitudinal_area_mm2':shoelace(p),'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0327',name='Профиль фасонный',scale='2:1',material='',revision='01',blank_organization=True)
 paths=p.get_drawings(extended=True);lines={}
 def key(a,b):return tuple(round((i+j)/.2) for i,j in zip(a,b))
 for q in paths:
  for it in q.get('items',[]):
   if it[0]=='l' and q.get('type') in ('s','fs'):
    a0,b0=[(v.x/U,v.y/U) for v in it[1:]]
    lines.setdefault(key(a0,b0),[]).append((a0,b0,(q.get('width') or 0)/U))
 def has(a,b,w):
  i,j=key(a,b)
  return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.012 for x in range(i-1,i+2) for y in range(j-1,j+2) for v in lines.get((x,y),[]))
 v=(metrics or {}).get('actual_views') or views(s);count=0
 gset=[(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[5]['full']['sharp']+v[5]['full']['silhouette'],D)]+[(g['section'],fn) for g,fn in zip(v[2:5],(A,B,C))]
 for data,fn in gset:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection or intersection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==4,'actual hatch clipping'
 for a,b in (((80,130),(280,130)),((80,152),(180,152)),((80,220),(80,150)),((180,200),(180,150)),((450,150),(534.8,150)),((650,150),(740.8,150)),((450,290),(557.2,290))):assert has(a,b,.3),'actual dimension line'
 for x in (120,170,240):
  for y in (175,312):assert has((x+9,y),(x,y),.3),'actual section direction'
 for x in (65,295):assert has((x,81),(x,90),.3),'actual longitudinal cut direction'
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
 for label,center in [('100',(180,127.5)),('50*',(130,149.5)),('42,4*',(492.4,147.5)),('45,4*',(695.4,147.5)),('53,6*',(503.6,287.5)),('А–А',(492,43.2)),('Б–Б',(695,43.2)),('В–В',(503,183.2)),('Г–Г',(180,340.2))]:
  assert any(tstr(q)==label and math.dist(((q['bbox'][0]+q['bbox'][2])/2/U,(q['bbox'][1]+q['bbox'][3])/2/U),center)<.08 for q in tr),('actual label address',label)
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 cols=(620,669,722,772,827)
 for i,row in enumerate([('0','40','28','60'),('50 (до)','46','31','68'),('50 (после)','50','31','68'),('100','56','34','76')],1):
  for j,q in enumerate(row):assert tx((cols[j]+.1,200+9*i,cols[j+1]-.1,209+9*i))==q,('coordinate table',i,j,q)
 assert sum(tstr(q)=='СПУРВ.0327' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':4,'actual_removed_sections':3,'actual_full_cuts':1,'actual_dimension_lines':5,'actual_table_cells':16}
if __name__=='__main__':
 p=ROOT/'SPURV-0327.step';s,m=check_model(p);print('CAD',m['material_void_probes'],flush=True)
 f=ROOT/'SPURV-0327.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['W_slope','H_slope','S_slope','step_height','no_step','H_jump','S_jump','step_station','length','symmetry','mirror_x','wrong_sign']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','wrong_station','wrong_label','wrong_length','wrong_step_table','reverse_A','old_step_address']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  for mut,fields in [('wrong_designation',{'designation':'BAD'}),('wrong_revision',{'revision':'02'}),('wrong_release',{'manufacturing_release_allowed':True})]:
   a=json.loads((ROOT/'requirements.json').read_text());a.update(fields);raw=td/'bad.json';raw.write_text(json.dumps(a))
   try:check_authority(raw)
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)})
   else:raise AssertionError(('accepted wrong authority',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))
