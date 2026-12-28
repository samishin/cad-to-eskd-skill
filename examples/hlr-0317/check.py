"""Independent actual normal thickness, six true cylindrical arcs and analytic developed-length geometry."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,A,B,C
from paper_form1_layout import verify_form1
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='ba4b251fb92795dbd9de3b36d35d55b75a230ccd30261112d108ed9251726069'
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0317' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def check_model(path):
 check_authority(ROOT/'requirements.json')
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,74,0,50,-1,31))),'bounds'
 curve_length=10+20+42+16+math.pi/2*(4+6+11);vol=2*50*curve_length
 assert near(s.Volume(),vol,.005),('independent volume',s.Volume(),vol)
 cy=[f for f in s.Faces() if f.geomType()=='CYLINDER'];pl=[f for f in s.Faces() if f.geomType()=='PLANE'];assert len(cy)==6
 area=[]
 for x,z,r in ((10,4,3),(10,4,5),(20,24,5),(20,24,7),(62,19,10),(62,19,12)):
  ff=[]
  for f in cy:
   c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();dr=c.Axis().Direction();b0=f.BoundingBox()
   if all(near(a,b) for a,b in zip((c.Radius(),loc.X(),loc.Z(),abs(dr.Y()),b0.ymin,b0.ymax),(r,x,z,1,0,50))) and near(f.Area(),math.pi/2*r*50,.003):ff.append(f)
  assert len(ff)==1,('true addressed cylindrical transition',x,z,r);area.append(ff[0].Area())
 for y in (0,50):
  assert sum(near(f.BoundingBox().ymin,y) and near(f.BoundingBox().ymax,y) and near(f.Area(),2*curve_length,.003) for f in pl)==1,'actual end section area'
 count=0
 def test(x,z,nx,nz):
  nonlocal count
  for y in (.05,25,49.95):
   for t in (-1.05,-.95,0,.95,1.05):
    assert s.isInside(cq.Vector(x+t*nx,y,z+t*nz),1e-7)==(abs(t)<1),('normal thickness/material',x,y,z,t);count+=1
 for a,b,n in (((0,0),(10,0),(0,1)),((14,4),(14,24),(1,0)),((20,30),(62,30),(0,1)),((73,19),(73,3),(1,0))):
  for i in range(1,20):
   t=i/20;test(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,*n)
 for x,z,r,t0,t1 in ((10,4,4,-90,0),(20,24,6,180,90),(62,19,11,90,0)):
  for i in range(1,18):
   t=math.radians(t0+(t1-t0)*i/18);test(x+r*math.cos(t),z+r*math.sin(t),math.cos(t),math.sin(t))
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[3:]]==[1,1,1]
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'center_curve_length_mm':curve_length,'actual_cylinder_areas_mm2':area,'normal_thickness_probes':count,'actual_section_loops':[1,1,1],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А2',designation='СПУРВ.0317',name='Панель седловая',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('50','74*','R3','R5','R10','2','А–А','Б–Б','В–В','Торец лапы: X=0; правый торец: Z=3.','А-А: Y=25; Б-Б: X=12; В-В: X=68.'):assert q in txt,('missing text',q)
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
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
 # Exact text positions, not substring hits (e.g. 2 within stamp or table).
 for label,center in [('50',(35.298,205.001)),('74*',(139.001,126.498)),('2',(328.298,119)),('А–А',(430,23.197)),('Б–Б',(420,188.197)),('В–В',(420,217.197))]:
  assert any(tstr(q)==label and math.dist(((q['bbox'][0]+q['bbox'][2])/2/U,(q['bbox'][1]+q['bbox'][3])/2/U),center)<.04 for q in tr),('actual label address',label)
 def arrow_at(t,d):
  dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
  aa,bb=t[0]-2.7*dx,t[1]-2.7*dy
  expected=(t,(aa-.55*dy,bb+.55*dx),(aa+.55*dy,bb-.55*dx))
  for g in paths:
   if g.get('fill')!=(0.,0.,0.):continue
   pts=[(v.x/U,v.y/U) for it in g.get('items',[]) if it[0]=='l' for v in it[1:]]
   if all(any(math.dist(v,z)<.03 for v in pts) for z in expected):return
  raise AssertionError(('actual directed arrow absent',t,d))
 arrows=[((38,155),(0,-1)),((38,255),(0,1)),((65,129),(-1,0)),((213,129),(1,0)),((331,108),(0,1)),((331,112),(0,-1))]
 arrows += [((x,205),(0,-1)) for x in (52,226)]+[((x,y),(-1,0)) for x in (89,201) for y in (142,268)]
 for a0,b0 in arrows:arrow_at(a0,b0)
 v=(metrics or {}).get('actual_views') or views(s);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[3:],(A,B,C))]:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==3,'actual hatch clipping'
 for a,b in (((38,155),(38,255)),((65,129),(213,129)),((331,103),(331,123)),((355,108),(329,108)),((355,112),(329,112))):assert has(a,b,.3),'actual dimension line'
 q=math.sqrt(.5)
 for tip,bend,end,label in ((A((10+3*q,4-3*q)),(345,72),(315,72),'R3'),(A((20-5*q,24+5*q)),(410,77),(437,77),'R5'),(A((62+10*q,19+10*q)),(458,93),(432,93),'R10')):
  assert has(tip,bend,.3) and has(bend,end,.3),'actual radial leader line'
  arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  assert any(tstr(q)==label and abs((q['bbox'][0]+q['bbox'][2])/2/U-(bend[0]+end[0])/2)<.5 and abs(q['bbox'][3]/U-bend[1])<7 for q in tr),'actual address leader'
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 for i,row in enumerate([('R3','10','4'),('R5','20','24'),('R10','62','19')],1):
  for j,q in enumerate(row):
   cols=(32,88,174,260);assert tx((cols[j]+.1,298+9*i,cols[j+1]-.1,307+9*i))==q,('coordinate table',i,j,q)
 assert sum(tstr(q)=='СПУРВ.0317' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':3,'actual_address_leaders':3,'actual_dimension_lines':5,'actual_table_cells':9,'actual_directed_arrows':len(arrows)+3}
if __name__=='__main__':
 p=ROOT/'SPURV-0317.step';s,m=check_model(p);print('CAD',m['normal_thickness_probes'],flush=True)
 f=ROOT/'SPURV-0317.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['thickness','width','foot_radius','left_radius','right_radius','foot_length','left_leg','top_length','right_end','chord_foot','chord_left','chord_right','mirror_foot','mirror_height']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','wrong_section','wrong_radius','wrong_thickness','wrong_center','old_caption_overlap','old_radius_not_radial','reverse_A']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  for mut,fields in [('wrong_designation',{'designation':'BAD'}),('wrong_revision',{'revision':'02'}),('wrong_release',{'manufacturing_release_allowed':True})]:
   a=json.loads((ROOT/'requirements.json').read_text());a.update(fields);raw=td/'bad.json';raw.write_text(json.dumps(a))
   try:check_authority(raw)
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong authority',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))
