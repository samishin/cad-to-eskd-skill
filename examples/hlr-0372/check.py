"""Independent exact source/STEP, actual contour, local rib break and hatch, arrows, dimensions and title checks."""
from geometry import ROOT,R,sha,model,views
from drawing import render
from pathlib import Path
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from cut_arrow_gate import inspect
from center_width_contract import check_a1_centerlines
from pdf_glyph_collision_screen import screen
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
import cadquery as cq
import fitz,math,json,numpy as np,tempfile,sys
U=72/25.4
proof=json.loads((ROOT/'analytic-source-proof.json').read_text())['0372']
def need(x,m):
 if not x:raise AssertionError(m)
def check_model(p):
 need(sha(ROOT/'requirements.json')==proof['raw_sha256'],'source exact');s=cq.importers.importStep(str(p)).val();need(s.isValid() and len(s.Solids())==1,'one valid body');need(abs(s.Volume()-proof['predicted_nominal_volume_mm3'])<1e-6,'analytic volume')
 for w in proof['probes']:need(s.isInside(cq.Vector(*w['xyz']),1e-8)==w['material'],('independent source witness',w))
 # Face geometries: three real cylindrical cut surfaces, their individual radii, axes and finite extents.
 cy=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   z=f._geomAdaptor().Cylinder();p=z.Axis().Location();d=z.Axis().Direction();b=f.BoundingBox();cy.append((float(z.Radius()),(p.X(),p.Y(),p.Z()),(d.X(),d.Y(),d.Z()),(b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)))
 need(len(cy)==3,'three actual cylinder faces')
 for r,ax,c,low,hi in [(4,2,(25,80),0,8),(5,2,(104,16),0,8),(7,1,(51,26),20,26)]:
  idx=[i for i in range(3)if i!=ax];hits=[w for w in cy if abs(w[0]-r)<1e-6 and abs(abs(w[2][ax])-1)<1e-8 and max(abs(w[1][k]-v)for k,v in zip(idx,c))<1e-6 and abs(w[3][ax]-low)<1e-6 and abs(w[3][ax+3]-hi)<1e-6];need(len(hits)==1,'actual cylinder axis/address/finite extent')
 areas=[]
 for i,(ax,v)in enumerate([(1,23),(0,87),(0,51),(1,68)]):
  p0=[0,0,0];d=[0,0,0];p0[ax]=v;d[ax]=1;op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*p0),gp_Dir(*d)),False);op.Build();w=cq.Wire.combine(cq.Shape.cast(op.Shape()).Edges());a=[cq.Face.makeFromWires(x).Area()for x in w];area=max(a)-min(a)if i==0 else sum(a);need(abs(area-proof['predicted_true_material_section_areas_mm2'][i])<1e-6,'true material section area');areas.append(area)
 return s,views(s),{'volume_mm3':s.Volume(),'actual_faces':len(s.Faces()),'independent_physical_material_void_witnesses':len(proof['probes']),'actual_cylinder_witnesses':cy,'actual_four_material_section_areas_mm2':areas}
