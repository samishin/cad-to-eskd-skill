from dual_polygon_live import *
from dual_polygon_live_render import render,U
import fitz
BASE=Path(__file__).parent.parent/'verification/dual-polygon-live'
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def reject(name,fn,neg):
    try:fn()
    except (ValueError,AssertionError) as e:neg.append({'mutation':name,'rejection':str(e)[:250]});print('rejected',name,flush=True);return
    raise AssertionError('accepted '+name)
def run():
    report={'positive':[],'negative':[],'manufacturing_release_allowed':False,'counts_toward_target':False}
    ev=BASE/'evidence';ev.mkdir(exist_ok=True)
    for i in [1,2]:
        original=json.loads((BASE/f'live0{i}.json').read_text());a=copy.deepcopy(original);a['step_sha256']=None
        validate(a,False)
        d=ev/f'live0{i}';d.mkdir(exist_ok=True)
        step=d/'model.step';pdf=d/'drawing.pdf';make_model(a,step);a['step_sha256']=sha(step);dump(d/'authority.json',a);render(a,step,pdf);r=verify_pdf(a,step,pdf);dump(d/'raw.json',r);report['positive'].append(r);print('positive',i,flush=True)
    d=ev/'live01';a=json.loads((d/'authority.json').read_text());step=d/'model.step';pdf=d/'drawing.pdf';neg=report['negative']
    def authority(name,mut):
        k=copy.deepcopy(a);mut(k);reject(name,lambda:validate(k),neg)
    for name,mut in [
        ('release',lambda q:q.update(manufacturing_release_allowed=True)),('unknown material',lambda q:q.update(material='Steel')),
        ('normative engagement',lambda q:q.update(functional_scope='engagement')),('wrong orientation',lambda q:q.update(orientation='axis_x')),
        ('missing nominal',lambda q:q['nominals'].pop('flat_x')),('missing deviation',lambda q:q['deviations'].pop('A_phase')),
        ('negative dev',lambda q:q['deviations'].update(A_phase=-.1)),('nan diameter',lambda q:q['nominals'].update(outer_diameter=float('nan'))),
        ('count fractional',lambda q:q['nominals'].update(A_count=5.5)),('count outside',lambda q:q['nominals'].update(B_count=6)),
        ('wall out of range',lambda q:q['nominals'].update(flat_x=36)),('station out of range',lambda q:q['nominals'].update(A_end=31)),
        ('phase outside bounded',lambda q:q['nominals'].update(A_phase=50)),('missing roughness',lambda q:q['roughness'].pop('belt_A')),
        ('unknown parameter',lambda q:q['roughness']['belt_A'].update(parameter='Rq')),('unconfirmed process',lambda q:q['roughness']['belt_A'].update(method='removal')),
        ('missing roughness source',lambda q:q['roughness']['belt_A'].update(source='')),('roughness zero',lambda q:q['roughness']['belt_B'].update(value=0)),
        ('general conflicts with unregulated',lambda q:q['roughness'].update(belt_B={'state':'unregulated','source':'test','reason':'test'})),
        ('missing roughness reason',lambda q:q['roughness'].update(belt_B={'state':'unregulated','source':'test'})),
        ('missing STEP binding',lambda q:q.update(step_sha256=None)),
    ]: authority(name,mut)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        for key in ('A_phase','B_phase','A_inner_r'):
            bad=copy.deepcopy(a);bad['nominals'][key]+=.1;bad['step_sha256']=None;f=p/'mut.step';make_model(bad,f)
            claim=copy.deepcopy(a);claim['step_sha256']=sha(f);reject('real STEP '+key,lambda:inspect(claim,f),neg)
        wrong=copy.deepcopy(a);wrong['step_sha256']='0'*64;reject('unbound wrong STEP digest',lambda:inspect(wrong,step),neg)
        for key,box in [('roughness shelf',(150,141,177,150.5)),('section hatch',(90,100,123,128)),('rear cut',(178,100,190,115)),('table',(600,305,622,312))]:
            f=p/(key+'.pdf')
            with fitz.open(str(pdf)) as doc:
                page=doc[0];page.draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f))
            reject('actual PDF mask '+key,lambda:verify_pdf(a,step,f,glyph=False),neg)
    dump(BASE/'test-report.json',report);print('PASS',len(report['positive']),len(neg),flush=True)
if __name__=='__main__':run()
