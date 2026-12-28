"""Independent source-inspired address regression + original FreeCAD STEP fixtures."""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
from math import pi
from gate import Joint, Member, Requirement, Row, Operation, diagnose

A = (Member('L1', 'TEST-L', 'R1', 'A'), Member('U1', 'TEST-U', 'R2', 'A'))
B = tuple(replace(m, feature='B') for m in A)
JA, JB = (Joint('TEST-SB', 'R3', x) for x in (A, B))
D = ('TEST-SB', 'R3')
U = ('TEST-U', 'R2')
L = ('TEST-L', 'R1')
F = 'finish_in_assembly'
P = 'pilot_on_part'
field = 'diameter_limits'
reqs = [Requirement(j, stage, target, field, owner, limits)
        for j, members in ((JA, A), (JB, B))
        for stage, target, owner, limits in ((P, (members[1],), U, (4000, 4050)),
                                               (F, members, D, (6000, 6020)))]
rows = [Row(r, 'mandatory', True) for r in reqs]
ops = [Operation(r.joint, r.stage, r.target, r.owner) for r in reqs]

def check(label, expected, rs=rows, os=ops, cs=reqs, es=ops, complete=True):
    out = diagnose(cs, es, rs, os, complete=complete)
    assert (out['status'], out['reason']) == expected, (label, out)
    assert out['manufacturing_release_allowed'] is False
    return label

def edit(index, change):
    return rows[:index] + [change(rows[index])] + rows[index + 1:]

def remap(role, **kwargs):
    return lambda row: replace(row, role=role, requirement=replace(row.requirement, **({'value_um':(row.requirement.value_um[0],)} if role=='reference' else {}), **kwargs))

def ref(r, owner):
    return Row(replace(r,owner=owner,value_um=(r.value_um[0],)), 'reference', True)

OK=('address_contract_passed','confirmed_unique_owners_and_operations')
NO_OWNER=('mismatch','no_unique_mandatory_owner')
SCOPE=('mismatch','operation_scope_or_stage')
CONFLICT=('mismatch','conflicting_owner_or_value')
UNKNOWN=('manual_review','unconfirmed_observed_row')
# Distinct pilot, final, joint and occurrence addresses even with identical nominal sizes.
passed = [check('two independent joints', OK),
          check('reversed ordering', OK, rs=list(reversed(rows)), os=list(reversed(ops))),
          check('reversed member order', OK, rs=edit(1, remap('mandatory', target=tuple(reversed(A))))),
          check('reference on part plus exact assembly owner', OK, rs=rows+[ref(reqs[1],L)]),
          check('both part REF plus exact assembly owner', OK, rs=rows+[ref(reqs[1],L),ref(reqs[1],U)]),
          check('two REF and no authority', NO_OWNER, rs=rows[:1]+[ref(reqs[1],L),ref(reqs[1],U)]+rows[2:]),
          check('other hole of same diameter', NO_OWNER, rs=rows[:1]+rows[2:]),
          check('wrong revision', ('manual_review','mixed_revision_or_definition_mode'), rs=edit(1,remap('mandatory',joint=replace(JA,revision='R2')))),
          check('reference linked to second member only', NO_OWNER, rs=edit(1,remap('reference',target=(A[1],)))),
          check('final placed on part', CONFLICT, rs=edit(1,remap('mandatory',owner=U))),
          check('same row duplicated', NO_OWNER, rs=rows+[rows[1]]),
          check('conflicting limits', CONFLICT, rs=edit(1,remap('mandatory',value_um=(6000,6030)))),
          check('unknown target', UNKNOWN, rs=edit(1,lambda row: replace(row,confirmed=False))),
          check('unknown role', UNKNOWN, rs=edit(1,lambda row: replace(row,role='unknown'))),
          check('pilot cannot replace final', ('mismatch','unexpected_mandatory_address'), rs=edit(1,remap('mandatory',stage=P))),
          check('same members but unsupported mode', ('manual_review','mixed_revision_or_definition_mode'), rs=edit(1,remap('mandatory',joint=replace(JA,joint_kind='pin_defined_taper')))),
          check('reference with limits not an extra authority', OK, rs=rows+[replace(rows[1],role='reference')]),
          check('reference with limits still not authority', NO_OWNER, rs=edit(1,lambda row: replace(row,role='reference'))),
          check('contradictory approved schedule', ('manual_review','inconsistent_expected_operations'), es=ops[:1]+[replace(ops[1],document=L)]+ops[2:]),
          check('contradictory approved owner', ('manual_review','inconsistent_expected_scope'), cs=reqs[:1]+[replace(reqs[1],owner=L)]+reqs[2:]),
          check('assembly operation on part', SCOPE, os=ops[:1]+[replace(ops[1],document=U)]+ops[2:]),
          check('assembly operation stage duplicated', SCOPE, os=ops+[ops[1]]),
          check('pilot omitted', SCOPE, os=ops[1:]),
          check('unconfirmed inventory', ('manual_review','incomplete_contract_or_observation'), complete=False),
          check('taper requirement is not this profile', ('manual_review','unsupported_definition_mode'), cs=[replace(reqs[0],joint=replace(JA,joint_kind='pin_defined_taper'))]+reqs[1:]),
          check('malformed value', ('manual_review','malformed_observed_row'), rs=edit(1,remap('mandatory',value_um=(True,6020)))),
          check('mandatory on wrong target', ('mismatch','unexpected_mandatory_address'), rs=edit(1,remap('mandatory',target=(A[0],)))),
          check('repeated nominal component with wrong occurrence', NO_OWNER, rs=edit(1,remap('mandatory',joint=replace(JA,members=(replace(A[0],occurrence='L2'),A[1])),target=(replace(A[0],occurrence='L2'),A[1])))),
          check('mixed observed revisions', ('manual_review','mixed_revision_or_definition_mode'), rs=rows+[Row(replace(reqs[1],joint=replace(JA,revision='R2')),'mandatory',True)]),
          check('stale operation at same geometry', ('manual_review','mixed_operation_revision_or_definition_mode'), os=ops[:1]+[replace(ops[1],joint=replace(JA,revision='R2'))]+ops[2:])]
