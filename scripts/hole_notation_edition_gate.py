"""Edition-specific preflight for simplified hole notation.
1981 applies only within declared scope. 2026 is a research-only guard until
explicit early adoption/current applicability and full text are confirmed.
No geometry inference, no rendering, no manufacturing release.
"""
from datetime import date
from decimal import Decimal
import re
CURRENT='2.318-81'
FUTURE='2.318-2026'
EFFECTIVE=date(2027,10,1)
def require_bool(v,where):
    if v is not None and type(v)is not bool:raise ValueError(where+' must be true/false/unknown')
    return v
def number(x,field):
    if x is None:return None
    if isinstance(x,bool) or not isinstance(x,(int,float,str,Decimal)):raise ValueError('bad '+field)
    try:n=Decimal(str(x))
    except Exception:raise ValueError('bad '+field) from None
    if not n.is_finite() or n<=0:raise ValueError('bad '+field)
    return n
def eligibility(r):
    edition=r.get('edition');when=date.fromisoformat(r['date'])
    if edition not in {CURRENT,FUTURE}:raise ValueError('explicit edition required')
    d=number(r.get('nominal_diameter_mm'),'diameter');scale=r.get('scale')
    paper=None
    if scale is not None:
        if not isinstance(scale,str) or not re.fullmatch(r'[1-9][0-9]*:[1-9][0-9]*',scale):raise ValueError('explicit scale ratio required')
        a,b=(Decimal(v) for v in scale.split(':'))
        if d is not None:paper=d*a/b
    common={'edition':edition,'paper_diameter_mm':format(paper.normalize(),'f') if paper is not None else None,'manufacturing_release_allowed':False,'scope':'selected declared eligibility; no geometric inference or production authorization'}
    if edition==CURRENT:
        if when>=EFFECTIVE:return {**common,'state':'manual_edition_review','reason':'legacy edition after transition; do not silently select'}
        absent=require_bool(r.get('no_axial_section'),'no_axial_section')
        readability=require_bool(r.get('ordinary_dimensions_impair_reading'),'ordinary_dimensions_impair_reading')
        terms={'small_paper_diameter':None if paper is None else paper<=2,'no_axial_section':absent,'ordinary_dimensions_impair_reading':readability}
        if True in terms.values():return {**common,'state':'eligible_for_manual_notation_review','qualified_bases':[k for k,v in terms.items() if v is True]}
        return {**common,'state':'manual_missing_evidence' if None in terms.values() else 'full_notation_required','qualified_bases':[]}
    early=require_bool(r.get('explicit_early_adoption'),'explicit_early_adoption')
    full=require_bool(r.get('full_edition_reviewed'),'full_edition_reviewed')
    if when<EFFECTIVE and early is not True:return {**common,'state':'future_edition_not_selected','reason':'2026 edition not default before effective date'}
    # Actual indexed provisions 5.1/5.2 are represented here as conservative research gates, not a normative renderer.
    prohibitions={k:require_bool(r.get(k),k) for k in ('axis_not_perpendicular_to_reference','reference_curved_or_multiple_surfaces','separated_elements_gap','ambiguous_interpretation')}
    positives={k:require_bool(r.get(k),k) for k in ('simplifies_graphics','improves_readability','all_parameters_unambiguous')}
    if any(v is True for v in prohibitions.values()) or any(v is False for v in positives.values()):return {**common,'state':'full_notation_required_research','blocking':[k for k,v in prohibitions.items() if v is True]+[k for k,v in positives.items() if v is False]}
    if any(v is None for v in list(prohibitions.values())+list(positives.values())):return {**common,'state':'manual_missing_evidence'}
    if full is not True:return {**common,'state':'research_only_full_text_unconfirmed'}
    return {**common,'state':'eligible_for_manual_notation_review_research'}

def semantic_length(edition,hole_type,symbol,value):
    """Selected l2/l3/l5 interpretation: refuse ambiguous types, do not rename letters."""
    n=number(value,symbol)
    if n is None:raise ValueError('missing confirmed value')
    if edition==CURRENT:
        if symbol=='l2' and hole_type in (6,7):k='thread_length'
        elif symbol=='l3' and hole_type==3:k='counterbore_depth'
        elif symbol=='l3' and hole_type==9:k='pre_countersink_cyl_depth'
        else:raise ValueError('unsupported or context ambiguous legacy field')
    elif edition==FUTURE:
        if symbol=='l2':k='counterbore_depth'
        elif symbol=='l3':k='pre_countersink_cyl_depth'
        elif symbol=='l5':k='thread_length'
        else:raise ValueError('unsupported future field')
    else:raise ValueError('explicit edition required')
    return {'semantic_key':k,'value_mm':format(n.normalize(),'f'),'edition':edition,'symbol':symbol,'research_only':edition==FUTURE}
