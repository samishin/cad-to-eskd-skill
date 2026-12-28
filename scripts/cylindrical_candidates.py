"""Geometry-only addresses for cylindrical faces of a confirmed STEP import.
No depth, fit, thread, machining operation or production assumptions.
"""
import math
from collections import defaultdict
EPS=1e-5  # clustering tolerance in mm; not a manufacturing tolerance
def vec(p):return [float(p.X()),float(p.Y()),float(p.Z())]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def scale(a,n):return [x*n for x in a]
def add(a,b):return [x+y for x,y in zip(a,b)]
def norm(a):return math.sqrt(dot(a,a))
def canonical(axis):
    d=axis['direction'];n=norm(d)
    if not math.isclose(n,1,abs_tol=1e-7):raise ValueError('invalid axis')
    d=[x/n for x in d]
    if next(x for x in d if abs(x)>1e-8)<0:d=scale(d,-1)
    p=axis['point_mm'];o=sub(p,scale(d,dot(p,d)))
    return o,d
def same_axis(a,b):
    return norm(sub(a[0],b[0]))<=EPS and norm(sub(a[1],b[1]))<=1e-7

def observe_cylinder(face,adaptor,solid):
    """Probe material on both sides of actual trimmed analytic face.
    Only consistent interior samples are accepted. Failure is unknown.
    """
    from OCP.BRepClass import BRepClass_FaceClassifier
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
    from OCP.gp import gp_Pnt,gp_Pnt2d
    c=adaptor.Cylinder();r=c.Radius()
    point=vec(c.Axis().Location());d=vec(c.Axis().Direction())
    u0,u1,v0,v1=adaptor.FirstUParameter(),adaptor.LastUParameter(),adaptor.FirstVParameter(),adaptor.LastVParameter()
    vals=[u0,u1,v0,v1]
    obs={'surface_parameter_bounds':[v if math.isfinite(v) else None for v in vals],'material_side':'unknown','valid_probe_count':0,'axial_range_mm':None}
    if not all(map(math.isfinite,vals)) or r<=0 or u1<=u0 or v1<=v0:return obs
    o,axis=canonical({'point_mm':point,'direction':d})
    my=(u0+u1)/2
    obs['axial_range_mm']=sorted(dot(vec(adaptor.Value(my,v)),axis) for v in (v0,v1))
    obs['u_extent_rad']=u1-u0
    if solid is None:return obs
    probe=min(.02,r*.01,(v1-v0)*.05)
    if probe<1e-4:return obs
    states=[]
    classifier=BRepClass3d_SolidClassifier(solid.wrapped)
    for fu,fv in ((.23,.37),(.5,.5),(.77,.63),(.31,.73),(.73,.27)):
        u,v=u0+fu*(u1-u0),v0+fv*(v1-v0)
        if BRepClass_FaceClassifier(face.wrapped,gp_Pnt2d(u,v),1e-7).State()!=TopAbs_IN:continue
        p=vec(adaptor.Value(u,v));radial=sub(p,add(o,scale(axis,dot(p,axis))));length=norm(radial)
        if abs(length-r)>1e-5:continue
        step=scale(radial,probe/length)
        s=[]
        for q in (sub(p,step),add(p,step)):
            classifier.Perform(gp_Pnt(*q),1e-7);s.append(classifier.State())
        if s==[TopAbs_IN,TopAbs_OUT]:states.append('material_toward_axis')
        elif s==[TopAbs_OUT,TopAbs_IN]:states.append('material_away_from_axis')
        else:states.append('ambiguous')
    obs['valid_probe_count']=len(states);obs['probe_step_mm']=probe
    if len(states)>=2 and len(set(states))==1 and states[0]!='ambiguous':obs['material_side']=states[0]
    return obs

def candidates(faces,edges):
    """Same body + same geometric axis only; no grouping by equal radius."""
    group=[];by_face={f['id']:f for f in faces};by_edge={e['id']:e for e in edges}
    unresolved=[]
    for f in faces:
        if f['geometry']!='CYLINDER':continue
        o=f.get('cylinder_observation')
        if not o or len(f['solids'])!=1 or o['axial_range_mm'] is None:
            unresolved.append(f['id']);continue
        axis=canonical(f['analytic']['axis'])
        found=[g for g in group if g['solid']==f['solids'][0] and same_axis(axis,(g['axis_origin_mm'],g['axis_direction']))]
        if len(found)>1:
            unresolved.append(f['id']);continue
        if not found:
            g={'id':f'AX{len(group)+1:04d}','solid':f['solids'][0],'axis_origin_mm':axis[0],'axis_direction':axis[1],'faces':[],'observed_plane_links':[]};group.append(g)
        else:g=found[0]
        g['faces'].append({'face_id':f['id'],'radius_mm':f['analytic']['radius_mm'],'range_mm':o['axial_range_mm'],'u_extent_rad':o['u_extent_rad'],'material_side':o['material_side'],'circle_edge_ids':[e for e in f['edges'] if by_edge[e].get('circle')]})
    for g in group:
        members={f['face_id']:f for f in g['faces']};d=g['axis_direction'];links=defaultdict(set)
        for f in members.values():
            if f['material_side']=='unknown':unresolved.append(f['face_id'])
            for e in f['circle_edge_ids']:
                circle=by_edge[e]['circle']
                if not same_axis((g['axis_origin_mm'],d),canonical(circle['axis'])):continue
                for adj in by_edge[e]['faces']:
                    p=by_face[adj]
                    if p['geometry']!='PLANE' or p['solids']!=[g['solid']]:continue
                    if abs(dot(d,p['analytic']['plane']['direction']))<1-1e-7:continue
                    links[adj].add(f['face_id'])
        for plane,ids in links.items():
            if len(ids)>1:
                g['observed_plane_links'].append({'plane_face_id':plane,'cylinder_face_ids':sorted(ids),'axis_position_mm':dot(by_face[plane]['analytic']['plane']['point_mm'],d)})
        g['faces'].sort(key=lambda q:(q['range_mm'][0],q['range_mm'][1],q['radius_mm'],q['face_id']))
    return {'scope':'geometry only: observed material side, axis clusters, parametric cylindrical extent and adjacent perpendicular planes; not confirmed feature semantics',
            'axis_groups':group,'unresolved_cylinders':sorted(set(unresolved)),'feature_inventory_confirmed':False,'manufacturing_release_allowed':False}
