"""Independent physical PDF scale probe for the exact SPURV.0063 fixture.
Not a generic PDF classifier, not a normative print tolerance.
"""
import argparse,json,math,sys
from pathlib import Path
import fitz,cadquery as cq
U=72/25.4
TOL_MM=.12 # engineering comparison of PDF vector endpoints, not GOST print tolerance
# Fixed regions identify the already-verified view. Scale is not fitted to expected pixel positions.
VIEW={
 'top':((56,35,268,187),2,None),
 'bottom':((106,240,218,320),1,('В (1:1)',(110,225,215,240))),
 'section_A':((350,88,540,161),2.5,('А-А (2,5:1)',(385,14,500,35))),
 'section_B':((325,225,539,285),2,('Б-Б',(390,208,470,220))),
}

def check(step,pdf):
 s=cq.importers.importStep(str(step)).val();assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
 # Section bounding extents are obtained from the independent actual BRep, not drawing functions.
 def section_box(xyz,normal):
  from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
  from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
  cut=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*xyz),gp_Dir(*normal)),False);cut.Build();assert cut.IsDone();return cq.Shape.cast(cut.Shape()).BoundingBox()
 a=section_box((50,0,0),(1,0,0));bb=section_box((0,-23,0),(0,1,0))
 physical={'top':(b.xlen,b.ylen),'bottom':(b.xlen,b.ylen),'section_A':(a.ylen,a.zlen),'section_B':(bb.xlen,bb.zlen)}
 with fitz.open(str(pdf)) as d:
  assert len(d)==1,'single page';p=d[0]
  # This profile intentionally refuses rotated/unusual page boxes rather than guessing regions.
  assert p.rotation==0,'unverified page rotation';assert abs(p.rect.width/U-594)<.02 and abs(p.rect.height/U-420)<.02,'A2 physical page'
  types=p.get_drawings();res={}
  def region_text(rect):return ' '.join(p.get_text(clip=fitz.Rect(*[q*U for q in rect])).split())
  stamp=region_text((540,375,589,395));assert '2:1' in stamp,'main scale label'
  for name,(box,scale,label) in VIEW.items():
   if label:assert label[0] in region_text(label[1]),f'{name}: scale label or section missing: {region_text(label[1])}'
   seg=[]
   for path in types:
    if not .55 <= (path.get('width') or 0)/U <= .64:continue
    for kind,*pts in path['items']:
     if kind!='l':continue
     x,y=[(v.x/U,v.y/U) for v in pts]
     if all(box[0]<=px<=box[2] and box[1]<=py<=box[3] for px,py in (x,y)):seg.append((x,y))
   assert seg,f'{name}: contour absent'
   endpoints=[q for e in seg for q in e]
   measured=tuple(max(q[i] for q in endpoints)-min(q[i] for q in endpoints) for i in (0,1));expected=tuple(x*scale for x in physical[name])
   assert all(abs(q-z)<=TOL_MM for q,z in zip(measured,expected)),f'{name}: {measured} ≠ {expected} at {scale}:1'
   # Long, near-axis contours provide independent direction witnesses; accept no skew.
   dirs=[(x[0]-y[0],x[1]-y[1]) for x,y in seg]
   dx=max(dirs,key=lambda q:abs(q[0]));dy=max(dirs,key=lambda q:abs(q[1]))
   assert abs(dx[0])>expected[0]*.15 and abs(dy[1])>expected[1]*.15,f'{name}: no independent length axes'
   assert abs(dx[1])<=TOL_MM and abs(dy[0])<=TOL_MM,f'{name}: skewed axes'
   res[name]={'measured_mm':[round(x,6) for x in measured],'step_mm':[round(x,6) for x in physical[name]],'target_scale':scale,'measured_scale':[round(x/y,8) for x,y in zip(measured,physical[name])],'line_count':len(seg)}
  return {'status':'pass','page_mm':[p.rect.width/U,p.rect.height/U],'vector_tolerance_mm':TOL_MM,'views':res,'manufacturing_release_allowed':False,'print_verified':False}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',type=Path);p.add_argument('pdf',type=Path);a=p.parse_args();print(json.dumps(check(a.step,a.pdf),ensure_ascii=False,indent=2))
