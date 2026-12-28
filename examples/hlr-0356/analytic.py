"""Pure independently authored nominal arithmetic. Not actual CAD/PDF or design qualification."""
import math,json,copy,hashlib,itertools
from pathlib import Path
p=Path(__file__).parent
r=json.loads((p/'requirements.json').read_text())
def req(ok,code):
 if not ok:raise ValueError(code)
def vol(b):return math.prod(max(0,hi-lo) for lo,hi in b)
def common(a,b):return [[max(lo,lo2),min(hi,hi2)] for (lo,hi),(lo2,hi2) in zip(a,b)]
def inside(box,q):return all(lo<c<hi for (lo,hi),c in zip(box,q))
def area_win(w):return math.prod(hi-lo for lo,hi in w['xy'])-(4-math.pi)*w['corner_R']**2
def volume(g):
 return vol(g['body_xyz'])-sum(vol(c['xyz']) for c in g['pockets'].values())-area_win(g['window'])*(g['window']['z'][1]-g['window']['z'][0])+sum(vol(c['xyz']) for c in g['pads'].values())
def solid(g,q):
 x,y,z=q;w=g['window'];R=w['corner_R'];(x0,x1),(y0,y1)=w['xy']
 ctr=(min(max(x,x0+R),x1-R),min(max(y,y0+R),y1-R))
 win=w['z'][0]<z<w['z'][1] and math.dist(q[:2],ctr)<R
 return ((inside(g['body_xyz'],q) and not win and not any(inside(c['xyz'],q) for c in g['pockets'].values())) or any(inside(c['xyz'],q) for c in g['pads'].values()))
def witness(q):
 req(q['designation']=='СПУРВ.0356' and q['revision']=='01' and q['manufacturing_release_allowed'] is False,'identity/release')
 req(q['model_stage']=='finished_educational','stage')
 g=q['geometry']
 for k in r['geometry']:req(g[k]==r['geometry'][k],k+' geometry/address')
 req(q['surface_authority']==r['surface_authority'],'surface/address')
 req(q['dimension_authority']==r['dimension_authority'],'nominal/tolerance authority')
 req(q['section_plan']==r['section_plan'],'section address')
 req(q['other_requirements']==r['other_requirements'],'unknown invention')
 boxes=[c['xyz'] for c in g['pockets'].values()]
 wb=g['window']['xy']+[g['window']['z']]
 req(all(vol(common(a,b))==0 for a,b in itertools.combinations(boxes+[wb],2)),'disjoint interior voids')
 req(g['window']['xy'][0][0]-65==89-g['window']['xy'][0][1]==5,'window has side webs')
 req(all(vol(common(a['xyz'],b['xyz']))==0 for a,b in itertools.combinations(g['pads'].values(),2)),'separate pads')
 probes=[]
 def test(xyz,v):
  req(solid(g,xyz)==v,'material probe '+str(xyz));probes.append([xyz,v])
 for k,c in g['pockets'].items():
  (x0,x1),(y0,y1),(z0,z1)=c['xyz'];xc=(x0+x1)/2;yc=(y0+y1)/2
  for x in (x0+.2,xc,x1-.2):
   for y in (y0+.2,yc,y1-.2):
    test((x,y,.2),False);test((x,y,z1-.1),False);test((x,y,z1+.1),True)
 for k,c in g['pads'].items():
  (x0,x1),(y0,y1),(z0,z1)=c['xyz'];xc=(x0+x1)/2;yc=(y0+y1)/2
  for x in (x0+.2,xc,x1-.2):
   for y in (y0+.2,yc,y1-.2):
    test((x,y,z1-.1),True);test((x,y,z1+.1),False)
 for z in (.1,10,21.9):
  for x,y,v in [(77,47,False),(70.1,47,False),(69.9,47,True),(83.9,47,False),(84.1,47,True),(70.1,35.1,True),(73,38,False),(77,35.1,False),(77,34.9,True)]:
   test((x,y,z),v)
 for xyz,v in [((149.9,20,1),False),((149.9,20,12.1),True),((110,103.9,1),False),((110,103.9,16.1),True),((.1,20,1),True),((30,103.9,1),True),((66,25,1),True),((88,25,1),True),((110,48,1),True),((30,48,1),True)]:test(xyz,v)
 # Exact independently calculated section material areas, section plane only.
 A=150*22-57*10-53*16+24*4+30*8
 B=104*22-35*12-51*16+18*4
 C=104*22-24*22
 return {'scope':'source-only arithmetic','volume_mm3':volume(g),'probes':len(probes),'material_probe_rows':probes,'window_area_mm2':area_win(g['window']),'inside_void_groups':[['C1'],['C2'],['C3'],['C4'],['window']],'window_side_web_min_mm':5,'minimum_pocket_remaining_deck_mm':6,'section_material_areas_mm2':{'A-A':A,'B-B':B,'V-V':C}}
