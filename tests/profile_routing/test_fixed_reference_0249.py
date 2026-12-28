"""Actual source identity and all fixed routes; never a geometry generator test."""
from pathlib import Path
import tempfile,hashlib,json,sys,os
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import fixed_reference_guard_0249 as guard
from fixed_reference_catalog_0249 import FIXED_0249_0288
from profile_preflight import route
base=Path(os.environ.get('SPURV_REFERENCE_TEST_ROOT',str(ROOT))).resolve()
guard.ROOT=base
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def blocked(q):
    assert q['route']=='manual' and not q['auto_draft_candidate'] and not q['release_allowed'] and not q.get('draft_entrypoint'),q
def reference(q,ent,marker):
    assert q['route']=='reference' and q['reference_kind']=='fixed_reference' and q['profile_reference']==ent['profile_reference'] and q['readme_reference']==ent['readme_reference']
    assert q['source_profile_id']==marker and q['source_example_id']==ent['example_id'] and q['source_revision']==ent['revision']
    assert q['historical_reference_bytes_verified'] and not q['incoming_step_identity_verified'] and not q['auto_draft_candidate'] and not q['release_allowed'] and q['draft_entrypoint'] is None,q
source=json.loads((ROOT/'docs/fixed-reference-0249-0288-source.json').read_text())
proof={q['profile']:q for q in source['entries']}
assert len(FIXED_0249_0288)==len(proof)==40
assert set(q['example_id'] for q in FIXED_0249_0288.values())=={f'СПУРВ.{i:04d}' for i in range(249,289)}
assert source['excluded_pending']==[]
positive=negative=bytes_verified=0
markers=list(FIXED_0249_0288)
# Verify actual paths and source SHA, independent source passport identity and source inventory linkage.
for marker,ent in FIXED_0249_0288.items():
    sid=ent['example_id'][-4:];d=f'examples/hlr-{sid}'
    assert ent['profile_reference']==d+'/profile.md' and ent['readme_reference']==d+'/README.md'
    assert {d+'/'+x for x in ('profile.md','README.md','corpus-passport.json','requirements.json',f'SPURV-{sid}.step',f'SPURV-{sid}.pdf')}<=set(ent['files'])
    for rel,h in ent['files'].items():assert sha(base/rel)==h;bytes_verified+=1
    pas=json.loads((base/d/'corpus-passport.json').read_text());q=proof[marker]
    assert pas['designation']==ent['example_id']==q['id'] and pas['profile']==q['profile']==marker and pas['revision']==ent['revision'] and not pas['manufacturing_release_allowed']
    assert pas['step_sha256']==q['step_sha256']==ent['files'][d+f'/SPURV-{sid}.step']
    assert pas['pdf_sha256']==q['pdf_sha256']==ent['files'][d+f'/SPURV-{sid}.pdf']
    assert pas['profile_requirements_sha256']==q['requirements_sha256']==ent['files'][d+'/requirements.json']
    assert q['profile_sha256']==ent['files'][ent['profile_reference']] and q['README_sha256']==ent['files'][ent['readme_reference']]
    assert pas.get('linked_sha256',{})==q.get('linked_sha256',{})
    assert set(ent['files'])=={d+'/'+x for x in ('profile.md','README.md','corpus-passport.json','requirements.json',f'SPURV-{sid}.step',f'SPURV-{sid}.pdf',*pas.get('linked_sha256',{}))}
    for n,h in pas.get('linked_sha256',{}).items():assert ent['files'][d+'/'+n]==h
    if sid in ('0280','0282'):
        q0=q['source']['passport_rebind'];assert q0['current_stage_passport_sha256']==ent['files'][d+'/corpus-passport.json'] and q0['only_added_key']=='linked_sha256'

    have=set(ent['features']);assert marker in have
    for family in ent['families']:
        reference(route(family,sorted(have)),ent,marker);positive+=1
    family=ent['families'][0]
    for missing in have-{marker}:
        z=route(family,sorted(have-{missing}));blocked(z);assert missing in z['missing_required_features'];negative+=1
    # Without the unique marker, other features must never silently become auto generator.
    z=route(family,sorted(have-{marker}));assert not z['auto_draft_candidate'] and not z['release_allowed'] and not z.get('draft_entrypoint') and z.get('source_profile_id') is None;negative+=1
    for extra in ('unknown_extra_feature','confirmed_standard_gear_type','unapproved_external_load'):
        z=route(family,sorted(have|{extra}));blocked(z);assert extra in z['unhandled_features'];negative+=1
    z=route('not_authorized_family',sorted(have));blocked(z);assert 'family_not_authorized_for_this_reference' in z['reference_blockers'];negative+=1
    other=markers[(markers.index(marker)+1)%len(markers)]
    z=route(family,sorted(have|{other}));blocked(z);assert 'ambiguous_fixed_profile_markers' in z['reference_blockers'];negative+=1
    # A caller mixing a fixed marker with live generator features cannot get auto-draft.
    z=route('shaft',sorted(have|{'solid','stepped_cylinders','end_chamfers_45','ring_groove','fit_bands'}));blocked(z);negative+=1
