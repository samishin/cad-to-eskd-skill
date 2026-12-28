"""Independent actual capsule aperture, asymmetric step, local wedge and two genuine cuts."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,A,B,E
from paper_form1_layout import verify_form1
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='4d3cc176ecd5ac1e7ce529f61d41fb9e1b91be80a3057c9e0391a1125b188f41'
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0314' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def check_model(path):
 check_authority(ROOT/'requirements.json')
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,66,0,24))),'bounds'
 cap=800+math.pi*100;vol=100*66*24-cap*24-36*6*10+12*5*24/2;assert near(s.Volume(),vol,.003),('independent volume',s.Volume(),vol)
 cy=[f for f in s.Faces() if f.geomType()=='CYLINDER'];pl=[f for f in s.Faces() if f.geomType()=='PLANE'];assert len(cy)==2 and len(pl)==16
 for x in (30,70):
  ff=[]
  for f in cy:
   c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();dr=c.Axis().Direction();b0=f.BoundingBox()
   if all(near(a,b) for a,b in zip((c.Radius(),loc.X(),loc.Y(),abs(dr.Z()),b0.zmin,b0.zmax),(10,x,33,1,0,24))) and near(f.Area(),math.pi*10*24,.003):ff.append(f)
  assert len(ff)==1,('addressed actual semicylinder',x)
 def face(box,normal,area):
  ff=[]
  for f in pl:
   b=f.BoundingBox();bbox=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
   if all(near(x,y) for x,y in zip(bbox,box)) and math.dist(f.normalAt().toTuple(),normal)<.0002 and near(f.Area(),area,.003):ff.append(f)
  assert len(ff)==1,('actual planar face address',box,normal,area);return ff[0].Area()
 floor=face((32,68,43,49,14,14),(0,0,1),216)
 wall=face((32,68,49,49,14,24),(0,-1,0),360)
 for x,sg in ((32,1),(68,-1)):face((x,x,43,49,14,24),(sg,0,0),60)
 norm=math.hypot(24,5);wedge=face((45,57,23,28,0,24),(0,24/norm,-5/norm),12*norm)
 for x,sg in ((45,-1),(57,1)):face((x,x,23,28,0,24),(sg,0,0),60)
 for z,area in ((0,6600-cap),(24,6600-cap-216+60)):
  assert sum(near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z) and near(f.Area(),area,.003) for f in pl)==1,'actual end face area'
 count=0
 def test(x,y,z):
  nonlocal count
  if not (0<x<100 and 0<y<66 and 0<z<24):return
  r=math.hypot(x-min(70,max(30,x)),y-33)
  if min(abs(r-10),abs(x-32),abs(x-68),abs(y-43),abs(y-49),abs(z-14),abs(x-45),abs(x-57),abs(y-(23+5*z/24)))<1e-6:return
  void=(r<10 or 32<x<68 and 43<y<49 and z>14) and not(45<x<57 and 23<y<23+5*z/24)
  assert s.isInside(cq.Vector(x,y,z),1e-7)==(not void),('actual material/void',x,y,z,not void);count+=1
 for x in (20.05,29.9,30.1,31.95,32.05,44.95,45.05,51,56.95,57.05,67.95,68.05,69.9,70.1,79.95):
  for z in (.05,7,13.95,14.05,18,23.95):
   for y in (22.95,23.05,27.95,28.05,33,42.95,43.05,48.95,49.05,23+5*z/24-.05,23+5*z/24+.05):test(x,y,z)
 for x,c in ((30,-1),(70,1)):
  for deg in range(0,181,5):
   t=math.radians(deg-90)
   for r in (9.95,10.05):
    for z in (.05,13.95,14.05,23.95):test(x+c*r*math.cos(t),33+r*math.sin(t),z)
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[3:]]==[2,2]
 for q,edges in ((v[3],[((23,0),(28,24)),((43,14),(49,14)),((49,14),(49,24))]),(v[4],[((23,0),(23,24)),((43,14),(49,14)),((49,14),(49,24))])):
  for a,b in edges:assert any(min(max(math.dist(a,l[0]),math.dist(b,l[-1])),max(math.dist(a,l[-1]),math.dist(b,l[0])))<.002 for l in q['section']),'actual section edge'
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'actual_step_floor_mm2':floor,'actual_step_wall_mm2':wall,'actual_wedge_slope_area_mm2':wedge,'actual_wedge_slope_deg':math.degrees(math.atan2(5,24)),'actual_material_void_probes':count,'actual_section_loops':[2,2],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А2',designation='СПУРВ.0314',name='Блок с проёмом',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('100','66','24','2×R10','10*','Ц1','Ц2','А–А','Б–Б','Клин: Y=23 при Z=0; Y=28 при Z=24.','А-А: X=51; Б-Б: X=65.'):assert q in txt,('missing text',q)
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
 v=(metrics or {}).get('actual_views') or views(s);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['sharp']+v[2]['silhouette'],E)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[3:],(A,B))]:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==2,'actual hatch clipping'
 for a,b in (((85,119),(285,119)),((58,52),(58,100)),((48,140),(48,272)),((518,255),(518,275))):assert has(a,b,.3),'actual dimension line'
 for tip,bend,end,label in ((T((30-10/math.sqrt(2),33+10/math.sqrt(2))),(120,181),(92,181),'2×R10'),(T((40,49)),(166,154),(197,154),'1'),(T((51,28)),(178,245),(205,245),'2')):
  assert has(tip,bend,.3) and has(bend,end,.3)
  assert any(tstr(q)==label and abs((q['bbox'][0]+q['bbox'][2])/2/U-(bend[0]+end[0])/2)<.5 and abs(q['bbox'][3]/U-bend[1])<7 for q in tr),'actual address leader'
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 for i,row in enumerate([('Ц1','30','33','0–24'),('Ц2','70','33','0–24'),('1 Ступень','32–68','43–49','14–24'),('2 Клин','45–57','23–28','0–24')],1):
  for j,q in enumerate(row):
   cols=(32,105,174,246,320);assert tx((cols[j]+.1,321+9*i,cols[j+1]-.1,330+9*i))==q,('coordinate table',i,j,q)
 def dark(box):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<100 for v in z.samples)
 for q in ((370,180,380,190),(470,186,480,196),(370,263,380,273),(470,269,480,279)):assert dark(q)>100,('actual hatch missing',q)
 for q in ((430,190,435,205),(430,275,435,290)):assert dark(q)==0,('actual void hatch leaked',q)
 assert sum(tstr(q)=='СПУРВ.0314' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':2,'actual_address_leaders':3,'actual_dimension_lines':4,'actual_table_cells':16}
if __name__=='__main__':
 p=ROOT/'SPURV-0314.step';s,m=check_model(p);print('CAD',m['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0314.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['base_l','base_w','base_h','slot_shift_x','slot_shift_y','slot_length','slot_radius','blind_slot','step_shift','step_length','step_width','step_floor','no_step','mirror_step','symmetric_step','no_wedge','wedge_shift','wedge_length','wedge_reach','wedge_reverse','wedge_mirror']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','wrong_section','wrong_depth','wrong_coordinate']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))
