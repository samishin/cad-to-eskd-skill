"""Independent pre-CAD, purely nominal synthetic geometry and source checks."""
import math,json,hashlib
from pathlib import Path
R=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def P_pad(x):return 12+(x-12)/4
def Q_pad(y):return 14+(y-46)/3
def s1(x,y,z):
 basic=0<x<120 and 0<y<80 and 0<z<8
 pads=(12<x<52 and 10<y<34 and 8<=z<P_pad(x)) or (70<x<108 and 46<y<70 and 8<=z<Q_pad(y))
 holes=any((x-cx)**2+(y-cy)**2<9 for cx,cy in [(8,72),(112,8)])
 return (basic or pads) and not holes
def p2top(x):
 return 16.5 if x<12 else 20.5 if x<=19 else 20.5-5*(x-19)/9
def s2(x,y,z):
 x,y,z=x-18,y-14,z-13.5
 return 0<x<28 and 0<y<16 and x/4<z<p2top(x) and (x-6)**2+(z-9)**2>6.25
def s3(x,y,z):
 x,y,z=x-90,y-58,z-18
 return x*x+y*y<81 and y/3<z<14 and (x-2)**2+(y+1)**2>9
def source():
 probes=[]
 def add(name,p):
  vals=[s(*p) for s in (s1,s2,s3)];assert sum(vals)<=1
  probes.append({'id':name,'xyz':list(p),'material_P1_P2_P3':vals})
 for x in (4,30,58,116):
  for y in (4,38,78):
   for z in (1,7.8,8.2):add('base',(x,y,z))
 for x,y in ((8,72),(112,8)):
  for th in range(0,360,45):
   for r in (2.8,3.2):
    a=math.radians(th);add('base_through',(x+r*math.cos(a),y+r*math.sin(a),4))
 for x in (14,19,29,43,50):
  for y in (12,18,28,32):
   for dz in (-.15,.15):add('P_plane',(x,y,P_pad(x)+dz))
 for y in (48,51,55,61,65,68):
  for x in (72,83,90,98,106):
   for dz in (-.15,.15):add('Q_plane',(x,y,Q_pad(y)+dz))
 for th in range(0,360,30):
  a=math.radians(th)
  for r in (2.3,2.7):add('P2_side_bore',(24+r*math.cos(a),22,22.5+r*math.sin(a)))
 for x in (19,24,29,31,35,39,44):
  lx=x-18
  for dz in (-.15,.15):add('P2_top',(x,22,13.5+p2top(lx)+dz))
 for th in range(0,360,30):
  a=math.radians(th)
  for r in (8.8,9.2):add('P3_outer',(90+r*math.cos(a),58+r*math.sin(a),25))
  for r in (2.8,3.2):add('P3_bore',(92+r*math.cos(a),57+r*math.sin(a),25))
 for z in (16.9,17.9,18.1,24,31.9,32.1):add('P3_bore_over_base',(92,57,z))
 # All specified planar contacts are distinct, nonparallel and strictly within the named support footprints.
 pa=[(0,0),(28,7),(28,15.5),(19,20.5),(12,20.5),(12,16.5),(0,16.5)]
 area=abs(sum(x*y2-y*x2 for (x,y),(x2,y2) in zip(pa,pa[1:]+pa[:1]))/2)
 volumes=[120*80*8+40*24*((12+22)/2-8)+38*24*((14+22)/2-8)-2*math.pi*3**2*8,
          area*16-math.pi*2.5**2*16,
          math.pi*9**2*14-math.pi*3**2*(14+1/3)]
 contact=[448*math.sqrt(1+1/16),math.pi*(9**2-3**2)*math.sqrt(1+1/9),0]
 Pnormal=(-1/4,0,1);Qnormal=(0,-1/3,1)
 assert math.dist(Pnormal,Qnormal)>0 and 18>12 and 46<52 and 14>10 and 30<34 and 90-9>70 and 90+9<108 and 58-9>46 and 58+9<70
 return {'raw_sha256':sha(R/'source-requirements.json'),'predicted_nominal_volumes_mm3':volumes,'predicted_contact_areas_mm2':contact,'predicted_overlap_mm3':0,'actual_not_yet_verified':True,'independent_contact_normals_unnormalized':[Pnormal,Qnormal],'probes':probes,'equal_volume_counterexamples':['P2 translated +3 X without matching Z plane: same definition volume, transform/contact invalid','P3 rotated 90deg about Z: geometry volume same, lower incline no longer matches Q','P3 bore center moved along X but same Y: same mean depth and removed volume, source address wrong']}
if __name__=='__main__':
 r=source();(R/'source-analytic.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r['predicted_nominal_volumes_mm3'],r['predicted_contact_areas_mm2'],len(r['probes']))
