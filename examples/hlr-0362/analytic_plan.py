"""Pure analytic source oracle. NO CAD/PDF, no actual BRep, no production claim."""
import math,json
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).parent
polar=lambda r,t:(r*math.cos(math.radians(t)),r*math.sin(math.radians(t)))
def wheel_inside(x,y,z):
 r=math.hypot(x,y)
 if not 0<z<24:return False
 outer=r<42 or any(math.dist((x,y),polar(42,36*k))<8 for k in range(10))
 return outer and r>8 and not (z>19 and math.dist((x,y),(15,9))<8) and not (z<7 and 24<r<32 and 150<math.degrees(math.atan2(y,x))%360<205)
def lens(r,s,d):
 # intersection exact from two circle sectors minus triangle area
 return r*r*math.acos((d*d+r*r-s*s)/(2*d*r))+s*s*math.acos((d*d+s*s-r*r)/(2*d*s))-.5*math.sqrt((-d+r+s)*(d+r-s)*(d-r+s)*(d+r+s))
def wheel():
 probes=[]
 def test(id,p,w):
  assert wheel_inside(*p)==w,(id,p,w);probes.append({'id':id,'point_xyz_mm':p,'inside_expected':w})
 for k in range(10):
  for r,dt,w in [(47,0,True),(51,0,False),(45,18,False),(41,18,True),(49,0,True),(7,0,False)]:
   for z in [1,12,23]:
    test('lobe_or_root_'+str(k),(*polar(r,k*36+dt),z),w)
 for z,w in [(18,True),(20,False),(23,False)]:
  for dx,dy in [(0,0),(3,0),(0,3),(-3,0),(0,-3)]:test('P_front_floor',(15+dx,9+dy,z),w)
 for t in (156,177.5,199):
  for r in (25,28,31):
   for z,w in [(1,False),(6,False),(8,True),(23,True)]:test('Q_rear_floor',(*polar(r,t),z),w)
 for t in (145,210):
  test('Q_azimuth_outside',(*polar(28,t),3),True)
 for r in (23,33):test('Q_radial_outside',(*polar(r,177.5),3),True)
 assert 2*42*math.sin(math.pi/10)>16 and math.hypot(15,9)>16
 # exact ideal area, no pairwise overlap of the ten lobes; two pockets do not intersect even where projection overlaps
 area=math.pi*42**2+10*(math.pi*8**2-lens(42,8,42))-math.pi*8**2
 vol=24*area-5*math.pi*8**2-7*math.radians(55)/2*(32**2-24**2)
 alpha=math.degrees(math.acos(1-8**2/(2*42**2)))
 beta=math.degrees(math.acos(-8/(2*42)))
 return {'analytic_material_area_middle_mm2':area,'analytic_volume_mm3':vol,'lobe_root_join_halfangle_deg':alpha,'lobe_exposed_sweep_deg':2*beta,'root_arc_between_lobes_deg':36-2*alpha,'lobe_center_spacing_mm':2*42*math.sin(math.pi/10),'expected_analytic_outer_cylindrical_face_count':20,'expected_cylindrical_wall_bore':1,'probes':probes,'planned_equal_volume_negatives':['rotate all ten lobes by 18 deg while keeping pocket coordinates','reflect P center Y=-9; Q unchanged','reflect Q angular sector to 155..210 by chosen different phase; P unchanged','rotate Q to 215..270; P unchanged','translate P preserving circular radius/depth, independent from bore and Q','swap P with duplicate displaced pocket only if same depth/geometry retained'], 'other_planned_negative_cases':['N=9','lobe R7','root R41','false tangent transition instead of actual non-tangent intersection','bore absent','P depth reversed','Q depth reversed','P made through','Q made through','Q inner radius changed','Q outer radius changed','wrong sector width','wrong source designation','wrong source revision','wrong tooth norm/module claim','wrong unsupported process claim','P/Q wrong view or leader address, same text','omitted actual rear line in full cut','masked root/lobe/pocket contour','mask dimension glyph','wrong physical scale under unchanged scale label','mirror rear view incorrectly','missing local detail source mark','fake pitch circle as normative geometry','glyph/line collision']}
