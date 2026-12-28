"""Actual XCAF, three contact areas and independent offset coaxial sleeve geometry."""
import math,json,hashlib,tempfile,csv
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,make_model,read_occurrences,views,closed_loops
from drawing import render,F,T,A,B,E,specification,spec_csv,occurrences_csv
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
REQHASH='7bd3920543216a857e320014e368493faf8754dd90efcfd6e6c07dea70ba1ade'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0304' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def check_model(path):
 check_authority(ROOT/'requirements.json')
 a,d=read_occurrences(path);assert set(d)=={'P1_FRAME','P2_LEFT','P3_RIGHT'},'XCAF ids'
 b,l,r=(d[n].Solids()[0] for n in ('P1_FRAME','P2_LEFT','P3_RIGHT'))
 for s,box,v in ((b,(0,120,0,64,0,65),120*64*10+2*16*64*55-math.pi*(12**2+10**2)*16),(l,(-4,16,4,36,26,58),math.pi*((12**2-7**2)*16+(16**2-7**2)*4)),(r,(104,124,32,52,38,58),math.pi*(10**2-6**2)*20)):
  bb=s.BoundingBox();assert s.isValid() and all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),box)) and near(s.Volume(),v,.003),'actual occurrence bounds/volume'
 for m,n in ((b,l),(b,r),(l,r)):assert m.intersect(n).Volume()<1e-8,'overlap'
 # The actual cylindrical faces retain radius, finite X interval and independent Y/Z axis.
 def cylinder(s,rad,x,X,y,z):
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();dr=c.Axis().Direction();b0=f.BoundingBox()
   if all(near(a,b) for a,b in zip((c.Radius(),loc.Y(),loc.Z(),abs(dr.X()),b0.xmin,b0.xmax),(rad,y,z,1,x,X))):ff.append(f)
  assert len(ff)==1,('addressed cylinder',rad,x,X,y,z);return ff[0]
 fL=cylinder(b,12,0,16,20,42);fR=cylinder(b,10,104,120,42,48)
 lL=cylinder(l,12,0,16,20,42);lI=cylinder(l,7,-4,16,20,42);lF=cylinder(l,16,-4,0,20,42)
 rR=cylinder(r,10,104,124,42,48);rI=cylinder(r,6,104,124,42,48)
 contacts=[]
 for m,n,target in ((b,l,[2*math.pi*12*16,math.pi*(16**2-12**2)]),(b,r,[2*math.pi*10*16]),(l,r,[])):
  values=sorted(f.intersect(g).Area() for f in m.Faces() for g in n.Faces() if f.intersect(g).Area()>1e-4)
  assert len(values)==len(target) and all(near(x,y,.002) for x,y in zip(values,sorted(target))),('actual contacts',values,target);contacts+=values
 count=0
 for theta in range(0,360,10):
  t=math.radians(theta)
  for s,x,y,z,ri,ro in ((l,8,20,42,7,12),(l,-2,20,42,7,16),(r,112,42,48,6,10)):
   for rad in (ri-.05,ri+.05,ro-.05,ro+.05):
    p=cq.Vector(x,y+rad*math.cos(t),z+rad*math.sin(t));assert s.isInside(p,1e-7)==(ri<rad<ro);count+=1
  for x,y,z,rad in ((8,20,42,12),(112,42,48,10)):
   for rr in (rad-.05,rad+.05):
    assert b.isInside(cq.Vector(x,y+rr*math.cos(t),z+rr*math.sin(t)),1e-7)==(rr>rad);count+=1
 v=views(a,d)
 assert [set(q[1]) for q in v[3:]]==[{'P1_FRAME','P2_LEFT'},{'P1_FRAME','P3_RIGHT'}]
 assert all(len(closed_loops(j['section']))==2 for q in v[3:] for j in q[1].values())
 return a,d,{'occurrence_count':3,'definition_count':3,'pair_count':3,'actual_contact_areas_mm2':contacts,'actual_distinct_axis_yz_mm':[[20,42],[42,48]],'actual_cylinders':7,'actual_material_void_probes':count,'actual_section_loops_per_cut':[[2,2],[2,2]],'actual_views':v}
