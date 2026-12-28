"""Profile-independent analytic-cylinder witnesses, not feature semantics."""
import sys,json,math,hashlib,tempfile,subprocess
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from step_intake import inspect_step
from cylindrical_candidates import norm,sub
def c(p):
    d=inspect_step(p,include_candidates=True);a=d['cylindrical_candidates']
    assert d['feature_inventory_confirmed'] is False and a['manufacturing_release_allowed'] is False
    assert {q['face_id'] for g in a['axis_groups'] for q in g['faces']}|set(a['unresolved_cylinders'])=={f['id'] for f in d['faces'] if f['geometry']=='CYLINDER'}
    edges={e['id']:e for e in d['edges']};faces={f['id']:f for f in d['faces']}
    for g in a['axis_groups']:
        for f in g['faces']:
            assert f['range_mm'][1]>f['range_mm'][0]
            assert faces[f['face_id']]['solids']==[g['solid']]
            for e in f['circle_edge_ids']:
                assert 'circle' in edges[e] and f['face_id'] in edges[e]['faces']
        for q in g['observed_plane_links']:
            assert faces[q['plane_face_id']]['geometry']=='PLANE'
    return d,a
def group_origin(a,xyz):
    a=[g for g in a['axis_groups'] if norm(sub(g['axis_origin_mm'],xyz))<1e-5];assert len(a)==1;return a[0]
def radii(g):return sorted(f['radius_mm'] for f in g['faces'])
def sumcase(name,a):return {'case':name,'axes':len(a['axis_groups']),'faces':sum(len(g['faces']) for g in a['axis_groups']),'unresolved':a['unresolved_cylinders']}
def main():
    report=[]
    for case in ('0066','0064','0069','0071','0075','0076','0062'):
        p=ROOT/f'examples/hlr-{case}/SPURV-{case}.step';d,a=c(p);report.append(sumcase(case,a))
        if case=='0066':
            g=group_origin(a,[0,0,0]);assert radii(g)==[8.75,10,10.5,12,15] and len(g['observed_plane_links'])==4
            assert all(f['material_side']=='material_toward_axis' for f in g['faces'])
            assert [q['axis_position_mm'] for q in g['observed_plane_links']]==[50,53,565,570]
            # Semantic roles of symbolic threads are still unknown.
            assert 'requirements_not_confirmed' in d['blockers']
        if case=='0064':
            g=group_origin(a,[30,35,0]);h=group_origin(a,[90,35,0])
            assert radii(g)==radii(h)==[10,16]
            assert g['observed_plane_links'][0]['axis_position_mm']==20 and h['observed_plane_links'][0]['axis_position_mm']==6
            assert all(f['material_side']=='material_away_from_axis' for f in g['faces']+h['faces'])
        if case=='0069':
            g=group_origin(a,[0,0,0]);assert radii(g)==[12,18,27,50]
            assert {f['material_side'] for f in g['faces']}=={'material_away_from_axis','material_toward_axis'}
        if case=='0071':
            g=[g for g in a['axis_groups'] if abs(g['axis_direction'][0]-.5)<1e-6 and abs(g['axis_direction'][2]+math.sqrt(3)/2)<1e-6]
            assert len(g)==1 and radii(g[0])==[8,13] and len(g[0]['observed_plane_links'])==1
        if case=='0075':
            g=group_origin(a,[0,0,0]);assert radii(g)==[11,13,40]
            assert [f['material_side'] for f in g['faces']]==['material_toward_axis','material_away_from_axis','material_away_from_axis']
        if case=='0076':
            g=group_origin(a,[0,0,42]);assert radii(g)==[10,14,15,20]
        if case=='0062':
            assert any(q['u_extent_rad']<2*math.pi-.001 for g in a['axis_groups'] for q in g['faces'])
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        def export(s,n):
            p=folder/n;cq.exporters.export(s,str(p));return p
        basic=cq.Solid.makeBox(30,24,8).cut(cq.Solid.makeCylinder(3,10,cq.Vector(8,9,-1))).cut(cq.Solid.makeCylinder(3,10,cq.Vector(18,9,-1)))
        p=export(basic,'plate.step');d,a=c(p)
        assert len(a['axis_groups'])==2 and all(radii(g)==[3] for g in a['axis_groups'])
        assert all(g['faces'][0]['material_side']=='material_away_from_axis' for g in a['axis_groups'])
        report.append(sumcase('equal holes different address',a))
        # Two separate solids share the same infinite cylinder axis.
        t=export(cq.Compound.makeCompound([cq.Solid.makeCylinder(5,4),cq.Solid.makeCylinder(5,4,cq.Vector(0,0,6))]),'two.step')
        d,a=c(t);assert len(a['axis_groups'])==2 and len({g['solid'] for g in a['axis_groups']})==2
        report.append(sumcase('coaxial bodies not merged',a))
        # Rotated cylindrical hole direction is detected without assuming global Z.
        p=export(basic.rotate((0,0,0),(0,1,0),30),'rotated.step');d,a=c(p)
        assert len(a['axis_groups'])==2 and all(abs(g['axis_direction'][0]-.5)<1e-6 for g in a['axis_groups'])
        report.append(sumcase('rotated bore axes',a))
        f=next(f for f in cq.Solid.makeCylinder(4,6).Faces() if f.geomType()=='CYLINDER')
        p=export(f,'surface.step');d,a=c(p)
        assert d['solid_count']==0 and not a['axis_groups'] and len(a['unresolved_cylinders'])==1
        report.append(sumcase('cylinder surface no owning body',a))
        p=export(basic,'Кандидаты с пробелами.step')
        code=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),'inspect',str(p),'--candidates','--expect-sha256','0'*64],capture_output=True,timeout=60)
        assert code.returncode==2 and json.loads(code.stdout)['status']=='blocked'
        code=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),'inspect',str(p),'--candidates'],capture_output=True,timeout=60)
        assert code.returncode==0 and len(json.loads(code.stdout)['cylindrical_candidates']['axis_groups'])==2
        report.append(sumcase('CLI immutable revision and Cyrillic path',json.loads(code.stdout)['cylindrical_candidates']))
    print(json.dumps({'positive_cases':report,'wrong_revision_rejected':True,'scope':'no inferred hole/thread/fit or production status','drawings_added':0},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