def housing_inside(x,y,z):
 base=0<z<32 and -z/8<x<120+z/8 and 0<y<84
 p=10<x<52 and 4<y<14 and 32<=z<35+(x-10)/7
 q=72<x<108 and 68<y<80 and 32<=z<34+(y-68)/3
 u=18<x<48 and 20<y<60 and z>8+(x-18)/6
 v=68<x<103 and 18<y<60-(x-68)/5 and z>10+(y-18)/7
 return (base or p or q) and not (u or v)
def housing():
 probes=[]
 def test(id,p,w):
  assert housing_inside(*p)==w,(id,p,w);probes.append({'id':id,'point_xyz_mm':p,'inside_expected':w})
 for z in (4,12,20,28):
  for y in (10,40,70):
   for side in (-1,1):
    boundary=-z/8 if side==-1 else 120+z/8
    test('outer_wall',(boundary-side*.2,y,z),True);test('outer_wall',(boundary+side*.2,y,z),False)
 for x in (14,28,48):
  for y in (6,9,12):
   z=35+(x-10)/7;test('P_top',(x,y,z-.2),True);test('P_top',(x,y,z+.2),False)
 for x in (75,90,105):
  for y in (70,74,78):
   z=34+(y-68)/3;test('Q_top',(x,y,z-.2),True);test('Q_top',(x,y,z+.2),False)
 for x in (20,32,46):
  for y in (22,40,58):
   z=8+(x-18)/6;test('U_floor',(x,y,z-.2),True);test('U_floor',(x,y,z+.2),False)
 for x in (70,85,101):
  for y in (20,36,49):
   z=10+(y-18)/7;test('V_floor',(x,y,z-.2),True);test('V_floor',(x,y,z+.2),False)
 for x in (70,85,101):
  yy=60-(x-68)/5;test('V_oblique_edge',(x,yy-.2,25),False);test('V_oblique_edge',(x,yy+.2,25),True)
 for x in (50,55,60,65):
  for y in (22,40,58):test('separating_wall',(x,y,25),True)
 outer=84*(120*32+F(32*32,8));p=42*10*6;q=36*12*4;u=30*40*F(43,2)
 # integral x=t in [0,35] w=42-t/5; depth integral in y =22*w-w²/14
 a=F(42);b=F(1,5);l=F(35);I1=a*l-b*l*l/2;I2=a*a*l-a*b*l*l+b*b*l**3/3
 v=22*I1-I2/14
 volume=outer+p+q-u-v
 # area of actual inclined surfaces equals projected planar area times sqrt(1+slope²).
 return {'outer_volume_mm3':str(outer),'P_added_mm3':p,'Q_added_mm3':q,'U_removed_mm3':str(u),'V_removed_mm3_exact':str(v),'V_plan_area_mm2_exact':str(I1),'volume_mm3_exact':str(volume),'volume_mm3':float(volume),'actual_surface_areas_predicted_mm2':{'P':420*math.sqrt(1+1/49),'Q':432*math.sqrt(1+1/9),'U':1200*math.sqrt(1+1/36),'V':float(I1)*math.sqrt(1+1/49)},'probes':probes,'planned_equal_volume_negatives':['reverse slope on P within same footprint','reverse slope on Q within same footprint','reverse U floor slope about x33 with same average depth','reflect V pocket across y42 while preserving shape and free location','translate U within safe envelope preserving volume','translate Q pad within available top region preserving volume','mirror all x geometry around x60 preserving volume'], 'other_planned_negative_cases':['outer taper reversed','outer walls vertical','pocket U through','pocket V through','swap planes U and V or slope normals','V trapezoid changed to rectangle','wrong pad Z endpoints','wrong pocket depth endpoint','surface states inferred from geometry','swap two source roughness addresses','replace Rz with Ra same number','erase closure bar or tangential ring','merged roughness baseline','opaque mask actual sign/glyph','wrong radius/slope dimension arrow address','general roughness invented','casting accuracy class/allowance invented','wrong document revision','wrong physical scale with correct label','wrong cut observer or removed rear-only lines']}
if __name__=='__main__':
 results={'status':'analytic_source_only_no_CAD_PDF_no_actual_negatives','manufacturing_release_allowed':False,'counts_toward_target':False,'0362':wheel(),'0363':housing()}
 (ROOT/'analytic-source-proof.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 print([(k,len(results[k]['probes']),results[k]['analytic_volume_mm3'] if k=='0362' else results[k]['volume_mm3']) for k in ('0362','0363')])