# Alternative explicitly specified dimension definition on a matched component,
# not an inference that all fit-to-mate requirements must have same owner.
fit=replace(reqs[1],stage='fit_to_mate',owner=L)
fitops=[Operation(JA,'fit_to_mate',A,L)]
passed.append(check('explicit matched component authority',OK,cs=[fit],es=fitops,rs=[Row(fit,'mandatory',True),ref(fit,U)],os=fitops))

# Actual own STEP shapes. Equal final holes in two different places are intentional.
# The geometry test is separate; no claim that the metadata was extracted from PDF.
sys.path.insert(0,sys.argv[1])
import FreeCAD
import Part
v=FreeCAD.Vector
C=((12,14),(34,14)); z={"L1":(0,9),"U1":(9,16)}
base={k:Part.makeBox(46,28,hi-lo,v(0,0,lo)) for k,(lo,hi) in z.items()}
def cut_at(shape, centers, d):
    for x,y in centers: shape=shape.cut(Part.makeCylinder(d/2,18,v(x,y,-1)))
    return shape

def reopen(path,shapes):
    Part.Compound(list(shapes.values())).exportStep(str(path))
    s=Part.read(str(path))
    assert s.isValid() and len(s.Solids)==2
    byz={}
    for body in s.Solids:
        k=next((k for k,(lo,hi) in z.items() if abs(body.BoundBox.ZMin-lo)<1e-7 and abs(body.BoundBox.ZMax-hi)<1e-7),None)
        assert k is not None and k not in byz and body.isValid()
        byz[k]=body
    return byz

def hole_map(shapes):
    found={}
    for k,b in shapes.items():
        lo,hi=z[k]
        for face in b.Faces:
            surf=face.Surface
            if not isinstance(surf,Part.Cylinder):continue
            assert abs(abs(surf.Axis.z)-1)<1e-8
            assert abs(face.BoundBox.ZLength-(hi-lo))<1e-7
            assert abs(face.Area-2*pi*surf.Radius*(hi-lo))<1e-6
            xy=(round(surf.Center.x,7),round(surf.Center.y,7))
            assert (k,xy) not in found
            found[k,xy]=round(2*surf.Radius,7)
    return found

with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    early={'L1':base['L1'],'U1':cut_at(base['U1'],C,4)}
    late={k:cut_at(s,C,6) for k,s in early.items()}
    e=reopen(p/'before.step',early); f=reopen(p/'after.step',late)
    assert hole_map(e)=={('U1',xy):4 for xy in C}
    assert hole_map(f)=={(k,xy):6 for k in z for xy in C}
    moved={'L1':base['L1'],'U1':cut_at(base['U1'],((13,14),C[1]),4)}
    em=reopen(p/'wrong-pilot.step',moved)
    assert abs(em['U1'].Volume-e['U1'].Volume)<1e-6
    assert hole_map(em)!=hole_map(e)
    wrongfinal={'L1':cut_at(base['L1'],((13,14),C[1]),6),'U1':late['U1']}
    fm=reopen(p/'wrong-final.step',wrongfinal)
    assert abs(fm['L1'].Volume-f['L1'].Volume)<1e-6
    assert hole_map(fm)!=hole_map(f)
    # No final holes in the lower part before assembly; exact STEP geometry cannot
    # resolve incorrectly substituted requirement rows for two equal holes.
    assert abs(e['L1'].Volume-f['L1'].Volume-2*pi*9*9)<1e-6
    assert abs(e['U1'].Volume-f['U1'].Volume-2*pi*5*7)<1e-6
print(f'{len(passed)} address scenarios + 2 positive STEP states + 2 equal-volume wrong-address STEP states; no release')