# Exact SHA failure must block even with correct complete semantic input.
ent=FIXED_0249_0288[markers[0]];family=ent['families'][0];have=set(ent['features'])
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    q=guard.route_fixed_reference(family,have,root=dest);blocked(q);assert len(q['reference_blockers'])==6;negative+=1
    for rel in ent['files']:
        (dest/rel).parent.mkdir(parents=True,exist_ok=True);(dest/rel).write_bytes((base/rel).read_bytes())
    reference(guard.route_fixed_reference(family,have,root=dest),ent,markers[0]);positive+=1
    for rel in ent['files']:
        p=dest/rel;original=p.read_bytes()
        p.write_bytes(original+b'X')
        q=guard.route_fixed_reference(family,have,root=dest);blocked(q);assert 'sha256_reference_mismatch:'+rel in q['reference_blockers'];negative+=1
        p.unlink()
        q=guard.route_fixed_reference(family,have,root=dest);blocked(q);assert 'missing_or_unsafe_reference_file:'+rel in q['reference_blockers'];negative+=1
        p.write_bytes(original)
# Linked specification/CSV and separate raw-state/comparison assets are part of
# this exact historical reference, not optional or inferred. Tamper/missing checks
# select every actual linked asset independently. Enriched passports cannot be weakened.
for marker,ent in FIXED_0249_0288.items():
    sid=ent['example_id'][-4:];d=f'examples/hlr-{sid}';pas=json.loads((base/d/'corpus-passport.json').read_text())
    links=pas.get('linked_sha256',{})
    if not links:continue
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td)
        for rel in ent['files']:
            (dest/rel).parent.mkdir(parents=True,exist_ok=True);(dest/rel).write_bytes((base/rel).read_bytes())
        family=ent['families'][0];have=set(ent['features'])
        reference(guard.route_fixed_reference(family,have,root=dest),ent,marker);positive+=1
        for n in links:
            rel=d+'/'+n;p=dest/rel;original=p.read_bytes()
            p.write_bytes(original+b'X')
            q=guard.route_fixed_reference(family,have,root=dest);blocked(q);assert 'sha256_reference_mismatch:'+rel in q['reference_blockers'];negative+=1
            p.unlink()
            q=guard.route_fixed_reference(family,have,root=dest);blocked(q);assert 'missing_or_unsafe_reference_file:'+rel in q['reference_blockers'];negative+=1
            p.write_bytes(original)
        if sid in ('0280','0282'):
            altered=dict(pas);altered.pop('linked_sha256')
            rel=d+'/corpus-passport.json';(dest/rel).write_text(json.dumps(altered,ensure_ascii=False))
            q=guard.route_fixed_reference(family,have,root=dest);blocked(q);assert 'sha256_reference_mismatch:'+rel in q['reference_blockers'];negative+=1
# Legacy draft paths not replaced, and known live paths still ready only under existing gates.
for f,features in [('shaft',['solid','stepped_cylinders','end_chamfers_45','ring_groove']),('plate',['solid','rectangular_outline','straight_rounded_slot','through_holes'])]:
    q=route(f,features);assert q['auto_draft_candidate'] and not q['release_allowed']
r={'fixed_reference_count':40,'exact_historical_file_sha_checks':bytes_verified,'positive_reference_cases':positive,'negative_cases':negative,'legacy_draft_cases':2,'pending_excluded':source['excluded_pending'],'manufacturing_release_allowed':False,'incoming_step_identity_verified':False}
print(json.dumps(r,ensure_ascii=False,indent=2))