# Independent fixed input-authority mappings, not renderer variables.
FNS=(lambda p:(80+2*p[0],140-2*p[1]),lambda p:(80+2*p[0],370-2*p[1]),lambda p:(690+2*p[0],112-2*p[1]),lambda p:(450+2*p[0],225-2*p[1]),lambda p:(80+2*p[0],548-2*p[1]),lambda p:(690+2*p[0],449-2*p[1]))
# Pure source actual plane witness; direction points toward observation (-Y/-X) in actual plan.
MARKS=[]
for lab,y in [('А',324),('Г',234)]:MARKS.extend([((68,y),(0,1),(-1,0),lab,(59,y-10)),((332,y),(0,1),(1,0),lab,(344,y-10))])
for lab,x in [('Б',254),('В',182)]:MARKS.extend([((x,178),(-1,0),(0,-1),lab,(x+15,172)),((x,382),(-1,0),(0,1),lab,(x+15,390))])
LA=[(-59,18),(-57.8,17.4),(-55.5,18.1),(-53,17.2),(-50,18),(-47,17.4),(-43,18.1),(-42.4,21),(-43.1,24),(-42.4,27),(-43,30),(-42.4,34),(-45,35),(-48,34.4),(-51,35),(-54,34.4),(-57,35),(-59,34.2),(-58.5,31),(-59,28),(-58.5,25),(-59,22),(-59,18)]
LB=[(63.8,35),(64.3,32),(63.7,30),(64.3,27),(65.5,26.8),(67.5,27.2),(69.5,26.7),(72.3,27.3),(72,30),(72.6,32),(72.2,35)]
def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one A1');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation']);paths=p.get_drawings();need(all(q.get('color')in(None,(0.,0.,0.)) and q.get('fill')in(None,(0.,0.,0.))for q in paths),'no overpaint masking')
  bins={};tr=p.get_texttrace()
  for dr in paths:
   w=(dr.get('width')or 0)/U
   if dr['type']!='s':continue
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    for x,y in [(a,b),(b,a)]:bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def has(a,b,w):return any(abs(z-w)<.005 and math.dist(a,x)<.032 and math.dist(b,y)<.032 for dx in(-1,0,1)for dy in(-1,0,1)for x,y,z in bins.get((round(a[0]*10)+dx,round(a[1]*10)+dy),[]))
  pix=p.get_pixmap(dpi=300,colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride));scale=300/25.4
  def dark(a):x,y=[round(c*scale-.5)for c in a];return im[y-1:y+2,x-1:x+2].min()<140
  def seg(a,b,w):
   need(has(a,b,w),('actual fixed vector segment',a,b,w));n=max(1,math.ceil(math.dist(a,b)/.5));need(all(dark(tuple(x+(y-x)*(i+.5)/n for x,y in zip(a,b)))for i in range(n)),'actual contour or boundary raster');return n
  def text(t,x,y):
   hits=[q for q in tr if ''.join(chr(c[0])for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<1.9 and abs(q['chars'][0][2][1]/U-y)<.15];need(len(hits)==1,('addressed label',t,x,y))
  total=0;rears=[]
  for i,(g,fn)in enumerate(zip(gs,FNS)):
   src=g if i<2 else g['full'];n=0;sc=[]
   if i>=2:sc=[(a,b)for row in g['section']for a,b in zip(row,row[1:])]
   for row in src['sharp']+src['silhouette']:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     total+=seg(fn(a),fn(b),.6)
     if i>=2 and not any(min(max(math.dist(a,x),math.dist(b,y)),max(math.dist(a,y),math.dist(b,x)))<1e-5 for x,y in sc):n+=1
   if i>=2:rears.append(n)
  for j,poly in enumerate([LA,LB]):
   for a,b in zip(poly,poly[1:]):seg(FNS[j+2](a),FNS[j+2](b),.3)
  cuts=[]
  for t,d,o,lab,loc in MARKS:
   sign=1 if sum(a*b for a,b in zip((-d[1],d[0]),o))>0 else -1;r,k=inspect(p,{'id':str(t),'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':.3,'tick_width_mm':.8,'near_tick_end_sign':sign});need(not r['issues'] and len(k)==3,('cut physical',r['issues']));need(abs(r['tick_length_mm']-8.2)<.002 and abs(r['tick_tip_offset_mm']-2.5)<.002,'full cut paper length and outward offset');text(lab,*loc);cuts.append(r)
  for lab,x,y in [('А-А',570,16),('Б-Б',475,142),('В-В',170,457),('Г-Г',570,352)]:text(lab,x,y)
  # actual dimensions at physical paper widths (2:1), exact nominal text counted separately
  for a,b,y,label in [(80,320,154,'120'),(104,200,43,'48'),(164,200,28,'18'),(80,104,111,'12'),(80,130,410,'25'),(80,288,432,'104'),(120,132,453,'6'),(246,262,200,'8'),(80,246,446,'83'),(588,690,125,'51'),(520,606,137,'43'),(576,606,147,'15'),(450,520,241,'35'),(580,592,165,'6'),(450,580,120,'65')]:
   seg((a,y),(b,y),.3);text(label,(a+b)/2,y-1.6);need(abs((b-a)/2-float(label))<1e-8,'paper scale and nominal')
  for x,a,b,label in [(48,124,140,'8'),(352,56,124,'34'),(42,190,370,'90'),(362,210,370,'80'),(362,338,370,'16'),(32,330,370,'20'),(706,60,112,'26'),(632,155,209,'27'),(650,155,169,'7')]:
   seg((x,a),(x,b),.3);need(abs((b-a)/2-float(label))<1e-8 and any(''.join(chr(c[0])for c in t['chars'])==label and abs((t['bbox'][1]+t['bbox'][3])/2/U-(a+b)/2)<1.9 and abs(t['chars'][0][2][0]/U-(x-1.8))<.15 for t in tr),('vertical nominal and physical size',label))
  for label,x,y in [('⌀14',540.5,33.5),('⌀8',164.5,180.5),('⌀10',250,308.5)]:text(label,x,y)
  a1_centers=check_a1_centerlines(p)
  # raster actual diagonal hatch: sample exact k=x+y=4n, offset .55mm across line.
  # Selected rectangles independently chosen inside true material/specified local boundary and away from dim lines.
  rois=[('A_base',(470,99,500,108),True),('A_local_top',(584,43.5,592,45.4),True),('A_local_bottom',(584,75.2,592,76.4),True),('A_rib_unhatched',(576,33,600,39),False),('A_cylinder_void',(579,53,584,58),False),('B_base',(470,212,505,222),True),('B_local_floor',(582,169.55,590,170.35),True),('B_rib_unhatched',(564,185,603,202),False),('B_notch_void',(582,156.3,590,158.7),False),('C_lower_material',(121,512,131,527),True),('C_upper_material',(121,465,131,481),True),('C_cylinder_void',(121,487,131,499),False),('D_transverse_material',(510,399,523,431),True),('D_open_notch_void',(511,383,523,391),False),('D_rear_A_unhatched',(578,373,599,380),False)]
  hatch=[]
  for name,box,expect in rois:
   x0,y0,x1,y1=box;px=p.get_pixmap(dpi=600,clip=fitz.Rect(*(v*U for v in box)),colorspace=fitz.csGRAY,alpha=False);arr=np.frombuffer(px.samples_mv,dtype=np.uint8).reshape((px.height,px.stride));sc=600/25.4;X,Y=np.meshgrid((px.x+np.arange(px.width)+.5)/sc,(px.y+np.arange(px.height)+.5)/sc);inside=(X>x0+.15)&(X<x1-.15)&(Y>y0+.15)&(Y<y1-.15);on=inside&(abs((X+Y+2)%4-2)<.12);off=inside&(abs((X+Y+2)%4-2)>.65);n=int(on.sum());need(n>20,('enough physical hatch samples',name));fr=float((arr[on]<140).mean());offfr=float((arr[off]<140).mean());need((fr>.68 and offfr<.2)if expect else fr<.02,('addressed hatch/material/void',name,fr,offfr));hatch.append({'id':name,'expected_hatch':expect,'on_lattice_dark_fraction':fr,'off_lattice_dark_fraction':offfr,'samples':n})
  result={'actual_contour_raster_samples':total,'actual_full_cut_rear_segment_candidates':rears,'actual_hatch_regions':hatch,'actual_cut_roles':cuts,'a1_centerline_width_receipt':a1_centers,'aux':aux}
 if glyph:
  g=screen(path);need(g['state']=='NO_SELECTED_INK_OVERLAP',g);result['glyph_screen']=g
 return result

def main():
 p=ROOT/'SPURV-0372.step';f=ROOT/'SPURV-0372.pdf';s,g,cad=check_model(p);print('CAD PASS',cad,flush=True);pdf=check_pdf(f,s,g,True);print('LIGHT PASS',pdf['actual_hatch_regions'],flush=True)
 if '--light'in sys.argv:return
 neg=[];equal=[]
 def reject(label,fn):
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:print('REJECT',label,str(e)[:200],flush=True);neg.append({'mutation':label,'reason':str(e)[:500]});return
  raise AssertionError('FALSE PASS '+label)
 with tempfile.TemporaryDirectory()as td:
  td=Path(td)
  for m in ['base_shift','base_radius','A_shift','B_shift','A_thin','A_radius','A_blind','A_hole_shift','B_closed','B_notch_shift']:
   b=td/'bad.step';model(b,m)
   if m in ('base_shift','A_shift','B_shift','A_hole_shift','B_notch_shift'):
    v=cq.importers.importStep(str(b)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal volume');equal.append((m,v-s.Volume()))
   reject(m,lambda:check_model(b))
  for m in ['reverse_A','wrong_outside','short_tick','wrong_caption','wrong_hole_size','unhatched_local_A','full_rib_hatch','missing_break_A','missing_transverse_C','rear_missing_B','undersize_A1_centers']:
   b=td/'bad.pdf';render(p,b,m);reject(m,lambda:check_pdf(b,s,g))
  for m,box in [('mask_cut',(67.5,327,68.5,329)),('mask_local_break',(586,41,590,45)),('mask_actual_contour',(100,547,110,549)),('mask_field26',(22,6,88,18))]:
   b=td/'bad.pdf'
   with fitz.open(f)as doc:doc[0].draw_rect(fitz.Rect(*(x*U for x in box)),fill=(1,1,1),color=None,overlay=True);doc.save(b,no_new_id=True)
   reject(m,lambda:check_pdf(b,s,g))
  b=td/'repeat.pdf';render(p,b);need(sha(b)==sha(f),'exact PDF repeat')
 report={'status':'educational_verified_only','designation':R['designation'],'manufacturing_release_allowed':False,'counts_toward_target':False,'cad':cad,'pdf':pdf,'negative_count':len(neg),'rejected_negatives':neg,'actual_equal_volume_negative_deltas':equal,'exact_pdf_replay':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'raw_authority_sha256':sha(ROOT/'requirements.json')};(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
