"""Pure mathematics for fixed source 0352, not BRep or PDF evidence."""
from pathlib import Path
import math,json,copy
ROOT=Path(__file__).parent
def need(ok,msg):
 if not ok:raise ValueError(msg)
def box_volume(box):return math.prod(b-a for a,b in box)
def within(x,a,b):return a<x<b
def calc(q,strict=True):
 g=q['geometry'];bb=g['outer_box_xyz'];a=g['P1'];b=g['P2'];c=g['P3'];f=b['floor']
 need(q['manufacturing_release_allowed'] is False,'no release')
 if strict:
  need(q['designation']=='СПУРВ.0352' and q['revision']=='01','source identity')
  need(bb==[[0,146],[0,96],[0,42]],'envelope')
 Z=bb[2][1];need(a['top_z']==b['top_z']==c['top_z']==Z,'pocket entry address')
 x,y=a['center_xy'];r,R=a['inner_R'],a['outer_R'];th,sw=a['start_deg_from_positive_X'],a['sweep_deg_CCW']
 need(0<r<R and 0<sw<360 and 0<a['flat_floor_z']<Z,'sector radii/floor')
 # Conservative entire-circle envelope suffices for disjointness and no unintended edge-open.
 envA=[(x-R,x+R),(y-R,y+R)]
 X0=b['flat_left_x'];X,Y=b['semicircle_center_xy'];R2=b['radius'];envB=[(X0,X+R2),(Y-R2,Y+R2)]
 need(X0<X and R2>0,'D tangent footprint')
 need(f['kind']=='single_plane' and f['slope_axis']=='+Y' and f['y_center']==Y,'D true slope address')
 slope=math.tan(math.radians(f['inclination_deg']));mid=f['z_at_y_center']
 lo,hi=mid-abs(slope)*R2,mid+abs(slope)*R2
 need(0<lo<hi<Z,'sloped floor not through and nonzero')
 Cx,Cy=c['x_interval'],c['y_interval'];envC=[Cx,Cy]
 need(Cx[0]<Cx[1] and Cy[0]==bb[1][0]<Cy[1]<bb[1][1] and bb[0][0]<Cx[0]<Cx[1]<bb[0][1] and 0<c['flat_floor_z']<Z,'notch open only front')
 for e in (envA,envB):need(all(bb[i][0]<v[0]<v[1]<bb[i][1] for i,v in enumerate(e)),'top pocket inadvertently open to outer edge')
 gaps={}
 for k,p,n,v in [('P1',envA,'P2',envB),('P1',envA,'P3',envC),('P2',envB,'P3',envC)]:
  gap=math.hypot(*(max(0,p[i][0]-v[i][1],v[i][0]-p[i][1]) for i in range(2)))
  need(gap>0,'conservative separated envelope overlap');gaps[k+'-'+n]=gap
 areaA=math.pi*(R*R-r*r)*sw/360;areaB=(X-X0)*2*R2+math.pi*R2**2/2;areaC=(Cx[1]-Cx[0])*(Cy[1]-Cy[0])
 # D footprint is symmetric about Y; integral of y−Y across footprint is exactly zero for any linear slope.
 volumeA=areaA*(Z-a['flat_floor_z']);volumeB=areaB*(Z-mid);volumeC=areaC*(Z-c['flat_floor_z']);solid=box_volume(bb)-volumeA-volumeB-volumeC
 def inA(X,Y):
  dx,dy=X-x,Y-y;u=math.hypot(dx,dy);theta=math.degrees(math.atan2(dy,dx));return r<u<R and 0<(theta-th)%360<sw
 def inB(x,y):return X0<x<X and abs(y-Y)<R2 or X<=x and math.hypot(x-X,y-Y)<R2
 def inside(p):
  x0,y0,z0=p
  if not all(within(w,*v) for w,v in zip(p,bb)):return False
  return not ((inA(x0,y0) and z0>a['flat_floor_z']) or (inB(x0,y0) and z0>mid+slope*(y0-Y)) or (within(x0,*Cx) and within(y0,*Cy) and z0>c['flat_floor_z']))
 # independent reference points and analytical surfaces from the immutable nominal authorial construction, not inferred from calculated data
 probes=[]
 for t in (15,60,90,110):
  s=math.radians(t)
  for rad,z,w in ((18,28.8,True),(18,29.2,False),(11.8,30,True),(25.2,30,True)):
   probes.append(((31+rad*math.cos(s),35+rad*math.sin(s),z),w))
 for t,w in ((-.5,True),(.5,False),(119.5,False),(120.5,True)):
  u=math.radians(t);probes.append(((31+18*math.cos(u),35+18*math.sin(u),30),w))
 for y0 in (56,61,68,75,80):
  z=20+math.tan(math.radians(15))*(y0-68)
  for x0 in (81,100,112 if abs(y0-68)<10 else 107):
   for delta,w in ((-.2,True),(.2,False)):probes.append(((x0,y0,z+delta),w))
 probes += [((100,.5,31.2),False),((100,16.5,31.2),False),((100,17.5,31.2),True),((100,8,30.8),True),((91.5,8,35),True),((108.5,8,35),True),((65,55,35),True),((100,35,35),True),((122.2,68,35),True),((121.8,68,35),False)]
 if strict:
  need(abs(solid-(568520-11830*math.pi/3))<1e-8,'independent expected material volume')
  for p,w in probes:need(inside(p)==w,'nominal material/void mismatch '+str(p))
  need(g['relations']==BASE['geometry']['relations'],'physical relation authority')
  need(q['section_plan']==BASE['section_plan'],'section role authority')
  need(q['training_requirements']==BASE['training_requirements'],'training authority')
  need(a['footprint']=='annular_sector' and b['footprint']=='D_right_semicircle_tangent_to_rectangle' and c['footprint']=='rectangle_open_to_front_edge','footprint role')
 return {'status':'PASS_SOURCE_ARITHMETIC_ONLY','actual_CAD':False,'material_volume_mm3':solid,'area_mm2':[areaA,areaB,areaC],'removed_volume_mm3':[volumeA,volumeB,volumeC],'slope':slope,'P2_floor_extrema_z':[lo,hi],'separation_lower_bounds_mm':gaps,'probes':len(probes) if strict else 0,'manufacturing_release_allowed':False}
