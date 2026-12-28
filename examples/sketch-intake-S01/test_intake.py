import copy,json,tempfile,hashlib
from pathlib import Path
from intake import *
ROOT=Path(__file__).parent
def read(n):return json.loads((ROOT/'fixtures'/f'{n}.json').read_text())
def fixture_approval(r):
    return {'purpose':'synthetic_fixture_only','review_sha256':digest(r),'nominals_mm':r['nominals_mm'],'geometry_contract':EXPECTED.copy(),'explicit_reviewed_by':'synthetic test fixture, NOT user','affirm_all_visible_labels_and_hidden_geometry':True,'manufacturing_release_allowed':False}
def rej(fn,label):
    try:fn()
    except Blocked as e:return {'case':label,'result':'rejected','reason':str(e)}
    raise AssertionError('unsafe acceptance '+label)
def clone(fn,v):d=copy.deepcopy(v);fn(d);return d
def get(d,k):return next(o for o in d['observations'] if o['field']==k)
def run():
    x=ROOT/'fixtures/skew.jpg';d=read('skew');r=review(x,d);c=fixture_approval(r)
    p=[]
    for name in ('flat','skew'):
        im=ROOT/'fixtures'/f'{name}.jpg';obs=read(name);reviewed=review(im,obs);conf=fixture_approval(reviewed)
        out=ROOT/'output';target=out/f'{name}.step'
        if target.exists():target.unlink()
        proof=create_step(im,obs,conf,target,allow_synthetic_fixture=True);p.append(proof)
        for k,content in [('review',reviewed),('approval-test-only',conf),('proof',proof)]:
            (out/f'{name}-{k}.json').write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n')
    assert p[0]['nominals_mm']==p[1]['nominals_mm']
    assert p[0]['step_roundtrip']==p[1]['step_roundtrip']
    n=[]
    bad=[
        ('invalid raw text type',lambda a:get(a,'width').update(raw_text=None)),
        ('invalid field type',lambda a:get(a,'width').update(field=[])),
        ('missing thickness',lambda a:a['observations'].remove(get(a,'thickness'))),
        ('missing hole axis evidence',lambda a:a['observations'].remove(get(a,'through'))),
        ('missing datum',lambda a:a['observations'].remove(get(a,'datum'))),
        ('missing edge statement',lambda a:a['observations'].remove(get(a,'edge'))),
        ('unreadable width',lambda a:get(a,'width').update(state='ambiguous')),
        ('pixel-derived source',lambda a:get(a,'width').update(source='pixel_to_mm')),
        ('pixel scale field',lambda a:a.update(mm_per_pixel=0.15)),
        ('forged bbox',lambda a:get(a,'x').update(pixel_box=[-1,0,20,20])),
        ('duplicate crop distinct dimension',lambda a:get(a,'x').update(pixel_box=get(a,'y')['pixel_box'])),
        ('conflicting repeated nominal',lambda a:a['observations'].append({**get(a,'length'),'raw_text':'81','nominal_mm':'81'})),
        ('nominal/raw text mismatch',lambda a:get(a,'length').update(nominal_mm='81')),
        ('diameter prefix absent',lambda a:get(a,'diameter').update(raw_text='12')),
        ('thickness prefix absent',lambda a:get(a,'thickness').update(raw_text='8')),
        ('negative nominal',lambda a:get(a,'thickness').update(raw_text='s=-8',nominal_mm='-8')),
        ('nonfinite nominal',lambda a:get(a,'thickness').update(raw_text='s=NaN',nominal_mm='NaN')),
        ('hole intersects edge',lambda a:get(a,'x').update(raw_text='3',nominal_mm='3')),
        ('hole tangent edge',lambda a:get(a,'x').update(raw_text='6',nominal_mm='6')),
        ('other hidden feature unsupported',lambda a:a['observations'].append({**get(a,'notes'),'field':'hidden_pocket'})),
        ('fake image dimensions',lambda a:a.update(image_size_px=[1,1])),
        ('guessed material',lambda a:a.update(material='Steel')),
    ]
    for label,mut in bad:n.append(rej(lambda:review(x,clone(mut,d)),label))
    n.append(rej(lambda:review(ROOT/'fixtures/flat.jpg',d),'image substitution'))
    b=[
      ('no explicit affirmation',lambda a:a.update(affirm_all_visible_labels_and_hidden_geometry=False)),
      ('review digest tamper',lambda a:a.update(review_sha256='0'*64)),
      ('nominal approval mismatch',lambda a:a['nominals_mm'].update(length='81')),
      ('blind hole unknown',lambda a:a['geometry_contract'].update(hole_termination='unknown')),
      ('additional unseen hole',lambda a:a['geometry_contract'].update(hole_count=2)),
      ('edge chamfer unknown',lambda a:a['geometry_contract'].update(edge_geometry='unknown')),
      ('geometry other features unknown',lambda a:a['geometry_contract'].update(other_features='unknown')),
      ('hole axis unknown',lambda a:a['geometry_contract'].update(hole_axis='unknown')),
      ('mirrored axes',lambda a:a['geometry_contract'].update(x_direction='left')),
      ('units inconsistent',lambda a:a['geometry_contract'].update(units='inch')),
      ('missing reviewer',lambda a:a.update(explicit_reviewed_by='')),
      ('unauthorized manufacturing',lambda a:a.update(manufacturing_release_allowed=True)),
      ('smuggled Ra',lambda a:a.update(roughness='1.6')),
      ('simulated approval presented as real',lambda a:a.update(purpose='model_review_only')),
    ]
    for label,mut in b:n.append(rej(lambda:approve(x,d,clone(mut,c),allow_synthetic_fixture=True),label))
    n.append(rej(lambda:approve(x,d,c),'synthetic fixture without explicit fixture switch'))
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/'blocked.step'
        n.append(rej(lambda:create_step(x,d,clone(lambda a:a.update(affirm_all_visible_labels_and_hidden_geometry=False),c),target,allow_synthetic_fixture=True),'no exported STEP without approval'))
        assert not target.exists()
        n.append(rej(lambda:verify_step(ROOT/'output/skew.step',{**r['nominals_mm'],'x':'31'}),'round-trip wrong hole coordinate'))
        n.append(rej(lambda:verify_step(ROOT/'output/skew.step',{**r['nominals_mm'],'diameter':'13'}),'round-trip wrong hole diameter'))
    out={'positive_cases':len(p),'negatives_rejected':len(n),'negatives':n,'same_nominal_geometry_despite_photo_perspective':True,'ocr_executed':False,'production_release_allowed':False}
    (ROOT/'output/report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