out=witness(r);tests=[]
def neg(name,fn,equal_volume=False):
 q=copy.deepcopy(r);fn(q)
 if equal_volume:req(abs(volume(q['geometry'])-out['volume_mm3'])<1e-8,name+' not equal volume')
 try:witness(q)
 except ValueError as e:tests.append([name,str(e),equal_volume]);return
 raise AssertionError(name)
neg('C1_shift_1mm',lambda q:q['geometry']['pockets']['C1']['xyz'].__setitem__(0,[7,64]),True)
neg('C3_close_side_same_volume',lambda q:[q['geometry']['pockets']['C3']['xyz'].__setitem__(0,[88,149]),q['geometry']['pockets']['C3'].__setitem__('open_faces',['Z0'])],True)
neg('C4_close_rear_same_volume',lambda q:[q['geometry']['pockets']['C4']['xyz'].__setitem__(1,[52,103]),q['geometry']['pockets']['C4'].__setitem__('open_faces',['Z0'])],True)
neg('window_shift_2',lambda q:q['geometry']['window']['xy'].__setitem__(0,[72,86]),True)
neg('equal_pads_swap_identity',lambda q:q['geometry']['pads'].update({'P1':q['geometry']['pads']['P2'],'P2':q['geometry']['pads']['P1']}),True)
neg('pad_shift',lambda q:q['geometry']['pads']['P3']['xyz'].__setitem__(0,[23,53]),True)
neg('equal_pads_Ra_swap',lambda q:q['surface_authority']['P1.top'].__setitem__('Ra_max_um',3.2),True)
neg('wrong_pad_level',lambda q:q['geometry']['pads']['P3']['xyz'].__setitem__(2,[22,26]))
neg('window_wrong_corner',lambda q:q['geometry']['window'].__setitem__('corner_R',2))
neg('window_blind',lambda q:q['geometry']['window'].__setitem__('z',[0,20]))
neg('delete_rib',lambda q:q['geometry']['pockets']['C1']['xyz'].__setitem__(0,[8,89]))
neg('pocket_break_through',lambda q:q['geometry']['pockets']['C4']['xyz'].__setitem__(2,[0,22]))
neg('wrong_minimum_deck',lambda q:q['geometry']['webs']['pocket_ceiling_thicknesses_mm'].__setitem__('C4',8),True)
neg('wrong_section',lambda q:q['section_plan'][0].__setitem__('coordinate',25),True)
neg('invent_optical_alignment',lambda q:q['other_requirements'].__setitem__('optical_alignment',.01),True)
neg('invent_stiffness',lambda q:q['other_requirements'].__setitem__('stiffness','verified'),True)
neg('wrong_revision',lambda q:q.__setitem__('revision','02'),True)
neg('release_true',lambda q:q.__setitem__('manufacturing_release_allowed',True),True)
out['targeted_negatives']=tests;out['raw_sha256']=hashlib.sha256((p/'requirements.json').read_bytes()).hexdigest()
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
