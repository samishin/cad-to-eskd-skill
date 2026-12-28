"""Profile-independent STEP topology inventory. Not a manufacturing feature recognizer."""
from pathlib import Path
import hashlib, json, tempfile, subprocess, sys
from collections import Counter

def sha(data): return hashlib.sha256(data).hexdigest()

def inspect_step(path, expected_sha=None, *, include_candidates=False):
    """Read an immutable snapshot. Addresses are local to this exact import/kernel."""
    import cadquery as cq
    from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
    from OCP.BRep import BRep_Tool
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.TopExp import TopExp
    from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
    from OCP.TopTools import TopTools_IndexedMapOfShape
    from OCP.TColStd import TColStd_SequenceOfAsciiString
    path=Path(path)
    if path.suffix.lower() not in ('.step','.stp') or not path.is_file():
        raise ValueError('Нужен существующий STEP/STP.')
    data=path.read_bytes()
    h=sha(data)
    if expected_sha is not None and h!=expected_sha:
        raise ValueError('STEP не совпадает с заданной ревизией.')
    with tempfile.TemporaryDirectory(prefix='spurv-intake-') as td:
        snap=Path(td)/'source.step';snap.write_bytes(data)
        reader=STEPControl_Reader()
        if reader.ReadFile(str(snap))!=IFSelect_RetDone:raise ValueError('Ядро не прочитало STEP.')
        unit_sequences=[TColStd_SequenceOfAsciiString() for _ in range(3)]
        reader.FileUnits(*unit_sequences)
        source_units={name:[seq.Value(i).ToCString() for i in range(1,seq.Length()+1)]
                      for name,seq in zip(('length','angle','solid_angle'),unit_sequences)}
        # OCCT's transfer target is expressed in millimetres. Pin it rather
        # than relying on a global/default kernel configuration. Do not apply
        # a second conversion to the already-normalized shape.
        reader.SetSystemLengthUnit(1.0)
        root_count=reader.NbRootsForTransfer()
        if not root_count:raise ValueError('В STEP нет передаваемых корней.')
        for k in range(1,root_count+1):
            if not reader.TransferRoot(k):raise ValueError(f'Не передан корень STEP {k}.')
        n=reader.NbShapes()
        if not n:raise ValueError('STEP не содержит результата переноса.')
        if reader.SystemLengthUnit()!=1.0:raise ValueError('Ядро не подтвердило целевую единицу переноса STEP: миллиметр.')
        shapes=[cq.Shape.cast(reader.Shape(k)) for k in range(1,n+1)]
        root=shapes[0] if n==1 else cq.Compound.makeCompound(shapes)
    if not root.isValid() or not root.Faces():
        raise ValueError('Импортированная геометрия невалидна или не содержит граней.')
    def vec(p): return [float(p.X()),float(p.Y()),float(p.Z())]
    def xyz(p):return [float(p.x),float(p.y),float(p.z)]
    def bounds(s):
        b=s.BoundingBox()
        return [[float(b.xmin),float(b.ymin),float(b.zmin)],[float(b.xmax),float(b.ymax),float(b.zmax)]]
    def axis(a):return {'point_mm':vec(a.Location()),'direction':vec(a.Direction())}
    def mp(s,kind):
        m=TopTools_IndexedMapOfShape();TopExp.MapShapes_s(s.wrapped,kind,m);return m
    faces=mp(root,TopAbs_FACE);edges=mp(root,TopAbs_EDGE)
    fid=lambda i:f'F{i:05d}'
    eid=lambda i:f'E{i:05d}'
    solids=root.Solids()
    if faces.Extent()>10000 or edges.Extent()>30000:raise ValueError('Лимит диагностической ведомости, требуется отдельная обработка.')
    erows=[]
    for i in range(1,edges.Extent()+1):
        e=cq.Shape.cast(edges.FindKey(i))
        degenerate=BRep_Tool.Degenerated_s(e.wrapped)
        erow={'id':eid(i),'geometry':'DEGENERATE' if degenerate else e.geomType(),'length_mm':0.0 if degenerate else e.Length(),'bounds_mm':None if degenerate else bounds(e),'faces':[]}
        if include_candidates and erow['geometry']=='CIRCLE':
            ca=BRepAdaptor_Curve(e.wrapped);c=ca.Circle()
            erow['circle']={'axis':axis(c.Axis()),'center_mm':vec(c.Location()),'radius_mm':c.Radius(),'span_rad':abs(ca.LastParameter()-ca.FirstParameter())}
        erows.append(erow)
    srows=[];owners={i:[] for i in range(1,faces.Extent()+1)}
    for i,s in enumerate(solids,1):
        name=f'S{i:05d}';local=mp(s,TopAbs_FACE);indices=sorted({faces.FindIndex(local.FindKey(j)) for j in range(1,local.Extent()+1)})
        if 0 in indices:raise ValueError('Грань тела отсутствует в общей карте.')
        for j in indices:owners[j].append(name)
        srows.append({'id':name,'volume_mm3':s.Volume(),'bounds_mm':bounds(s),'faces':[fid(j) for j in indices]})
    frows=[]
    for i in range(1,faces.Extent()+1):
        f=cq.Shape.cast(faces.FindKey(i));g=f.geomType();a=BRepAdaptor_Surface(f.wrapped)
        props={}
        if g=='PLANE':props={'plane':axis(a.Plane().Axis())}
        elif g=='CYLINDER':
            c=a.Cylinder();props={'axis':axis(c.Axis()),'radius_mm':c.Radius()}
        elif g=='CONE':
            c=a.Cone();props={'axis':axis(c.Axis()),'apex_mm':vec(c.Apex()),'semi_angle_rad':c.SemiAngle(),'reference_radius_mm':c.RefRadius()}
        elif g=='SPHERE':
            c=a.Sphere();props={'center_mm':vec(c.Location()),'radius_mm':c.Radius()}
        elif g=='TORUS':
            c=a.Torus();props={'axis':axis(c.Axis()),'major_radius_mm':c.MajorRadius(),'minor_radius_mm':c.MinorRadius()}
        local=mp(f,TopAbs_EDGE);indices=sorted({edges.FindIndex(local.FindKey(j)) for j in range(1,local.Extent()+1)})
        if 0 in indices:raise ValueError('Ребро грани отсутствует в общей карте.')
        for j in indices:erows[j-1]['faces'].append(fid(i))
        fr={'id':fid(i),'geometry':g,'analytic':props,'area_mm2':f.Area(),'center_of_mass_mm':xyz(f.Center()),'bounds_mm':bounds(f),'edges':[eid(j) for j in indices],'solids':owners[i]}
        if include_candidates and g=='CYLINDER':
            from cylindrical_candidates import observe_cylinder
            owner=solids[int(owners[i][0][1:])-1] if len(owners[i])==1 else None
            try:fr['cylinder_observation']=observe_cylinder(f,a,owner)
            except (ValueError,RuntimeError,TypeError) as exc:fr['cylinder_observation']={'material_side':'unknown','axial_range_mm':None,'reason':str(exc)}
        frows.append(fr)
    uncovered=[f['id'] for f in frows if not f['solids']]
    unresolved=[f['id'] for f in frows if not f['analytic']]
    questions=['Назначение, обозначение, материал, ревизия и подтверждённая ориентация детали.',
               'Рабочие номиналы и индивидуальные / общие допуски; размерные цепи.',
               'Базы, геометрические допуски, посадки и шероховатость с адресами.',
               'Требования к фаскам, радиусам, канавкам, покрытиям, термообработке и техническим требованиям, если применимы.']
    if any(f['geometry']=='CYLINDER' for f in frows):
        questions.append('Какие цилиндрические участки являются резьбовыми? Подтвердить обозначение, длину, шаг, поле допуска и направление по источнику.')
    blockers=['feature_semantics_not_confirmed','requirements_not_confirmed','view_and_section_plan_not_confirmed','drawing_not_generated']
    if len(solids)!=1:blockers.append('solid_count_not_single_part')
    if uncovered:blockers.append('faces_outside_solids')
    if unresolved:blockers.append('surface_parameters_require_manual_review')
    if len(set(source_units['length']))!=1:blockers.append('source_length_units_require_manual_review')
    import OCP
    output={'schema':1,'status':'geometry_inventory_only','step_sha256':h,'input_bytes':len(data),
            'kernel':{'cadquery':cq.__version__,'ocp':getattr(OCP,'__version__','unknown')},
            'address_scope':'same exact STEP bytes and same import/kernel; not stable persistent CAD IDs',
            'units':'mm after kernel import; source unit and functional orientation require confirmation',
            'source_unit_names':source_units,'transfer_target_mm_per_unit':1.0,
            'bounds_mm':bounds(root),'transfer_roots':root_count,'transferred_shapes':n,'solid_count':len(solids),'face_count':len(frows),'edge_count':len(erows),
            'face_types':dict(Counter(f['geometry'] for f in frows)),'solids':srows,'faces':frows,'edges':erows,
            'unowned_faces':uncovered,'unresolved_surface_parameters':unresolved,
            'questions':questions,'blockers':blockers,'manufacturing_release_allowed':False,'feature_inventory_confirmed':False}
    if include_candidates:
        from cylindrical_candidates import candidates
        output['cylindrical_candidates']=candidates(frows,erows)
    # Reject NaN or infinity even in unusual imported geometry.
    json.dumps(output,allow_nan=False)
    if sha(path.read_bytes())!=h:raise ValueError('Исходник изменился во время анализа.')
    return output

def inspect_isolated(path, expected_sha=None, *, include_candidates=False):
    """Keep kernel stdout/segfault/timeout away from machine-readable user CLI."""
    with tempfile.TemporaryDirectory(prefix='spurv-worker-') as td:
        out=Path(td)/'report.json'
        try:
            p=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(path),str(out),expected_sha or '',*(['--candidates'] if include_candidates else [])],capture_output=True,timeout=90)
        except subprocess.TimeoutExpired as e:
            raise ValueError('Анализ STEP превысил лимит времени; требуется ручная ветка.') from e
        if p.returncode or not out.is_file():
            raise ValueError('Ядро не завершило импорт STEP; исходник не объявляется испорченным.')
        result=json.loads(out.read_text())
        if result.get('status')=='blocked':raise ValueError(result['reason'])
        return result

if __name__=='__main__':
    try: result=inspect_step(sys.argv[1],sys.argv[3] or None,include_candidates='--candidates' in sys.argv[4:])
    except Exception as exc: result={'status':'blocked','reason':str(exc)}
    Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,allow_nan=False),encoding='utf-8')
