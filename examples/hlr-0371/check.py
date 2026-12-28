"""Actual civil educational disk: independent geometry, sector addresses and physical PDF."""
from pathlib import Path
import math,json,hashlib,tempfile,subprocess,re,sys
import fitz,cadquery as cq,numpy as np
from geometry import ROOT,R,V,read_model,make_model,views,outer
from section_geometry import closed_loops
import drawing as dr
from sheet_style import U
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
from pdf_checks import PDF
from centerlines import center_segments,check_cross,check_raster_cross
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='7d08dfca579c8e507b34952255d0f3ea0904532ec30e9206739e65877276b77d'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());assert sha(path)==REQHASH==sha(ROOT/'source-requirements.json'),'exact authored source'
 assert r['designation']=='СПУРВ.0371' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values()),'no inferred material/tolerance/function'
def pxyz(r,a,z):
 t=math.radians(a);return (r*math.cos(t),r*math.sin(t),z)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0371'];assert ref['raw_sha256']==REQHASH
 assert near(s.Volume(),ref['predicted_nominal_volume_mm3'],.001),'independent analytical volume'
 bb=s.BoundingBox();assert all(near(v,w) for v,w in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-50,46,-50,50,0,16))),'actual clipped extent'
 cyl=[];plane=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();b=f.BoundingBox();loc=c.Location().Coord();axis=c.Axis().Direction().Coord();assert near(loc[0],0) and near(loc[1],0) and near(abs(axis[2]),1),'actual center and vertical axis'
   cyl.append({'radius':c.Radius(),'center_xy':loc[:2],'axis':axis,'z_extent':[b.zmin,b.zmax],'area':f.Area(),'vertices':[v.toTuple() for v in f.Vertices()]})
  else:
   assert f.geomType()=='PLANE','actual analytic circle or plane only'
   plane.append({'normal':f.normalAt().toTuple(),'center':f.Center().toTuple(),'area':f.Area(),'vertices':[v.toTuple() for v in f.Vertices()]})
 assert len(cyl)==8 and len(plane)==11,'actual eight analytic cylindrical faces and eleven planes'
 # Outer clip has exact x=46 chord, authentic analytic cylinder not faceting.
 y=math.sqrt(50**2-46**2)
 def target_plane(name,normal,area,vertices):
  ff=[q for q in plane if math.dist(q['normal'],normal)<.001 and near(q['area'],area,.001) and all(any(math.dist(v,w)<.001 for w in q['vertices']) for v in vertices)]
  assert len(ff)==1,('actual planar address/vertices/area',name);ff[0]['source_address']=name
 target_plane('flat_x46',(1,0,0),2*y*16,[(46,-y,0),(46,y,0),(46,-y,16),(46,y,16)])
 for r,v,name in [(50,16*50*(2*math.pi-2*math.acos(46/50)),'outer'),(10,16*2*math.pi*10,'bore')]:
  ff=[q for q in cyl if near(q['radius'],r) and near(q['area'],v,.001) and all(near(a,b) for a,b in zip(q['z_extent'],[0,16]))];assert len(ff)==1;ff[0]['source_address']=name
 # Independent sector radius + angular endpoints + projected radial plane normals; no constructor parameter table.
 specs=[('P',20,32,20,100,11,16),('Q',26,38,60,145,0,7),('W',22,36,200,245,0,16)]
 for n,r0,r1,a0,a1,z0,z1 in specs:
  for tag,r in [('inner',r0),('outer',r1)]:
   ff=[q for q in cyl if near(q['radius'],r) and near(q['area'],r*math.radians(a1-a0)*(z1-z0),.001) and all(near(a,b) for a,b in zip(q['z_extent'],[z0,z1]))]
   assert len(ff)==1,('actual cylindrical radius/height/angle',n,tag)
   vs=[pxyz(r,a,z) for a in (a0,a1) for z in (z0,z1)]
   assert len(ff[0]['vertices'])==4 and all(any(math.dist(v,w)<.001 for w in ff[0]['vertices']) for v in vs),'actual angular boundaries'
   ff[0]['source_address']=n+'_'+tag
  for a,sign,tag in [(a0,1,'start'),(a1,-1,'end')]:
   th=math.radians(a);normal=(-math.sin(th)*sign,math.cos(th)*sign,0)
   target_plane(n+'_'+tag,normal,(r1-r0)*(z1-z0),[pxyz(r,a,z) for r in (r0,r1) for z in (z0,z1)])
  if n!='W':
   z=z0 if n=='P' else z1;normal=(0,0,1 if n=='P' else -1);area=math.pi*(r1*r1-r0*r0)*(a1-a0)/360
   target_plane(n+'_floor',normal,area,[pxyz(r,a,z) for r in (r0,r1) for a in (a0,a1)])
 solids=outer().cut(s).clean().Solids();assert len(solids)==4,'four real independent void components'
 void=[]
 for name,p,vol in [('bore',(0,0,8),math.pi*100*16),('P',pxyz(25,70,14),math.pi*(32**2-20**2)*80/360*5),('Q',pxyz(30,90,3),math.pi*(38**2-26**2)*85/360*7),('W',pxyz(30,220,8),math.pi*(36**2-22**2)*45/360*16)]:
  q=[v for v in solids if v.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),vol,.001),'actual independent component address/volume';void.append({'address':name,'volume_mm3':q[0].Volume()})
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('actual direct source probe',q['id'],q['xyz']);count+=1
 # Additional physical web at four interior shared-projection radial/angle addresses.
 for r,a in [(27,65),(31,65),(27,95),(31,95)]:
  for z,w in [(6.9,False),(7.1,True),(9,True),(10.9,True),(11.1,False)]:
   assert s.isInside(V(*pxyz(r,a,z)),1e-7)==w,'actual retained four-mm web, no communicating void';count+=1
 gg=views(s);sections={}
 for k,az,v in [('A',80,1136),('B',222.5,996)]:
  loops=closed_loops(gg[k]['section']);actual=sum(abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(l,l[1:]+l[:1]))/2) for l in loops)
  assert near(actual,v,.001),'actual independent oblique section area';sections[k]={'azimuth_deg':az,'actual_material_area_mm2':actual,'closed_material_loops':len(loops)}
 return s,gg,{'actual_volume_mm3':s.Volume(),'actual_independent_voids':void,'actual_analytic_cylinders':cyl,'actual_addressed_planes':plane,'actual_material_void_probes':count,'actual_separating_web_mm':4,'actual_section_areas':sections,'no_operational_claim':True}
