"""Pure analytic source-only 0355 geometry plan. No BRep or manufacturing claim."""
from pathlib import Path
import json,math
R=json.loads(Path(__file__).with_name('requirements-plan.json').read_text());S=R['shell'];K=math.tan(math.radians(S['face_draft_deg']));T=S['wall_normal_thickness']*math.sqrt(1+K*K);Z0=S['floor_thickness'];Z1=S['z_open']
def half(axis,z,inside=False):return S['bottom_half_'+axis]+K*z-(T if inside else 0)
def rect_area(z,inside=False):return 4*half('x',z,inside)*half('y',z,inside)
def rect_volume(a,b,inside=False):return (b-a)*(rect_area(a,inside)+4*rect_area((a+b)/2,inside)+rect_area(b,inside))/6
def boss_volume(b):
 h=b['top_z']-b['base_z'];r=b['base_radius'];s=b['top_radius'];return math.pi*h*(r*r+r*s+s*s)/3-math.pi*b['blind_bore_radius']**2*(b['top_z']-b['blind_bore_floor_z'])
def rib_width_at_floor(r):return half(r['wall'][0],Z0,True)-abs(r['floor_tip'])
def rib_volume(r):return .5*rib_width_at_floor(r)*(r['wall_top_z']-Z0)*r['thickness']
def rib_span(r,z):
 h=r['wall_top_z']-Z0
 wall_sign=-1 if r['wall'][1]=='-' else 1
 wall=wall_sign*half(r['wall'][0],z,True);top=wall_sign*half(r['wall'][0],r['wall_top_z'],True)
 end=r['floor_tip']+(top-r['floor_tip'])*(z-Z0)/h
 return sorted((wall,end))
def inside(p):
 x,y,z=p
 if z<0 or z>Z1 or abs(x)>half('x',z) or abs(y)>half('y',z):return False
 if z<Z0 or abs(x)>half('x',z,True) or abs(y)>half('y',z,True):return True
 for b in R['bosses']:
  if b['base_z']<z<b['top_z']:
   h=b['top_z']-b['base_z'];rad=b['base_radius']+(b['top_radius']-b['base_radius'])*(z-b['base_z'])/h;d=math.dist((x,y),b['center_xy'])
   if d<rad and not(z>=b['blind_bore_floor_z'] and d<b['blind_bore_radius']):return True
 for r in R['ribs']:
  if Z0<z<r['wall_top_z']:
   a,b=(x,y) if r['wall'][0]=='x' else (y,x);lo,hi=rib_span(r,z)
   if lo<a<hi and abs(b-r['fixed_other_axis_center'])<r['thickness']/2:return True
 return False
if __name__=='__main__':
 body=rect_volume(0,Z1)-rect_volume(Z0,Z1,True);rv=[rib_volume(r) for r in R['ribs']];bv=[boss_volume(b) for b in R['bosses']];total=body+sum(rv)+sum(bv)
 # Analytical separate geometry: no CAD proof; dense interior probe later BRep oracle.
 probes=[((0,0,1),True),((0,0,5),False),((59,0,12),True),((55,0,12),False),((0,39,12),True),((0,30,12),False),((-30,-15,5),True),((-30,-15,10),False),((-24,-15,10),True),((-30,-15,19),False),((25,16,6),True),((25,16,11),False),((29,16,11),True),((25,16,16),False),((-45,-2,7),True),((-45,1.5,7),False),((42,-18,6),True),((42,-14,6),False),((-20,30,5),True),((-16,30,5),False)]
 assert all(inside(p)==v for p,v in probes)
 print(json.dumps({'scope':'pure analytic source planning only, no BRep or generated PDF','wall_k':K,'inner_horizontal_offset_mm':T,'outer_top_width_mm':2*half('x',Z1),'outer_top_length_mm':2*half('y',Z1),'volume_mm3':{'shell':body,'ribs':rv,'bosses_net':bv,'total':total},'seat_S1_area_mm2':math.pi*(7.5**2-4**2),'probe_count':len(probes),'probes':[{'point':p,'material_expected':v} for p,v in probes],'manufacturing_release_allowed':False},indent=2))
