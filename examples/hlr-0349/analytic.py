"""Pure arithmetic geometry oracle. No CAD; checks authorial source hypothesis only."""
from pathlib import Path
import math,json,copy
ROOT=Path(__file__).parent
def need(ok,msg):
 if not ok:raise ValueError(msg)
def intersection(a,b):
 return max(0,min(a[1],b[1])-max(a[0],b[0]))
def volume(b):return math.prod(v[1]-v[0] for v in b)
def inside(q,b):return all(a<p<c for p,(a,c) in zip(q,b))
def obs(req,strict=True):
 g=req['geometry'];bb=g['outer_box_xyz'];rect={r['id']:r for r in g['rectangular_through_passages']};cy={r['id']:r for r in g['vertical_blind_branches']}
 need(set(rect)=={'A','B','C'} and set(cy)=={'D','E'},'address count')
 need(req['manufacturing_release_allowed'] is False,'no release')
 if strict:
  need(req['designation']=='СПУРВ.0349' and req['revision']=='01','source identity')
  need(bb==[[0,124],[0,88],[0,62]],'envelope')
 # independent geometric constraints: through boxes only on their declared opposite faces, not a blind or exterior-open slot.
 for k,o in rect.items():
  b=o['bounded_xyz'];i='XYZ'.index(o['axis'])
  need(b[i]==bb[i] and all(x<y for x,y in b),'through extent')
  need(all(bb[j][0]<b[j][0]<b[j][1]<bb[j][1] for j in range(3) if j!=i),'not a fully enclosed transverse cross-section')
  need(o['axis']==('Y' if k=='B' else 'X'),'axis assignment')
 for k,o in cy.items():
  x,y=o['center_xy'];r=o['diameter']/2;z=o['flat_terminal_z']
  need(o['axis']=='Z' and o['entry']=='top z62' and o['depth_from_top']==bb[2][1]-z and 0<z<bb[2][1] and r>0,'branch depth/address')
  need(bb[0][0]<x-r<x+r<bb[0][1] and bb[1][0]<y-r<y+r<bb[1][1],'unintended side opening')
 # no rectangle pair contact, cylinder pair not touching; every positive box/cyl intersection must contain full circular disk.
 for i,(k,o) in enumerate(rect.items()):
  for n,b in list(rect.items())[i+1:]:
   need(any(intersection(x,y)==0 for x,y in zip(o['bounded_xyz'],b['bounded_xyz'])),'rectangular channels directly meet')
 a,b=(cy[n] for n in ('D','E'))
 need(math.dist(a['center_xy'],b['center_xy'])>(a['diameter']+b['diameter'])/2,'branches directly meet')
 edges=[];iv={}
 remove=sum(volume(o['bounded_xyz']) for o in rect.values())
 for k,c in cy.items():
  r=c['diameter']/2;x,y=c['center_xy'];z=c['flat_terminal_z'];remove+=math.pi*r*r*c['depth_from_top']
  for n,b in rect.items():
   X,Y,Z=b['bounded_xyz'];h=intersection((z,bb[2][1]),Z)
   d=math.hypot(max(X[0]-x,0,x-X[1]),max(Y[0]-y,0,y-Y[1]))
   if h<=0 or d>=r:continue
   need(X[0]<=x-r and x+r<=X[1] and Y[0]<=y-r and y+r<=Y[1],'partial intersection outside exact analytic oracle')
   e=sorted((n,k));edges.append(e);iv['-'.join(e)]=math.pi*r*r*h;remove-=math.pi*r*r*h
 edges=sorted(edges)
 groups=[];remaining=set(rect)|set(cy)
 while remaining:
  group={min(remaining)};more=True
  while more:
   nxt=group|{j for e in edges if group.intersection(e) for j in e};more=nxt!=group;group=nxt
  groups.append(sorted(group));remaining-=group
 if strict:
  need(edges==sorted(g['intended_void_edges']),'wrong intended connection graph')
  need(sorted(groups)==sorted(g['intended_void_groups']),'wrong intended void groups')
  need(abs(volume(bb)-remove-(635520-1034*math.pi))<1e-8,'independent expected material volume')
  def mat(q):
   if not inside(q,bb):return False
   if any(inside(q,o['bounded_xyz']) for o in rect.values()):return False
   return not any(o['flat_terminal_z']<q[2]<bb[2][1] and math.dist(q[:2],o['center_xy'])<o['diameter']/2 for o in cy.values())
  # Actual future physical probes anchored independently from expected geometry; nominal arithmetic here only.
  probes=[((62,22,18),False),((62,22,40),False),((62,22,30),False),((62,66,30),True),((62,66,18),False),((62,66,40),False),((29,66,30),False),((29,22,30),True),((62,22,9.5),True),((62,22,10.5),False),((29,66,11.5),True),((29,66,12.5),False),((67,22,30),True),((62,27,30),True),((33,66,30),True),((29,70,30),True),((5,22,18),False),((119,66,18),False),((62,5,40),False),((62,83,40),False),((62,39,30),True),((80,45,18),True)]
  for q,v in probes:need(mat(q)==v,'nominal physical probe '+str(q))
  need(req['section_plan']==L['section_plan'],'section plane/address mutated')
  need(req['authorial_training_requirements']==L['authorial_training_requirements'],'training authority mutated')
  need(g['each_passage_open_at_both_ends'] is True and g['each_branch_open_only_at_top_besides_intended_internal_intersections'] is True,'opening role')
 return {'status':'PASS_SOURCE_ARITHMETIC_ONLY','actual_CAD':False,'material_volume_mm3':volume(bb)-remove,'void_edges':edges,'void_groups':groups,'pair_overlap_volume_mm3':iv,'independent_probes':len(probes) if strict else 0,'manufacturing_release_allowed':False}