def text_physical(path,authority,selector):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(authority,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(authority) as old,fitz.open(path) as act,fitz.open(x/'text.pdf') as glyph:
   p=act[0];g=glyph[0];text=lambda q:''.join(chr(c[0]) for c in q['chars'])
   refs=[q for q in old[0].get_texttrace() if selector(q,text(q))];now=[q for q in p.get_texttrace() if selector(q,text(q))]
   assert [text(q) for q in refs]==[text(q) for q in now] and refs,'selected actual text roles'
   count=0
   for t in refs:
    box=fitz.Rect(t['bbox']);k,A=raster_layer(g,box,600);l,B=raster_layer(p,box,600);assert k==l
    ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),('selected actual glyph masked',text(t));count+=1
   return count
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in ('F','T','L'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B'):p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1))
 for tx,xy in [('Г',(210,27)),('Д',(610,27)),('А–А',(210,382)),('Б–Б',(610,382))]:p.label(tx,*xy)
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  theta=(80,80,222.5,222.5)[i];flip=i%2;rad=math.radians(theta+180*flip)
  assert math.dist(tip,(210+116*math.cos(rad),160-116*math.sin(rad)))<.001 and math.dist(d,(math.cos(math.radians(theta-90)),-math.sin(math.radians(theta-90))))<.001,'actual addressed section direction'
  p.mark(tip,d,o,lab,anchor)
 for tip,d,lab,anchor in dr.VIEW_ARROWS:
  assert p.has(dr.add(tip,d,-14),tip,.3),'view arrow stem'
  p.tri(tip,d,5.2,5.2*math.tan(math.radians(9)));p.label(lab,*anchor)
 for xy in [(210,160),(610,160)]:
  check_cross(p.p,xy,radius=1.5)
  if physical:check_raster_cross(p.p,xy)
 for a,b in [((210,304),(210,344)),((210,388),(210,429)),((610,388),(610,429))]:
  for c,e in center_segments(a,b):assert p.has(c,e,.3),'actual axial role';p.dense(c,e)
 p.label('+X',326,158);p.label('+X',726,158)
 p.vd(95,60,260,'⌀100');p.hd(210,302,358,'46');p.vd(322,308,340,'16');p.vd(158,393,403,'5');p.vd(145,411,425,'7');p.vd(95,403,411,'4*')
 def distpt(p,a,b):
  dx,dy=b[0]-a[0],b[1]-a[1];t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy);t=max(0,min(1,t));return math.dist(p,(a[0]+t*dx,a[1]+t*dy))
 want=[('P_inner',20,50,'T'),('P_outer',32,92,'T'),('W_inner',22,210,'T'),('W_outer',36,240,'T'),('Q_inner',26,80,'L'),('Q_outer',38,128,'L'),('bore',10,-20,'T')]
 for (ident,a,b,c,lab),(name,r,az,k) in zip(dr.LEADS,want):
  xy=pxyz(r,az,0)[:2];xy=(xy[0],-xy[1]) if k=='L' else xy;fn=dr.MAP[k]
  assert ident==name and math.dist(a,fn(xy))<.001 and min(distpt(xy,v,w) for v,w in dr.segments(gs[k],('sharp','silhouette')))<.003,'actual addressed radius leader on true contour'
  p.leader(a,b,c,lab)
 for i,row in enumerate(dr.ROWS):
  for j,t in enumerate(row):p.label(t,(dr.COLS[j]+dr.COLS[j+1])/2,468+11*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,488+7*i)
 p.left_text('Углы от +X против часовой стрелки при взгляде Г.',50,517)
 p.left_text('На виде Д координаты Y зеркальны относительно X.',50,525)
 # Actual selected hatch and void evidence, section A web material (r29,z9) between true blind cavities.
 for fn,xy in [(dr.A,(-29,9)),(dr.A,(-40,8)),(dr.B,(-40,8)),(dr.B,(40,8))]:
  pt=fn(xy);q=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.2,pt[1]-1.2,pt[0]+1.2,pt[1]+1.2)]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>4,'actual hatch material'
 for fn,xy in [(dr.A,(-24,14)),(dr.A,(-32,3)),(dr.B,(-30,8)),(dr.B,(25,14)),(dr.A,(4,8))]:assert not p.raster(*fn(xy),.2),('actual section void',xy)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','Г','Д','А–А','Б–Б') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('⌀100','46','16','5','7','4*')]
 assert len(roles)==10 and len(dims)==6 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'selected font ratio'
 rear=0
 for k in ('A','B'):
  for a,b in dr.segments(gs[k]['full'],('sharp','silhouette')):
   mid=tuple((x+y)/2 for x,y in zip(a,b))
   if min(distpt(mid,v,w) for v,w in dr.segments(gs[k],('section',)))>.03:rear+=1
 assert rear>0,'actual full section rear geometry distinct'
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_rear_only_contours':rear,'actual_hatch_clips':2,'actual_hatch_void_probes':9,'actual_cut_marks':4,'actual_cut_stroke_width_mm':.8,'actual_cut_stroke_length_mm':8,'actual_tip_from_outer_end_mm':2.5,'actual_cut_minimum_clearance_mm':10.5,'actual_view_direction_arrows':2,'actual_addressed_radius_arrows':7,'actual_directed_arrows':25,'actual_angle_table_cells':16,'selected_label_digit_font_ratio':2};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/'SPURV-0371.pdf',lambda q,t:t in ('⌀100','46','16','5','7','4*','А–А','Б–Б','20°','100°','60°','145°','200°','245°') or t in [x[-1] for x in dr.LEADS])
 return out
