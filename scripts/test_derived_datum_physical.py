"""Generate real PDF positives/mutants; re-bind each negative to its exact actual revision."""
from pathlib import Path
import copy,json,tempfile,hashlib
import fitz
from derived_datum_physical import sha,audit,validate,U
from derived_datum_fixture import authority,render
ROOT=Path(__file__).parent.parent/'verification/derived-datum-physical'
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def reject(name,fn):
    try:fn()
    except (ValueError,TypeError,KeyError,IndexError) as e:
        print('REJECT',name,str(e),flush=True);return str(e)
    raise AssertionError('FALSE PASS '+name)
def texts(p):
    with fitz.open(str(p)) as doc:return sorted(doc[0].get_text().split())
def run():
    root=ROOT;ev=root/'evidence';ev.mkdir(parents=True,exist_ok=True);negdir=ev/'negative';negdir.mkdir(exist_ok=True)
    rep={'status':'educational_fixture_only','positives':[],'actual_pdf_negatives':[],'authority_negatives':[],'manufacturing_release_allowed':False,'counts_toward_target':False}
    pos={}
    for k,f,m,role in [('continuation','continuation','common','derived_cylinder_axis'),('shelf','shelf','ordered','derived_slot_median_plane'),('replacement','arrow_replacement','ordered','derived_slot_median_plane')]:
        p=ev/(k+'.pdf');a=authority(f,m,role);dump(root/(k+'-unbound.json'),a)
        render(p,a);a['pdf_sha256']=sha(p);dump(ev/(k+'-authority.json'),a)
        q=audit(p,a)
        with tempfile.TemporaryDirectory() as td:
            replay=Path(td)/'replay.pdf';render(replay,a);assert sha(replay)==sha(p)
        q['pdf_exact_repeat']=True;rep['positives'].append(q);dump(ev/(k+'-report.json'),q);pos[k]=(p,a)
    def bad_pdf(k,name,mutation=None,mask=None):
        src,a=pos[k];a=copy.deepcopy(a);p=negdir/(name+'.pdf')
        if mutation:render(p,a,mutation)
        else:
            with fitz.open(str(src)) as doc:
                doc[0].draw_rect(fitz.Rect(*[v*U for v in mask]),color=None,fill=(1,1,1),overlay=True);doc.save(str(p),no_new_id=True)
        a['pdf_sha256']=sha(p)
        reason=reject(name,lambda:audit(p,a))
        same=texts(src)==texts(p)
        if mask:assert same
        rep['actual_pdf_negatives'].append({'name':name,'source_positive':k,'actual_pdf_sha256':sha(p),'same_text_multiset':same,'kind':'white_mask' if mask else 'renderer_mutation','mutation':mutation,'mask_mm':mask,'rejection':reason})
    for nm in ['missing_surface','wrong_surface','wrong_witness','wrong_dimension_line','missing_start_arrow','reverse_start_arrow','wrong_size_value','wrong_size_kind','swap_size_labels','extension_gap','extension_off_axis','reverse_triangle','triangle_displaced','stem_gap','stem_crosses_contour','swap_datum_labels','wrong_datum_letter','extra_datum_label','wrong_relation_partition','extra_cell_separator','wrong_relation_text','extra_relation_label']:
        bad_pdf('continuation',nm,nm)
    for nm in ['shelf_gap','shelf_tilt','extension_gap','reverse_triangle','stem_crosses_contour','wrong_relation_partition']:
        bad_pdf('shelf','shelf_'+nm,nm)
    for nm in ['duplicate_replaced_arrow','duplicate_replaced_reverse_arrow','reverse_triangle','missing_start_arrow','wrong_relation_partition','missing_reservation']:
        bad_pdf('replacement','replacement_'+nm,nm)
    for k,nm,box0 in [
        ('continuation','mask_triangle',(95.95,88.4,96.3,88.8)),
        ('continuation','mask_extension_gap',(96.6,84.2,97.4,85.6)),
        ('continuation','mask_datum_letter',(94,98,100,102.8)),
        ('continuation','mask_size_text',(91.3,59.2,95.4,70.8)),
        ('continuation','mask_actual_surface',(39,49.5,43,50.5)),
        ('continuation','mask_other_arrow',(96.5,50.9,97.5,52.8)),
        ('shelf','mask_shelf',(102,89.5,105,90.5)),
        ('shelf','mask_stem',(106.6,95.4,107.4,97)),
        ('shelf','mask_ordered_divider',(47.1,166.4,47.9,169.5)),
        ('replacement','mask_replacement_triangle',(96,80.4,96.3,80.8)),
        ('replacement','mask_reserved_field',(90,98.1,104,102.9)),
    ]:bad_pdf(k,nm,mask=box0)
    src,base=pos['continuation']
    for name,fn in [
        ('missing_role',lambda a:a['items'][0].pop('role')),
        ('unknown_role',lambda a:a['items'][0].update(role='axis_guessed')),
        ('full_plane_unsupported',lambda a:a['items'][0].update(role='full_plane')),
        ('unknown_form',lambda a:a['items'][0].update(form='bent_unverified')),
        ('missing_authority',lambda a:a.update(source='')),
        ('unbound_revision',lambda a:a.update(pdf_sha256=None)),
        ('wrong_revision',lambda a:a.update(pdf_sha256='0'*64)),
        ('wrong_size_nominal',lambda a:a['items'][0].update(size_mm=31)),
        ('unknown_scale',lambda a:a['items'][0].update(scale=2)),
        ('wrong_surface_address',lambda a:a['items'][0]['witnesses'].__setitem__(0,[[80,51],[99,50]])),
        ('wrong_axis_median_substitution',lambda a:a['items'][0].update(role='derived_slot_median_plane',size_text='30')),
        ('common_to_ordered_without_cells',lambda a:a['relation'].update(mode='ordered')),
        ('ordered_labels_reversed',lambda a:a['relation'].update(labels=['Б','А'])),
        ('unknown_common_base_role',lambda a:a['items'][1].update(role='derived_slot_median_plane',size_text='20')),
        ('release_claim',lambda a:a.update(manufacturing_release_allowed=True)),
        ('duplicate_label',lambda a:a['items'][1].update(label='А')),
        ('duplicate_feature',lambda a:a['items'][1].update(feature_id=a['items'][0]['feature_id'])),
        ('missing_feature_source',lambda a:a['items'][0].update(source='')),
        ('shelf_disconnected_authority',lambda a:a['items'][0].update(shelf=[[98,90],[107,90]])),
    ]:
        a=copy.deepcopy(base);fn(a);reason=reject(name,lambda:audit(src,a));rep['authority_negatives'].append({'name':name,'rejection':reason})
    src,base=pos['replacement']
    for name,fn in [('replacement_no_shortage_authority',lambda a:a['items'][0].update(placement_authority='normal_space_confirmed')),('replacement_sufficient_space',lambda a:a['items'][0].update(reserved_limit_y=110)),('replacement_impossible_space',lambda a:a['items'][0].update(reserved_limit_y=90))]:
        a=copy.deepcopy(base);fn(a);reason=reject(name,lambda:audit(src,a));rep['authority_negatives'].append({'name':name,'rejection':reason})
    assert len(rep['actual_pdf_negatives'])>=15 and len(rep['positives'])==3
    dump(root/'test-report.json',rep);print('PASS',len(rep['positives']),len(rep['actual_pdf_negatives']),len(rep['authority_negatives']),flush=True)
if __name__=='__main__':run()
