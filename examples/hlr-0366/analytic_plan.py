"""Pure Python independent source arithmetic only. No CAD, STEP, PDF, or actual compliance."""
import json,math,pathlib
H=pathlib.Path(__file__).parent
p=json.loads((H/'0366/requirements.json').read_text());q=json.loads((H/'0367/requirements.json').read_text());G=p['geometry'];t=G['base']['normal_thickness'];r=[]
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(k,a):return tuple(k*x for x in a)
def norm(a):return (-math.sin(a),math.cos(a))
for b in G['bands']:
 x=b['start_x'];z=0.;ang=0.;Rc=b['inner_radius']+t/2;A=math.radians(b['angle_deg'])*b['side_z'];L=b['straight_ramp_length'];W=b['plateau_length'];stations=[];max_error=0.;arc_count=0;length=0.
 def emit(label,pts):
  global max_error
  for X,Z,th in pts:
   v=norm(th);s=(X,Z);lo=add(s,mul(-t/2,v));hi=add(s,mul(t/2,v));err=abs(math.dist(lo,hi)-t);max_error=max(max_error,err);stations.append({'part':label,'middle':[X,Z],'angle_deg':math.degrees(th),'lower':lo,'upper':hi})
 def arc(delta):
  global x,z,ang,arc_count,length
  k=math.copysign(1./Rc,delta);C=add((x,z),mul(1/k,norm(ang)));pts=[]
  for i in range(9):
   th=ang+delta*i/8;X,Z=add(C,mul(-1/k,norm(th)));pts.append((X,Z,th));assert abs(math.dist(C,(X,Z))-Rc)<1e-10
   for sign in (-1,1):assert abs(math.dist(C,add((X,Z),mul(sign*t/2,norm(th))))-(Rc-sign*math.copysign(t/2,k)))<1e-10
  emit('arc',pts);x,z,ang=pts[-1];arc_count+=1;length+=abs(delta)*Rc
 def line(L):
  global x,z,length
  pts=[(x+L*math.cos(ang)*i/8,z+L*math.sin(ang)*i/8,ang)for i in range(9)];emit('line',pts);x,z,_=pts[-1];length+=L
 arc(A);line(L);arc(-A);plateau_start=[x,z];line(W);plateau_end=[x,z];arc(-A);line(L);arc(A)
 assert abs(z)<1e-10 and abs(ang)<1e-12 and max_error<1e-12;assert all(i['middle'][0]<=j['middle'][0]+1e-10 for i,j in zip(stations,stations[1:]));assert min(Rc-t/2,Rc+t/2)==b['inner_radius'];assert arc_count==4
 r.append({'id':b['id'],'x_start':b['start_x'],'x_end':x,'plateau_start':plateau_start,'plateau_end':plateau_end,'midplane_rise':plateau_start[1],'center_radius':Rc,'inner_outer_radii':[Rc-t/2,Rc+t/2],'centerline_length':length,'normal_stations':len(stations),'max_normal_thickness_error':max_error,'true_arc_count_planned':arc_count,'station_coordinates':stations})
assert r[0]['x_end']<77<99<r[1]['x_start'];assert r[1]['x_end']<183;assert r[0]['midplane_rise']>0>r[1]['midplane_rise'];assert r[0]['inner_outer_radii']!=r[1]['inner_outer_radii'];assert r[0]['plateau_end'][0]<r[1]['plateau_start'][0]
L=190+sum(v['centerline_length']-(v['x_end']-v['x_start'])for v in r);sheetvol=86*t*L;void=t*math.pi*(11*6+49/2)
# 0367 distinct void topology of ideal bounded cylinders; overlap P2/P3 analytic quadrature only.
G2=q['geometry'];P1,P2,P3,P4=G2['passages'];assert P1['center_yz']==[22,13]and P2['center_xz']==[84,41];assert 13+10<41-9;assert P3['floor_z']==24>13+10;assert P3['center_xy'][1]-4.5>22+10;assert P4['center_xy'][1]-7>22+10 and P4['center_xy'][0]+7<84-9
assert P2['center_xz'][0]+9<96 and P2['center_xz'][0]-9>62;assert P2['center_xz'][1]+9<52;assert P1['center_yz'][1]-10>0
# Exact source incidence: upper horizontal and vertical P3 cross at (84,55,41), P3 depth extends below P2 and separate lower bore.
assert P3['floor_z']<41-5<41+5<P3['mouth_z'];assert 11<55-4.5 and 55+4.5<71
# Outer cross-section is a piecewise polygon; independent exact area integrates its XZ height.
outer_area=62*32+34*52+14*(52+46)/2;outer_vol=80*outer_area
radii_vols=[math.pi*(6**2*110+(10**2-6**2)*10+(8**2-6**2)*7),math.pi*(5**2*80+(9**2-5**2)*11+(7**2-5**2)*9),math.pi*4.5**2*28,math.pi*(4**2*9+(7**2-4**2)*4)]
def integ(n):
 a=-4.5;b=4.5;h=(b-a)/n;f=lambda x:4*math.sqrt(max(0,25-x*x))*math.sqrt(max(0,20.25-x*x));return h/3*(f(a)+f(b)+sum((4 if i%2 else 2)*f(a+i*h)for i in range(1,n)))
a,b=integ(20000),integ(40000);assert abs(a-b)<.0001 and 0<b<min(radii_vols[1:3]);pred=outer_vol-sum(radii_vols)+b
out={'scope':'Pure Python declared-source arithmetic only. No CAD, PDF, actual normal-control or specimen count.', '0366':{'bands':r,'planned_total_centerline_length':L,'planned_uncut_vol_mm3':sheetvol,'planned_cut_vol_mm3':void,'planned_net_vol_mm3':sheetvol-void,'flat_ellipse_X_extent':[77,99],'flat_notch_X_extent':[183,190]},'0367':{'outer_area_mm2':outer_area,'outer_vol_mm3':outer_vol,'independent_void_nominal_volumes_mm3':radii_vols,'P2_P3_overlap_mm3_n40000':b,'quadrature_difference_mm3':abs(a-b),'planned_net_vol_mm3':pred,'expected_void_components':G2['expected_void_components'],'projection_crossing_XY':[84,22],'actual_z_sep_main_at_crossing_mm':(41-5)-(13+6),'positive_void_intersection_point':[84,55,41],'P4_floor_z':23},'manufacturing_release_allowed':False,'counts_toward_target':False}
(H/'analytic-source-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS source arithmetic',r[0]['x_end'],r[1]['x_end'],pred)