def check_pdf(path,a,d,g=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0304 СБ',name='Рамка со втулками',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('128*','64*','65*','А–А','Б–Б','⌀24','⌀14','⌀20','⌀12','Бурт ⌀32×4','Длина 20','120×64×65'):assert q in txt,('missing text',q)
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
 v=(g or {}).get('actual_views') or views(a,d);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['sharp']+v[2]['silhouette'],E)]+[(q[0]['sharp']+q[0]['silhouette'],fn) for q,fn in zip(v[3:],(A,B))]:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==4,'actual hatch clipping'
 for a0,b0 in (((87,197),(343,197)),((48,222),(48,350)),((380,40),(380,170))):assert has(a0,b0,.3),'actual dimension line'
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 for rows,cols,y in (([('2','20','42','⌀24','⌀14'),('3','42','48','⌀20','⌀12')],(32,60,130,200,275,350),395),([('1','0','120','120×64×65'),('2','-4','16','Бурт ⌀32×4'),('3','104','124','Длина 20')],(32,60,150,240,350),444)):
  for i,row in enumerate(rows,1):
   for j,q in enumerate(row):assert tx((cols[j]+.1,y+9*i,cols[j+1]-.1,y+9*(i+1)))==q,('coordinate table',i,j,q)
 for i,(tip,bend,end) in enumerate(((T((8,58)),(124,211),(145,211)),(T((-2,20)),(59,365),(33,365)),(T((122,42)),(350,365),(378,365))),1):
  assert has(tip,bend,.3) and has(bend,end,.3)
  assert any(tstr(q)==str(i) and abs((q['bbox'][0]+q['bbox'][2])/2/U-(bend[0]+end[0])/2)<.3 and abs(q['bbox'][3]/U-bend[1])<7 for q in tr),'actual position label'
 assert sum(tstr(q)=='СПУРВ.0304 СБ' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':4,'actual_position_leaders':3,'actual_table_cells':22}
def check_spec(path):
 doc=fitz.open(str(path));p=doc[0];assert len(doc)==1
 r=verify_form2(p,'СПУРВ.0304','Рамка со втулками')
 def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
 assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
 for i,(name,qty) in enumerate((('Рамка',1),('Втулка с буртом',1),('Втулка гладкая',1)),1):
  y=60+8*(i-1)
  for x,X,v in ((32,40,str(i)),(40,110,'СПУРВ.0304.00'+str(i)),(110,173,name),(173,183,str(qty)),(183,205,'Не выпущ.')):
   assert txt(x,y,X,y+8)==v,('actual spec cell',i,v,txt(x,y,X,y+8))
 assert txt(20,85,205,252)=='','unexpected specification row'
 return r
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i),n,'СПУРВ.0304.00'+str(i)] for i,names in ((1,['P1_FRAME']),(2,['P2_LEFT']),(3,['P3_RIGHT'])) for n in names] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали','СПУРВ.0304.00'+str(i),n,str(q)] for i,(n,q) in enumerate((('Рамка',1),('Втулка с буртом',1),('Втулка гладкая',1)),1)]
 assert rows==ex,'actual CSV rows'
if __name__=='__main__':
 p=ROOT/'SPURV-0304.step';a,d,g=check_model(p);print('CAD',g['pair_count'],g['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0304.pdf';s=ROOT/'specification.pdf';pdf=check_pdf(f,a,d,g);sp=check_spec(s);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);print('PDF',pdf,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['frame_l','left_hole','right_hole','left_od','left_id','flange_od','right_od','right_id','right_length','left_gap','left_y','left_z','right_x','right_y','right_z','missing_left','missing_right','swap_ids','swapped_parts']:
   make_model(x/'m.step',mut)
   try:check_model(x/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted CAD mutation',mut))
  for mut in ['missing_hatch','wrong_section','wrong_gabarit','wrong_position','wrong_coordinate']:
   render(p,x/'m.pdf',mut,view_data=g['actual_views'])
   try:check_pdf(x/'m.pdf',a,d,g)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted PDF mutation',mut))
  for mut in ['wrong_quantity','fake_solder_standard','form2_wrong_count','form2_org_placeholder']:
   specification(x/'s.pdf',mut)
   try:check_spec(x/'s.pdf')
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted spec mutation',mut))
  render(p,x/'r.pdf',view_data=g['actual_views']);specification(x/'s.pdf');spec_csv(x/'s.csv');occurrences_csv(x/'o.csv')
  assert sha(x/'r.pdf')==sha(f) and sha(x/'s.pdf')==sha(s) and sha(x/'s.csv')==sha(ROOT/'specification.csv') and sha(x/'o.csv')==sha(ROOT/'occurrences.csv'),'exact replay'
 g.pop('actual_views');report={'cad':g,'pdf':pdf,'spec':sp,'negative_count':len(neg),'negatives':neg,'repeat_pdf_spec_csv_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'spec_sha256':sha(s),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('PASS',len(neg))
