"""Independent exact conic, geometry and PDF witness for educational housing."""
from pathlib import Path
import math,re,hashlib,json,tempfile,io,itertools
from collections import Counter
import cadquery as cq,fitz
from fontTools.ttLib import TTFont
from OCP.Geom import Geom_SurfaceOfLinearExtrusion,Geom_Parabola
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,B,C,front,top,U,NAME,ROWS,NOTES
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'one transfer root';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one valid solid'
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,112,0,76,0,43)),'bounds'
 assert len(s.Faces())==31,'face count'
 q=math.pi;cy=[];cones=[];para=[];planes=[]
 for f in s.Faces():
  a=f._geomAdaptor();b=f.BoundingBox();g=f.geomType();area=f.Area()
  if g=='CYLINDER':
   c=a.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'cylinder direction'
   cy.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,area))
  elif g=='CONE':
   c=a.Cone();d=c.Axis().Direction();ap=c.Apex();assert abs(d.Z())>.999999,'cone direction'
   cones.append((abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax,area))
  elif g=='EXTRUSION':
   assert isinstance(a,Geom_SurfaceOfLinearExtrusion),'analytic extrusion type'
   crv=a.BasisCurve();assert isinstance(crv,Geom_Parabola),'exact parabola; no fitted spline'
   pos=crv.Position();para.append((crv.Focal(),*pos.Location().Coord(),*pos.XDirection().Coord(),*pos.YDirection().Coord(),abs(a.Direction().Y()),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,area))
  elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,area))
  else:raise AssertionError('unsupported surface '+g)
 expect_cy=[];expect_co=[];holevoid=0
 for x,y,z,r,depth in ((17,24,40,4,12),(17,52,40,4,12),(95,24,43,5,16),(95,52,43,5,16)):
  z0=z-depth;hh=r/math.tan(math.radians(59));ch=.5
  expect_cy.append((r,x,y,z0,z-ch,2*q*r*(depth-ch)))
  expect_co += [(45,x,y,z-ch-r,z-ch,z,q*(2*r+ch)*ch*math.sqrt(2)),(59,x,y,z0-hh,z0-hh,z0,q*r*math.hypot(r,hh))]
  holevoid+=q*r*r*depth+q*r*r*hh/3+q*ch*(r*r+r*(r+ch)+(r+ch)**2)/3-q*ch*r*r
 assert match(cy,expect_cy),'four cylinder geometry addresses'
 assert match(cones,expect_co),'four entry chamfers and four drill tips'
 length=24*math.sqrt(1+(24/16)**2)+16*math.asinh(24/16)
 assert match(para,[(8,56,12,18,0,0,1,1,0,0,1,32,80,12,64,18,36,length*52)]),'true parabolic extrusion vertex, axes, focal, area and limits'
 P=[(0,0,0,76,0,36,76*36),(0,112,0,0,0,36,112*36),(0,112,0,76,36,36,112*76-2*22*52-48*52),(0,112,76,76,0,36,112*36),(0,112,0,76,0,0,112*76),(112,112,0,76,0,36,76*36),
 (6,6,12,64,36,40,52*4),(6,28,64,64,36,40,22*4),(6,28,12,12,36,40,22*4),(28,28,12,64,36,40,52*4),
 (32,80,12,12,18,36,576),(32,80,64,64,18,36,576),
 (84,84,12,64,36,43,52*7),(84,106,64,64,36,43,22*7),(84,106,12,12,36,43,22*7),(106,106,12,64,36,43,52*7),
 (6,28,12,64,40,40,22*52-2*q*4.5**2),(84,106,12,64,43,43,22*52-2*q*5.5**2)]
 assert match(planes,P),'all plane bounds and analytical areas'
 vv=112*76*36+22*52*(4+7)-52*576-holevoid
 assert abs(s.Volume()-vv)<1e-4,('independent volume',s.Volume(),vv)
 # independent normal/radial probes; equation must hold along the complete length.
 count=0
 for x in range(34,80,2):
  z=18+(x-56)**2/32
  for y in (13,24,38,52,63):
   for dz,m in ((-.1,True),(.1,False)):
    assert s.isInside(cq.Vector(x,y,z+dz),1e-6)==m,('parabolic material/void',x,y,z,dz)
    count+=1
 for x,y,z,r,depth in ((17,24,40,4,12),(17,52,40,4,12),(95,24,43,5,16),(95,52,43,5,16)):
  tip=z-depth-r/math.tan(math.radians(59))
  for zz,val in ((tip-.1,True),(tip+.1,False),(z-depth+.1,False)):
   assert s.isInside(cq.Vector(x,y,zz),1e-6)==val,('blind bore tip',x,y,zz)
 for p,mat in [((56,11,30),True),((56,13,30),False),((56,63,30),False),((56,65,30),True),((10,20,39),True),((90,20,42),True)]:
  assert s.isInside(cq.Vector(*p),1e-6)==mat,('end wall or land',p)
 return s,{'bbox_mm':[0,112,0,76,0,43],'volume_mm3':s.Volume(),'analytic_volume_mm3':vv,'cylinders':cy,'cones':cones,'parabola':para,'planes':planes,'parabolic_material_void_probes':count,'manufacturing_release_allowed':False}