def main():
 global L;L=json.loads((ROOT/'requirements.json').read_text());a=obs(L);u=copy.deepcopy(L);u['geometry']['vertical_blind_branches'][0]['center_xy'][1]=66;m=obs(u,False)
 need(abs(m['material_volume_mm3']-a['material_volume_mm3'])<1e-8 and m['void_groups']!=a['void_groups'],'equal volume topology mutant')
 mutations={
 'equal_volume_D_swapped_A_to_C':lambda q:q['geometry']['vertical_blind_branches'][0]['center_xy'].__setitem__(1,66),
 'D_stops_before_lower_corridor':lambda q:q['geometry']['vertical_blind_branches'][0].update(flat_terminal_z=28,depth_from_top=34),
 'E_reaches_through_bottom':lambda q:q['geometry']['vertical_blind_branches'][1].update(flat_terminal_z=0,depth_from_top=62),
 'B_moved_down_direct_intersection':lambda q:q['geometry']['rectangular_through_passages'][2]['bounded_xyz'].__setitem__(2,[16,24]),
 'A_blind_instead_of_through':lambda q:q['geometry']['rectangular_through_passages'][0]['bounded_xyz'].__setitem__(0,[0,100]),
 'C_open_side_slot':lambda q:q['geometry']['rectangular_through_passages'][1]['bounded_xyz'].__setitem__(1,[70,88]),
 'D_diameter_changed':lambda q:q['geometry']['vertical_blind_branches'][0].update(diameter=9),
 'D_axis_shift_partial_disk':lambda q:q['geometry']['vertical_blind_branches'][0]['center_xy'].__setitem__(0,68),
 'swap_two_Ra_addresses':lambda q:q['authorial_training_requirements']['roughness'].reverse(),
 'unconfirmed_material':lambda q:q['authorial_training_requirements'].update(material='Сталь 45'),
 'wrong_section_plane':lambda q:q['section_plan'][0].update(value=66),
 'wrong_branch_role':lambda q:q['geometry'].update(each_branch_open_only_at_top_besides_intended_internal_intersections=False),
 'false_release':lambda q:q.update(manufacturing_release_allowed=True),
 'wrong_revision':lambda q:q.update(revision='02')}
 neg=[]
 for k,mut in mutations.items():
  q=copy.deepcopy(L);mut(q)
  try:obs(q)
  except ValueError as e:neg.append({'mutation':k,'reason':str(e)})
  else:raise AssertionError(k)
 a['equal_volume_mutant_arithmetic']=m;a['negative_count']=len(neg);a['negative_source_cases']=neg
 (ROOT/'source-analytic-report.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');print(a)
if __name__=='__main__':main()
