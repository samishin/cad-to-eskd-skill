"""Pure Python independent source arithmetic. No CAD or PDF creation."""
import math,json,hashlib
from pathlib import Path
R=Path(__file__).parent
C,S=math.cos(math.pi/6),math.sin(math.pi/6)
def world(u,v,z):return (30+C*u-S*v,25+S*u+C*v,z)
def local(x,y,z):return (C*(x-30)+S*(y-25),-S*(x-30)+C*(y-25),z)
def rect(p,l,h):return all(a<b<c for a,b,c in zip(l,p,h))
def capsule(x,y,a,b,r):return (x-max(a,min(b,x)))**2+(y-12)**2<r*r
def material60(x,y,z):
 p=(x,y,z);q=local(*p)
 body=rect(p,(0,0,0),(160,100,12))or rect(q,(0,0,12),(100,18,25))or rect(q,(15,12,25),(85,18,29))
 cut=(0<z<12 and capsule(x,y,40,65,4))or(7<z<12 and capsule(x,y,110,133,5))or rect(p,(130,0,9),(148,5,12))or rect(q,(30,4,21),(64,9,25))or rect(q,(70,0,17),(83,5,25))
 return body and not cut
def roof(x):
 if x<=20:return 30+math.sqrt(max(0,400-(x-20)**2))
 if x<=90:return 50
 return 50-(x-90)**2/90
def rounded_window(x,y):
 return (x-max(38,min(52,x)))**2+(y-max(23,min(29,y)))**2<9
def material61(x,y,z):
 if not(0<x<120 and 0<y<80 and 0<z<roof(x)):return False
 cav=4<x<116 and 4<y<76 and z<roof(x)-4
 p1=46<z and rounded_window(x,y);p2=0<y<4 and (x-72)**2+(z-25)**2<25;p3=100<x<108 and 48<y<60 and z>46
 return not(cav or p1 or p2 or p3)
def q(f,a,b,n=200000):return (b-a)/n*sum(f(a+(b-a)*(i+.5)/n)for i in range(n))
def main():
 req=[json.loads((R/f'{i}-requirements.json').read_text())for i in('0360','0361')]
 p=[]
 for u,v,z,e in [(45,6,20.9,True),(45,6,21.1,False),(29.9,6,23,True),(30.1,6,23,False),(64.1,6,23,True),(45,3.9,23,True),(45,4.1,23,False),(45,9.1,23,True),(76,2,16.9,True),(76,2,17.1,False),(76,.1,22,False),(76,5.1,22,True),(69.9,2,22,True),(83.1,2,22,True),(76,15,28,True),(5,15,28,False),(15.1,15,28,True),(84.9,15,28,True),(85.1,15,28,False)]:p.append((world(u,v,z),e))
 p+= [((x,y,z),e)for x,y,z,e in [(50,12,1,False),(50,12,11,False),(110,12,6.9,True),(110,12,7.1,False),(135,12,10,False),(138.1,12,10,True),(36.1,12,6,False),(35.9,12,6,True),(69.1,12,6,True),(140,.1,10,False),(140,5.1,10,True),(140,2,8.9,True),(140,2,9.1,False),(129.9,2,10,True)]]
 assert all(material60(*pt)==e for pt,e in p)
 corners=[world(u,v,12)for u in(0,100)for v in(0,18)];assert all(0<x<160 and 0<y<100 for x,y,z in corners) and min(y for x,y,z in corners)>17
 # Independently integrate rectangles and circular sectors through direct arithmetic; within same explicit source only.
 vv=160*100*12+100*18*13+70*6*4-34*5*4-13*5*8-(25*8+math.pi*16)*12-(23*10+math.pi*25)*5-18*5*3;assert abs(vv-req[0]['expected_analytic_observations']['volume_mm3'])<1e-8
 points=[]
 for x in (4.1,5,10,15,19.9,20.1,50,89.9,90.1,96,98,110,115.9):
  for z,e in[(roof(x)-.1,True),(roof(x)+.1,False),(roof(x)-4+.1,True),(roof(x)-4-.1,False)]:points.append(((x,40,z),e))
 points += [((x,y,z),e)for x,y,z,e in[(40,26,48,False),(35.1,20.1,48,True),(38,20.1,48,False),(72,2,25,False),(72,2,30.1,True),(77.1,2,25,True),(104,54,46.1,False),(104,54,45.9,True),(104,54,roof(104)-4-.1,False),(104,47.9,46.1,True),(99.9,54,46.1,True),(108.1,54,46.1,True),(104,60.1,46.1,True),(3.9,40,10,True),(4.1,40,10,False),(50,3.9,10,True),(50,4.1,10,False)]]
 assert all(material61(*pt)==e for pt,e in points)
 # Quadratic Bezier with three control points agrees with the independent analytic polynomial at 201 stations.
 bez=max(abs((1-t)**2*50+2*t*(1-t)*50+t*t*40-roof(90+30*t))for t in [i/200 for i in range(201)]);assert bez<1e-10
 o=q(roof,0,120);i=q(lambda x:roof(x)-4,4,116);slot=q(lambda x:12*(roof(x)-46),100,108);v=80*o-72*i-(240-(4-math.pi)*9)*4-100*math.pi-slot
 assert abs(v-req[1]['expected_analytic_observations']['volume_mm3'])<.01
 report={'classification':'source_only_analytic_not_CAD_or_PDF','0360':{'volume_mm3':vv,'material_probe_count':len(p),'material_void_assertions':[{'xyz':list(pt),'material':e}for pt,e in p],'strip_footprint_world':corners,'separate_capsule_floor_addresses':True},'0361':{'volume_quadrature_mm3':v,'volume_analytic_mm3':req[1]['expected_analytic_observations']['volume_mm3'],'quadrature_delta_mm3':v-req[1]['expected_analytic_observations']['volume_mm3'],'quadratic_stations':201,'max_equation_delta_mm':bez,'material_probe_count':len(points),'material_void_assertions':[{'xyz':list(pt),'material':e}for pt,e in points],'minimum_vertical_web_mm':46-(roof(100)-4)},'manufacturing_release_allowed':False,'actual_model_verified':False}
 (R/'analytic-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print({k:v if k not in ('0360','0361')else {x:y for x,y in v.items()if x!='material_void_assertions'}for k,v in report.items()})
if __name__=='__main__':main()
