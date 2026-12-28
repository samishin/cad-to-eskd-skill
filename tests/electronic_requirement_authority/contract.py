"""Synthetic semantic intake; never manufacturing release, no file parser."""
from decimal import Decimal, InvalidOperation
import re

FIELDS={'nominal_mm','upper_mm','lower_mm','ra_um','material_text'}
KINDS={'directive','reference','service'}

def value(row):
    v=row['value']; f=row['field']
    if f=='material_text':
        if type(v) is not str or not v.strip(): raise ValueError('material')
        return v
    if type(v) is not str or not re.fullmatch(r'[+-]?(?:0|[1-9][0-9]*)(?:[.,][0-9]+)?',v): raise ValueError('normalized numeric token')
    try: d=Decimal(v.replace(',','.'))
    except InvalidOperation as e: raise ValueError('numeric') from e
    if not d.is_finite() or (f in {'nominal_mm','ra_um'} and d<=0): raise ValueError('numeric range')
    return d

def check(bundle):
    errors=[]
    def fail(reason): errors.append(reason)
    def result(): return {'status':'REVIEW_REQUIRED' if errors else 'SYNTHETIC_CONTRACT_PASSED','errors':errors,'manufacturing_release_allowed':False,'scope':'manual normalized synthetic records only'}
    try:
        m=bundle['model']; d=bundle.get('drawing'); required=bundle['expected']; rows=bundle['rows']
        if m['role']!='working_emd_confirmed': fail('working EMD role not established'); return result()
        for doc in (m, d) if d is not None else (m,):
            if not all(type(doc[k]) is str and doc[k].strip() for k in ('designation','revision')): fail('document identity')
        key=lambda doc:(doc['designation'],doc['revision'])
        if d is not None:
            if key(d)==key(m) or d['role']!='auxiliary' or d.get('model_ref')!=list(key(m)) or m.get('drawing_ref')!=list(key(d)):
                fail('auxiliary drawing reciprocal revision links')
            if m.get('drawing_ref_confirmed_in_annotation') is not True or d.get('model_ref_confirmed_in_tt') is not True:
                fail('reciprocal reference location not confirmed')
        elif m.get('drawing_ref') is not None:
            fail('referenced auxiliary drawing absent')
        if not isinstance(required,list) or not required: fail('expected fields missing'); return result()
        expected=set()
        for pair in required:
            if type(pair) not in (list,tuple) or len(pair)!=2: fail('malformed expected field'); continue
            a,f=pair
            if type(a) is not str or not a.strip() or f not in FIELDS or (a,f) in expected: fail('invalid or duplicate expected field')
            expected.add((a,f))
        entries={}; groups={}; refs=[]; nonmaterial_attribute=False
        for row in rows:
            ident=row['id']; addr=row['address'];field=row['field'];source=row['source']; role=row.get('kind')
            if not all(type(x) is str and x.strip() for x in (ident,addr)) or field not in FIELDS: fail('invalid identity/address/field'); continue
            if ident in entries: fail('duplicate row id'); continue
            if source not in {'geometry','attribute','annotation','drawing'}: fail('unknown source'); continue
            doc=d if source=='drawing' else m
            if doc is None or row.get('document')!=list(key(doc)): fail('row document revision mismatch'); continue
            if source=='annotation':
                if 'kind' not in row:
                    if row.get('kind_presence')!='confirmed_unmarked': fail('annotation type presence unknown'); continue
                    role='directive'
                elif 'kind_presence' in row and row['kind_presence']!='confirmed_marked': fail('annotation type evidence inconsistent'); continue
                if role not in KINDS: fail('unknown annotation role'); continue
            elif source=='drawing':
                if role not in {'directive','reference'}: fail('drawing role unresolved'); continue
            else:
                if role!='primary': fail('geometry/attribute provenance unresolved'); continue
                if source=='geometry' and field!='nominal_mm': fail('unsupported geometry source field'); continue
            if source=='attribute' and field!='material_text': nonmaterial_attribute=True
            val=value(row); k=(addr,field); entries[ident]=(k,role,val,source)
            if role=='service': continue
            if role=='reference': refs.append((row,k,val));continue
            groups.setdefault(k,[]).append((ident,val,source))
        if nonmaterial_attribute and m.get('attribute_requirements_explanation_confirmed') is not True:
            fail('nonmaterial attribute requirements explanation absent/unconfirmed')
        for k, primary in groups.items():
            if len({v for _,v,_ in primary})>1: fail('conflicting primary values: '+str(k))
            # Conservative project gate: require one declared source per field, even when values agree.
            if len(primary)!=1: fail('ambiguous primary source: '+str(k))
        for k in expected:
            if k not in groups: fail('required field missing: '+str(k))
        for row,k,val in refs:
            match=entries.get(row.get('ref_id'))
            if not match or match[0]!=k or match[1] not in {'primary','directive'} or match[2]!=val:
                fail('secondary reference not bound to exact primary field: '+row['id'])
            elif row['source']=='annotation' and match[3] not in {'geometry','attribute'}:
                fail('annotation reference not bound to model attribute/characteristic: '+row['id'])
        for a in {a for a,_ in groups}:
            l=groups.get((a,'lower_mm')); u=groups.get((a,'upper_mm'))
            if l and u and l[0][1]>u[0][1]: fail('inverted deviation interval: '+a)
    except (ValueError,TypeError,KeyError,AttributeError) as e: fail('invalid manifest: '+str(e))
    return result()
