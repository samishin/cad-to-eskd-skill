"""Different actual STEP items, topology coverage and fail-closed input cases."""
from pathlib import Path
import tempfile,sys,json,subprocess,hashlib,math
import cadquery as cq
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from step_intake import inspect_step
def check(p):
    data=inspect_step(p)
    shapes=cq.importers.importStep(str(p)).vals()
    s=shapes[0] if len(shapes)==1 else cq.Compound.makeCompound(shapes)
    faces={f['id']:f for f in data['faces']};edges={e['id']:e for e in data['edges']}
    assert len(faces)==len(s.Faces())==data['face_count']
    assert len(edges)==data['edge_count']
    assert sum(e['geometry']!='DEGENERATE' for e in edges.values())==len(s.Edges()),(p,len(edges),len(s.Edges()))
    assert all(e['faces'] for e in edges.values()) or 'faces_outside_solids' in data['blockers']
    assert len(data['solids'])==len(s.Solids())
    assert math.isclose(sum(f['area_mm2'] for f in faces.values()),sum(f.Area() for f in s.Faces()),abs_tol=1e-5)
    assert all(f['id'] in edges[e]['faces'] for f in faces.values() for e in f['edges'])
    assert all(e['id'] in faces[f]['edges'] for e in edges.values() for f in e['faces'])
    assert all(f['id'] in next(s['faces'] for s in data['solids'] if s['id']==i) for f in faces.values() for i in f['solids'])
    assert data['step_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
    assert data['feature_inventory_confirmed'] is False and data['manufacturing_release_allowed'] is False
    assert 'requirements_not_confirmed' in data['blockers']
    return data
def summary(label,d):return {'case':label,'faces':d['face_count'],'edges':d['edge_count'],'solids':d['solid_count'],'face_types':d['face_types'],'blockers':d['blockers']}
def call(p,*args):
    a=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),'inspect',str(p),*args],capture_output=True,text=True,timeout=60)
    return a.returncode,json.loads(a.stdout)
def main():
    registry=json.loads((ROOT/'examples/corpus-v1.json').read_text())
    selected={'flange','pocket','native_shaft','conical_sleeve','eccentric_bush','inclined_bores','bearing_cup','dovetail_guide','radial_ports_bushing','asymmetric_t_slot','equal_bore_dual_fit','bend_window','matched_guide'}
    ok=[]; seen=set()
    for r in registry['sheets']:
        if r['profile'] not in selected or r['profile'] in seen:continue
        p=ROOT/r['step'];d=check(p);seen.add(r['profile']);ok.append(summary(r['id']+':'+r['profile'],d))
    assert seen==selected
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);a=t/'Геометрия с пробелами.step'
        plate=cq.Solid.makeBox(30,24,8).cut(cq.Solid.makeCylinder(3,10,cq.Vector(8,9,-1)))
        cq.exporters.export(plate,str(a));d=check(a)
        assert d['face_count']==7 and d['solid_count']==1 and d['face_types']=={'PLANE':6,'CYLINDER':1}
        cyl=next(f for f in d['faces'] if f['geometry']=='CYLINDER')
        assert abs(cyl['analytic']['radius_mm']-3)<1e-8
        assert d==inspect_step(a);ok.append(summary('new plate, exact reimport and Unicode path',d))
        code,r=call(a,'--expect-sha256',d['step_sha256']);assert code==0 and r==d;ok.append(summary('actual CLI',r))
        twin=t/'two.step'
        cq.exporters.export(cq.Compound.makeCompound([plate,plate.translate((40,0,0))]),str(twin));d=check(twin)
        assert d['solid_count']==2 and 'solid_count_not_single_part' in d['blockers'];ok.append(summary('two separated bodies, not assembly BOM',d))
        from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
        from OCP.IFSelect import IFSelect_RetDone
        multiple=t/'separate-roots.step';w=STEPControl_Writer()
        for solid in (plate,plate.translate((40,0,0))):assert w.Transfer(solid.wrapped,STEPControl_AsIs)==IFSelect_RetDone
        assert w.Write(str(multiple))==IFSelect_RetDone
        d=check(multiple);assert d['transfer_roots']==2 and d['solid_count']==2 and d['face_count']==14
        ok.append(summary('two independent STEP roots, neither omitted',d))
        surface=t/'surface.step'
        face=cq.Face.makePlane(3,7,cq.Vector(100,0,0))
        cq.exporters.export(face,str(surface));d=check(surface)
        assert d['solid_count']==0 and 'faces_outside_solids' in d['blockers'];ok.append(summary('standalone surface blocked',d))
        moved=t/'moved.step';cq.exporters.export(plate.translate((0,2,0)),str(moved));d=check(moved)
        assert d['bounds_mm'][0][1]>1.999 and d['step_sha256']!=hashlib.sha256(a.read_bytes()).hexdigest()
        code,r=call(moved,'--expect-sha256',hashlib.sha256(a.read_bytes()).hexdigest());assert code==2 and r['status']=='blocked'
        invalid=t/'invalid.step';invalid.write_text('not a STEP')
        code,r=call(invalid);assert code==2 and r['status']=='blocked'
        code,r=call(t/'missing.step');assert code==2 and r['status']=='blocked'
    print(json.dumps({'positive_cases':ok,'rejected':['changed revision','invalid STEP','missing STEP'],'manufacturing_release_allowed':False,'drawings_added':0},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
