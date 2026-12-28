"""Experimental, exact-node LOA-like import with independently confirmed provenance.
No CAD/press approval. Native KOMPAS .loa support is not claimed."""
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import math

class Reject(ValueError): pass
def number(x):
    try:
        n=Decimal(str(x))
        if not n.is_finite():raise ValueError()
        return n
    except Exception as e:raise Reject('numeric value') from e

def parse_table(data):
    """Subset of documented LOA text: kind, interpolation=0, ordered blocks."""
    try:lines=[l.strip() for l in data.decode('utf-8-sig').splitlines() if l.strip() and not l.strip().startswith('#')]
    except UnicodeError as e:raise Reject('encoding') from e
    if len(lines)<4 or lines[0] not in ('1','2','3'):raise Reject('table type')
    if lines[1]!='0':raise Reject('exact-node profile only')
    rows={};s=None;rs=[];last_a=None;prev_s=None
    for line in lines[2:]:
        xs=line.split()
        if xs[0].startswith('<') and xs[0].endswith('>'):
            if s is not None and last_a is None:raise Reject('empty block')
            s=number(xs[0][1:-1]);rs=[number(x) for x in xs[1:]]
            if s<=0 or (prev_s is not None and s<=prev_s) or not rs or any(r<=0 for r in rs) or any(b<=a for a,b in zip(rs,rs[1:])):raise Reject('table ordering')
            prev_s=s;last_a=None
        else:
            if s is None or len(xs)!=len(rs)+1:raise Reject('row shape')
            a=number(xs[0]);vals=[number(x) for x in xs[1:]]
            if not 0<=a<=360 or (last_a is not None and a<=last_a):raise Reject('table ordering')
            last_a=a
            for r,v in zip(rs,vals):
                rows[s,r,a]=v
    if not rows or last_a is None:raise Reject('empty table')
    return {'1':'K','2':'BA','3':'BD'}[lines[0]],rows

def unfold(path, passport, request):
    data=Path(path).read_bytes()
    if not passport.get('embedded_export_confirmed'):raise Reject('unconfirmed applied table')
    if sha256(data).hexdigest()!=passport.get('embedded_table_sha256'):raise Reject('table revision')
    if not passport.get('model_revision') or passport['model_revision']!=request.get('model_revision'):raise Reject('model revision')
    if not passport.get('table_revision'):raise Reject('unconfirmed table revision')
    if not passport.get('tooling_profile') or passport['tooling_profile']!=request.get('tooling_profile'):raise Reject('tooling context')
    if passport.get('units')!='mm_deg':raise Reject('unit convention')
    kind,rows=parse_table(data)
    if kind!=passport.get('kind'):raise Reject('kind mismatch')
    conv=passport.get('angle_convention')
    if conv not in ('turn','opening'):raise Reject('angle convention')
    basis=passport.get('bd_basis')
    if kind=='BD':
        if basis not in ('kompas25','virtual_apex'):raise Reject('BD basis')
    elif basis is not None:raise Reject('BD basis for non-BD')
    s,r,alpha,p,q=(number(request[x]) for x in ('thickness_mm','radius_mm','turn_deg','left_tangent_mm','right_tangent_mm'))
    if s<=0 or r<=0 or not 0<alpha<180 or p<0 or q<0:raise Reject('geometry range')
    angle=alpha if conv=='turn' else 180-alpha
    if (s,r,angle) not in rows:raise Reject('no exact table node')
    v=float(rows[s,r,angle]);theta=math.radians(float(alpha));rf,sf=float(r),float(s)
    if kind=='K':
        if not 0<=v<=1:raise Reject('K range')
        ba=(rf+sf*v)*theta
    elif kind=='BA':ba=v
    else:
        a=(rf+sf)*math.tan(theta/2) if basis=='virtual_apex' or alpha<=90 else rf+sf
        ba=2*a-v
    # Narrow authored fixture: neutral axis lies within material thickness.
    if not rf*theta-1e-8<=ba<=(rf+sf)*theta+1e-8:raise Reject('BA outside fixture envelope')
    return {'kind':kind,'raw_value':v,'angle_convention':conv,'raw_angle_deg':float(angle),'bd_basis':basis,'bend_allowance_mm':ba,'flat_length_mm':float(p+q)+ba,'table_sha256':sha256(data).hexdigest(),'release_allowed':False}

def confirm_length(result, expected_mm, tol=1e-6):
    if not math.isclose(result['flat_length_mm'],expected_mm,rel_tol=0,abs_tol=tol):raise Reject('flat length witness')
    return result
