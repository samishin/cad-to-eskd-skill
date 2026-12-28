"""Fail-closed exact-reference route for historical proven leaves; no CAD dispatch."""
from pathlib import Path
import hashlib
from fixed_reference_catalog_0249 import FIXED_0249_0288
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()
def route_fixed_reference(family,features,*,root=None):
    """Return None if no known fixed marker, otherwise reference/manual only.

    The calling party may supply a semantic marker, but this does not classify an
    unknown STEP or prove that incoming geometry matches the historical source.
    Only the historical source files themselves are bound to their exact SHA.
    """
    matches=sorted(set(features)&FIXED_0249_0288.keys())
    if not matches:return None
    result={'family':family,'route':'manual','reference_kind':'fixed_reference',
            'profile_reference':None,'readme_reference':None,'source_profile_id':None,
            'source_example_id':None,'source_revision':None,
            'auto_draft_candidate':False,'draft_entrypoint':None,'release_allowed':False,
            'incoming_step_identity_verified':False,'historical_reference_bytes_verified':False,
            'unhandled_features':[],'missing_required_features':[],'reference_blockers':[],
            'next_check':'Только исторический учебный образец; не классифицирует и не обрабатывает новый STEP.'}
    if len(matches)!=1:
        result['reference_blockers']=['ambiguous_fixed_profile_markers'];result['unhandled_features']=matches;return result
    marker=matches[0];ent=FIXED_0249_0288[marker]
    result.update(profile_reference=ent['profile_reference'],readme_reference=ent['readme_reference'],source_profile_id=marker,source_example_id=ent['example_id'],source_revision=ent['revision'])
    have=set(features);need=set(ent['features'])
    result['unhandled_features']=sorted(have-need);result['missing_required_features']=sorted(need-have)
    if family not in ent['families']:result['reference_blockers'].append('family_not_authorized_for_this_reference')
    if result['unhandled_features'] or result['missing_required_features'] or result['reference_blockers']:
        return result
    base=(Path(root) if root is not None else ROOT).resolve()
    for rel,expected in ent['files'].items():
        p=(base/rel).resolve()
        if not p.is_relative_to(base) or not p.is_file():
            result['reference_blockers'].append('missing_or_unsafe_reference_file:'+rel);continue
        try:actual=sha(p)
        except OSError:
            result['reference_blockers'].append('unreadable_reference_file:'+rel);continue
        if actual!=expected:result['reference_blockers'].append('sha256_reference_mismatch:'+rel)
    if result['reference_blockers']:return result
    result['historical_reference_bytes_verified']=True
    result['route']='reference'
    result['next_check']='Сверен только исторический учебный комплект. Для нового STEP требуется самостоятельная геометрическая проверка, отдельно подтверждённые требования и ручной выбор маршрута; генератор и выпуск КД запрещены.'
    return result