REQHASH='eb1978a6a8f5d62334b9ce0159b98791cd533bd7a7bf30c62f8b53ee96dec43e'
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def glyph_witness(page,pix,rect,text=None):
 # Actual embedded glyph outlines prevent a nearby shelf or grid from making
 # a fully white-masked text bbox look nonblank. Horizontal text only here.
 chosen=[];buf=pix.samples_mv;scale=2
 fontref=[f for f in page.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
 font=TTFont(io.BytesIO(page.parent.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
 for tr in page.get_texttrace():
  st=''.join(chr(c[0]) for c in tr['chars']);x0,y0,x1,y1=[v/U for v in tr['bbox']];cx=(x0+x1)/2;cy=(y0+y1)/2
  if rect[0]<cx<rect[2] and rect[1]<cy<rect[3] and (text is None or st==text):
   assert tr['dir']==(1.,0.)
   for c in tr['chars']:
    if chr(c[0]).strip():
     gl=font['glyf'][order[c[1]]];k=tr['size']/upm;ox,oy=c[2]
     aa,bb,dd,ee=(ox+gl.xMin*k,oy-gl.yMax*k,ox+gl.xMax*k,oy-gl.yMin*k)
     l,t,r,b=[round(v*scale) for v in (aa,bb,dd,ee)]
     assert l<r and t<b,('empty glyph',st,chr(c[0]))
     dark=sum(sum(v<145 for v in buf[j*pix.stride+l:j*pix.stride+r]) for j in range(t,b))
     assert dark/max(1,(r-l)*(b-t))>.015,('masked glyph',st,chr(c[0]))
   chosen.append(tr)
 return chosen
def check_pdf(path,s,g):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А1',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01')
  assert textclip(p,(786,574,834,588))=='' and textclip(p,(802,554,818,567))=='','unconfirmed org or mass'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А–А','Б–Б','В–В','112±0,2','36±0,2','76±0,2','52±0,1','22±0,1','84±0,1','6±0,1','4±0,1','7±0,1','48*','4×118°±1°','0,5±0,1×45°±1°','Учебныйлист.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  thick=lines(p,.49,.62);thin=lines(p,.18,.3);all_lines=lines(p);arrows=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U) for v in o[1:]) for o in dr['items'] if o[0]=='l']
    if pts:arrows.append([q for pair in pts for q in pair])
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for x in (59,305):
   for y in (334,362):arrow_at((x,y),(0,-1));assert exact((x-2.5,y),(x+2.5,y),lines(p,.79,.81))
  for y in (247,423):arrow_at((182,y),(-1,0));assert exact((182,y-2.5),(182,y+2.5),lines(p,.79,.81))
  dims=[((70,206),(294,206)),((38,108),(38,180)),((82,69),(126,69)),((70,37),(238,37)),((238,69),(282,69)),((35,258),(35,410)),((50,282),(50,386)),((50,386),(50,410)),((544,73),(640,73))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);dr=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-dr[0],-dr[1]));arrow_at(r,dr)
  assert exact((65,52),(87,52),thin);arrow_at((70,52),(1,0));arrow_at((82,52),(-1,0))
  for x,y0,y1 in ((54,100,108),(307,94,108)):
   arrow_at((x,y0),(0,1));arrow_at((x,y1),(0,-1))
  assert textclip(p,(544,65,640,72))=='48*','reference mouth width'
  # Independently evaluate actual plotted parabola, not just HLR regenerated points.
  pp=[A((x,18+(x-56)**2/32)) for x in [32+i*.25 for i in range(193)]]
  assert all(any(dist(q,l,r)<.055 for l,r in thick) for q in pp),'exact plotted parabola'
  tip=A((56,18));bend=(615,88);assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  assert textclip(p,(615,80,632,87))=='O','vertex address'
  # Local roughness and explicit physical roughness scales.
  roughs=[(A((66,18+100/32)),(644,220),'0,8'),(front((16,40)),(142,88),'1,6'),(front((96,43)),(295,82),'3,2'),(B((21,35)),(360,289),'3,2'),(B((100,36)),(574,307),'3,2')]
  for tip,bend,val in roughs:
   assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
   x,y=bend;assert exact((x-2.5,y-4),bend,thin) and exact(bend,(x+4.5,y-7.8),thin) and exact((x+4.5,y-7.8),(x+24,y-7.8),thin)
   assert textclip(p,(x+3,y-9,x+25,y-1))=='Ra'+val,('rough value',val)
  for tip,k in (((765,29),1.5),((821,27),1)):
   x,y=tip;ll=lines(p,.22*k-.004,.22*k+.004);a0=(x-2.5*k,y-4*k);c0=(x+4.5*k,y-7.8*k)
   assert exact(a0,tip,ll) and exact(tip,c0,ll),'general rough scale'
   if k==1.5:assert exact(c0,(x+24*k,y-7.8*k),ll) and textclip(p,(x+3,y-12,x+37,y-1))=='Ra6,3'
  assert textclip(p,(803,18,815,27))=='(' and textclip(p,(828,18,836,27))==')','general rough brackets'
  for i,(x,y,d0) in enumerate(((17,24,8),(17,52,8),(95,24,10),(95,52,10))):
   cx,cy=top((x,y));tip=(cx+d0/math.sqrt(2),cy-d0/math.sqrt(2));el=(cx+25,cy-16) if i<2 else (cx+16,cy-17);end=(cx+48,cy-16) if i<2 else (cx+35,cy-17)
   assert exact(tip,el,thin) and exact(el,end,thin);arrow_at(tip,(tip[0]-el[0],tip[1]-el[1]))
   assert textclip(p,(el[0],el[1]-7,end[0],el[1]-1))=='P'+str(i+1),'hole address leader'
  for tip,bend,end,txt in ((B((13,35)),(333,312),(306,312),'P1'),(B((100,27)),(587,375),(613,375),'P3')):
   assert exact(tip,bend,thin) and exact(bend,end,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
   assert textclip(p,(min(bend[0],end[0]),bend[1]-7,max(bend[0],end[0]),bend[1]-1))==txt
  cols=(45,75,120,165,220,286)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  independent=(('P1','17±0,1','24±0,1','⌀8±0,1','12±0,1'),('P2','17±0,1','52±0,1','⌀8±0,1','12±0,1'),('P3','95±0,1','24±0,1','⌀10±0,1','16±0,1'),('P4','95±0,1','52±0,1','⌀10±0,1','16±0,1'))
  for k,row in enumerate(independent):
   for i,txt in enumerate(row):
    rect=(cols[i]+.3,462+12*k,cols[i+1]-.3,474+12*k)
    assert textclip(p,rect)==re.sub(r'\s+','',txt),('table address',k,i)
    assert len(glyph_witness(p,pix,rect,txt))==1,('table raster text',k,i)
  for i,t0 in enumerate(NOTES):
   y=444+7.5*i;sp=glyph_witness(p,pix,(655,y-6,836,y+.6));assert len(sp)==1 and ''.join(chr(c[0]) for c in sp[0]['chars']).strip()==t0.strip(),('note address/raster/placement',i)
   tr=sp[0];origin=tr['chars'][0][2]
   assert abs(origin[0]/U-656)<.04 and abs(origin[1]/U-y)<.04,('physical TT origin',i,origin)
   assert tr['bbox'][0]/U>=655.6 and tr['bbox'][2]/U<=836 and tr['bbox'][3]/U<534,('TT outside above stamp',i)
   duplicates=[r for r in p.get_texttrace() if ''.join(chr(ch[0]) for ch in r['chars']).strip()==t0.strip()]
   assert len(duplicates)==1,'duplicate TT line'
  assert "z'=x'^2/32" in tx and '±0,1ммпонормали' in tx,'parabolic equation/project tolerance'
  for rect,txt in (((95,198,269,205),'112±0,2'),((544,65,640,72),'48*')):
   assert len(glyph_witness(p,pix,rect,txt))==1,('dimension raster',txt)
  crosses=[check_cross(p,top(xy)) for xy in ((17,24),(17,52),(95,24),(95,52))]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  ff,tt,aa,bb,cc=views(s)
  def sampled(ll,fn):
   out=[]
   for row in ll:
    for u,v in zip(row,row[1:]):
     u,v=fn(u),fn(v);n=max(1,int(math.dist(u,v)/.8));out += [(u[0]+(v[0]-u[0])*(k+.39)/n,u[1]+(v[1]-u[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa['full'],bb['full'],cc['full']),[front,top,A,B,C])]
  grid={}
  for l,r in thick:
   for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in points),('HLR',i)
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for ps in allpts:assert sum(map(ink,ps))/len(ps)>.97,'raster contour'
  assert sum(map(ink,pp))/len(pp)>.97,'raster parabolic contour'
  def rectfrac(x,y,w,h):
   nx,ny=round(w/.2),round(h/.2);return sum(ink((x+i*.2,y+j*.2),0) for i in range(nx) for j in range(ny))/(nx*ny)
  for rect in ((500,130,10,10),(360,365,10,10),(660,375,8,8)):assert rectfrac(*rect)>.025,('material hatch missing',rect)
  for rect in ((581,134,5,4),(379,328,3,8),(544,323,3,10),(700,350,10,10)):assert rectfrac(*rect)<.025,('void hatched',rect)
  fontref=[f for f in p.get_fonts(full=True) if 'osifont-italic' in f[3]];assert len(fontref)==1
  font=TTFont(io.BytesIO(d.extract_font(fontref[0][0])[3]));upm=font['head'].unitsPerEm;order=font.getGlyphOrder()
  heights=[]
  for x,y,t0 in ((59,347,'А'),(305,347,'А'),(59,375,'Б'),(305,375,'Б'),(196,250,'В'),(196,426,'В'),(592,45,'А–А'),(462,269,'Б–Б'),(726,269,'В–В')):
   sp=glyph_witness(p,pix,(x-12,y-10,x+12,y+3),t0);assert len(sp)==1,('section label',t0,x,y)
   for ch in sp[0]['chars']:
    if chr(ch[0]) not in 'АБВ':continue
    gl=font['glyf'][order[ch[1]]];h=(gl.yMax-gl.yMin)*sp[0]['size']/upm/U;assert abs(h-7)<.1;heights.append(round(h,3))
  dims_h={}
  for tr in p.get_texttrace():
   st=''.join(chr(c[0]) for c in tr['chars'])
   if st not in ('112±0,2','36±0,2','76±0,2','52±0,1','22±0,1','84±0,1','6±0,1','4±0,1','7±0,1','48*'):continue
   hh=[]
   for ch in tr['chars']:
    if chr(ch[0]).isdigit():
     gl=font['glyf'][order[ch[1]]];hh.append((gl.yMax-gl.yMin)*tr['size']/upm/U)
   assert hh and all(abs(v-3.5)<.1 for v in hh),('dim physical height',st,hh)
   dims_h[st]=[round(v,3) for v in hh]
  assert len(dims_h)==10
  return {'HLR_samples':[len(q) for q in allpts],'independent_parabola_plot_samples':len(pp),'dimension_lines':12,'physical_label_heights_mm':heights,'dimension_glyph_mm':dims_h,'roughness_local':5,'roughness_general_scale':1.5,'tt_placement':{'origin_x_mm':656,'baseline_range_mm':[444,519],'lines':11,'above_form1':True},'coordinate_table_cells':20,'actual_sections':3,'center_crosses':4,'manufacturing_release_allowed':False}
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:250])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0185.step';pdf=ROOT/'SPURV-0185.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[];same_volume={};same_words=[]
 def tokens(p):
  with fitz.open(str(p)) as d:return Counter(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('left_land_shift','right_land_height','saddle_shift','saddle_depth','wrong_focal','saddle_y_shift','saddle_length','circle_instead_parabola','hole_missing','hole_shift','hole_diameter','hole_depth','hole_tip','hole_chamfer','flat_tip','chamfer_missing','shift'):
   print('STEP',label,flush=True);p=t/(label+'.step');make_model(p,label)
   if label in ('left_land_shift','saddle_shift','saddle_y_shift','hole_shift','shift'):
    delta=cq.importers.importStep(str(p)).val().Volume()-s.Volume();assert abs(delta)<1e-4; same_volume[label]=delta
   neg.append(reject(lambda:check_model(p),label))
  for label in ('old_tt_placement','wrong_hatch','wrong_section_ref','small_label','reverse_cut','wrong_length','wrong_ra','small_general','wrong_address','wrong_hole_pair','wrong_formula','wrong_profile_tol','wrong_depth_pair','wrong_vertex','wrong_curve'):
   print('PDF',label,flush=True);p=t/(label+'.pdf');render(step,p,label)
   if label in ('wrong_hole_pair','wrong_depth_pair'):assert tokens(p)==tokens(pdf);same_words.append(label)
   neg.append(reject(lambda:check_pdf(p,s,g),label))
  for rect,label in (((165,499,220,509),'diameter cell masked'),((655,469,830,479),'formula masked'),((586,36,599,45),'section label masked'),((548,110,635,147),'curve masked')):
   p=t/(label+'.pdf')
   with fitz.open(str(pdf)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),label))
  p=t/'replay.pdf';render(step,p);assert sha(p)==sha(pdf),'PDF byte repeat'
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'same_volume_negative_delta_mm3':same_volume,'same_text_multiset_rejected':same_words,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