def main():
 global BASE;BASE=json.loads((ROOT/'requirements.json').read_text());r=calc(BASE)
 variants={}
 for name,change in [('equal_volume_rotate_sector_180',lambda q:q['geometry']['P1'].update(start_deg_from_positive_X=180)),('equal_volume_reverse_slope',lambda q:q['geometry']['P2']['floor'].update(inclination_deg=-15)),('equal_volume_shift_edge_notch',lambda q:q['geometry']['P3'].update(x_interval=[102,118]))]:
  q=copy.deepcopy(BASE);change(q);v=calc(q,False);need(abs(v['material_volume_mm3']-r['material_volume_mm3'])<1e-8,'equal volume negative not equal');variants[name]=v
 muts={
 'equal_volume_rotate_sector_180':lambda q:q['geometry']['P1'].update(start_deg_from_positive_X=180),
 'equal_volume_reverse_slope':lambda q:q['geometry']['P2']['floor'].update(inclination_deg=-15),
 'equal_volume_shift_edge_notch':lambda q:q['geometry']['P3'].update(x_interval=[102,118]),
 'sector_small_angle_shift':lambda q:q['geometry']['P1'].update(start_deg_from_positive_X=1),
 'P1_through':lambda q:q['geometry']['P1'].update(flat_floor_z=0),
 'P1_wrong_R':lambda q:q['geometry']['P1'].update(inner_R=13),
 'P1_open_to_edge':lambda q:q['geometry']['P1'].update(center_xy=[24,35]),
 'P2_floor_flat':lambda q:q['geometry']['P2']['floor'].update(inclination_deg=0),
 'P2_wrong_plane':lambda q:q['geometry']['P2']['floor'].update(slope_axis='+X'),
 'P2_wrong_floor_mid':lambda q:q['geometry']['P2']['floor'].update(z_at_y_center=21),
 'P2_shift_toward_P1':lambda q:q['geometry']['P2'].update(flat_left_x=50),
 'P3_not_open':lambda q:q['geometry']['P3'].update(y_interval=[1,18]),
 'P3_connects_P2':lambda q:q['geometry']['P3'].update(y_interval=[0,60]),
 'P3_through':lambda q:q['geometry']['P3'].update(flat_floor_z=0),
 'swap_Ra_address':lambda q:q['training_requirements']['roughness'].reverse(),
 'unconfirmed_material':lambda q:q['training_requirements'].update(material='Сталь 45'),
 'wrong_section':lambda q:q['section_plan'][1].update(coordinate=31),
 'false_release':lambda q:q.update(manufacturing_release_allowed=True),
 'wrong_revision':lambda q:q.update(revision='02')}
 neg=[]
 for name,m in muts.items():
  q=copy.deepcopy(BASE);m(q)
  try:calc(q)
  except ValueError as e:neg.append({'mutation':name,'reason':str(e)})
  else:raise AssertionError(name)
 r.update(equal_volume_address_mutants=variants,negative_count=len(neg),negative_source_cases=neg)
 (ROOT/'source-analytic-report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
if __name__=='__main__':main()