if __name__=='__main__':
 p=ROOT/'SPURV-0371.step';f=ROOT/'SPURV-0371.pdf';s,gs,g=check_model(p);print('CAD PASS',g['actual_material_void_probes'],g['actual_section_areas'],flush=True)
 pdf=check_pdf(f,s,gs,g);print('PDF PASS',pdf,flush=True)
 glyph=review(f);assert not glyph['findings'],glyph['findings']
 if '--light' in sys.argv:sys.exit(0)
 neg=[];equal=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['outer_radius','mirror_flat','no_flat','center_radius','mirror_PQ','Q_shift','Q_connect','P_through','W_blind','P_radius','W_shift','P_angle','Q_radius','P_chord','no_W']:
   make_model(x/'m.step',mut)
   if mut in ('mirror_flat','mirror_PQ','Q_shift','W_shift'):
    vv=read_model(x/'m.step').Volume();assert near(vv,g['actual_volume_mm3'],.002),('actual equal volume',mut);equal.append({'mutation':mut,'actual_volume_mm3':vv})
   reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['wrong_lower','wrong_B_plane','wrong_scale','missing_hatch','section_only','wrong_label','reverse_A','short_cut','wrong_view_arrow','missing_axes','wrong_dia','wrong_web','wrong_radius0','wrong_radius4','wrong_angle','old_W_leader']:
   dr.render(p,x/'m.pdf',mut);reject(mut,lambda:check_pdf(x/'m.pdf',s,gs,g,physical=False))
  for key,val in [('designation','СПУРВ.0370'),('revision','02'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[key]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+key,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   tip,d,*_=dr.MARKS[0];tx,ty=dr.add(tip,d,-2.6);doc[0].draw_rect(fitz.Rect((tx-.8)*U,(ty-.8)*U,(tx+.8)*U,(ty+.8)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_arrow.pdf')
  def mask_arrow():
   pp=PDF(x/'mask_arrow.pdf',True);pp.mark(*dr.MARKS[0]);pp.close()
  reject('masked_actual_A_arrow',mask_arrow)
  with fitz.open(f) as doc:
   tr=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])=='145°');doc[0].draw_rect(fitz.Rect(tr['chars'][1][3]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_glyph.pdf')
  reject('masked_actual_Q_angle_digit',lambda:text_physical(x/'mask_glyph.pdf',f,lambda q,t:t=='145°'))
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'repeat.step')],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized STEP exact replay'
  ss,v,g0=check_model(x/'repeat.step');assert g0==g
  dr.render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f),'exact PDF repeat'
 glyph['pdf_sha256']=sha(f);(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'glyph_audit':glyph,'negatives':neg,'equal_volume_address_mutations':equal,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
