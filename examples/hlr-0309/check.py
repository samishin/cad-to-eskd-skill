"""Independent circular segment geometry, actual address topology and PDF checks."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,A,B,E
from paper_form1_layout import verify_form1
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='9db280c19305cc4dbee01bc89315b43908408a7bb49d739145e3e68a4dfb7c39'
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0309' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def lens(r,R,d):
 return r*r*math.acos((d*d+r*r-R*R)/(2*d*r))+R*R*math.acos((d*d+R*R-r*r)/(2*d*R))-.5*math.sqrt((-d+r+R)*(d+r-R)*(d-r+R)*(d+r+R))
def check_model(path):
 check_authority(ROOT/'requirements.json')
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'actual solid'
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-50,50,-50,50,0,36))),'bounds'
 cap=lens(15,18,9);top=math.pi*(26**2-18**2)-math.pi*15**2+cap;bot=math.pi*(32**2-24**2);vol=math.pi*(50**2-15**2)*36-top*12-bot*8
 assert near(s.Volume(),vol,.003),('independent volume',s.Volume(),vol)
 cy=[f for f in s.Faces() if f.geomType()=='CYLINDER'];pl=[f for f in s.Faces() if f.geomType()=='PLANE'];assert len(cy)==6 and len(pl)==6
 angle_inner=2*math.pi-2*math.acos((18**2+9**2-15**2)/(2*18*9))
 omitted_bore=2*math.acos((18**2-15**2-9**2)/(2*15*9))
 for rad,x,y,z0,z1,area in [(50,0,0,0,36,2*math.pi*50*36),(26,9,0,24,36,2*math.pi*26*12),(18,9,0,24,36,angle_inner*18*12),(15,0,0,0,36,2*math.pi*15*36-omitted_bore*15*12),(32,-7,0,0,8,2*math.pi*32*8),(24,-7,0,0,8,2*math.pi*24*8)]:
  ff=[]
  for f in cy:
   c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();dr=c.Axis().Direction();b0=f.BoundingBox()
   if all(near(a,b) for a,b in zip((c.Radius(),loc.X(),loc.Y(),abs(dr.Z()),b0.zmin,b0.zmax),(rad,x,y,1,z0,z1))) and near(f.Area(),area,.003):ff.append(f)
  assert len(ff)==1,('addressed actual cylinder',rad,x,y,z0,z1,area)
 for z,area in ((24,top),(8,bot)):
  assert sum(near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z) and near(f.Area(),area,.003) for f in pl)==1,('actual pocket floor',z,area)
 count=0
 def test(x,y,z):
  nonlocal count
  r=math.hypot(x,y);t=math.hypot(x-9,y);b=math.hypot(x+7,y)
  if min(abs(r-15),abs(r-50),abs(t-18),abs(t-26),abs(b-24),abs(b-32))<1e-5:return
  want=r<50 and r>15 and not (z>24 and 18<t<26) and not(z<8 and 24<b<32)
  assert s.isInside(cq.Vector(x,y,z),1e-7)==want,('actual material/void',x,y,z,want);count+=1
 for angle in range(0,360,5):
  t=math.radians(angle)
  for c,radii in ((0,(14.95,15.05,49.95,50.05)),(9,(17.95,18.05,25.95,26.05)),(-7,(23.95,24.05,31.95,32.05))):
   for r in radii:
    x,y=c+r*math.cos(t),r*math.sin(t)
    for z in (4,7.95,8.05,20,23.95,24.05,30,35.95):test(x,y,z)
 # Physical top pocket reaches axial bore on negative X; bottom stays outside bore clearance.
 for x in (-20,-15.05,-14.95,15.05,16.9,17.1):
  for z in (4,30):test(x,0,z)
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[3:]]==[2,3]
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'actual_top_floor_area_mm2':top,'actual_bottom_floor_area_mm2':bot,'actual_bore_missing_angle_deg':math.degrees(omitted_bore),'actual_bore_inner_wall_surviving_angle_deg':math.degrees(angle_inner),'actual_cylinders':6,'actual_material_void_probes':count,'actual_section_loops':[2,3],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0309',name='Кольцо с карманами',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('⌀100','36','⌀30','⌀36','⌀52','⌀48','⌀64','12','8','9','7','А–А','Б–Б','В','сообщается с осевым проходом.','с осевым проходом не сообщается.'):assert q in txt,('missing text',q)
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
 for a,b in (((75,166),(275,166)),((55,73),(55,145)),((778,73),(778,97)),((778,129),(778,145)),((170,188),(198,188)),((396,261),(420,261))):assert has(a,b,.3),'actual dimension line'
 for tip,bend,end,label in ((T((0,-15)),(135,365),(96,365),'⌀30'),(T((27,0)),(288,272),(325,272),'⌀36'),(T((9,26)),(226,227),(264,227),'⌀52'),(E((17,0)),(505,171),(540,171),'⌀48'),(E((-7,32)),(340,55),(305,55),'⌀64')):
  assert has(tip,bend,.3) and has(bend,end,.3)
  assert any(tstr(q)==label and abs((q['bbox'][0]+q['bbox'][2])/2/U-(bend[0]+end[0])/2)<.5 and abs(q['bbox'][3]/U-bend[1])<7 for q in tr),'actual diameter address'
 def dark(box):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<100 for v in z.samples)
 for q in ((560,105,570,120),(460,335,470,350),(541,405,547,412)):assert dark(q)>100,('actual hatch missing',q)
 for q in ((642,110,647,120),(512,402,517,408)):assert dark(q)==0,('actual void hatch leaked',q)
 assert sum(tstr(q)=='СПУРВ.0309' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':2,'actual_diameter_leaders':5,'actual_dimension_lines':6}
if __name__=='__main__':
 p=ROOT/'SPURV-0309.step';s,m=check_model(p);print('CAD',m['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0309.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['height','radius','bore','mirror_top','mirror_bottom','top_x','bottom_x','top_y','bottom_y','top_inner','top_outer','bottom_inner','bottom_outer','top_depth','bottom_depth','top_isolate','bottom_communicate','missing_bottom','through_pocket']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','wrong_section','wrong_depth']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))
