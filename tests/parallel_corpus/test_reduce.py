"""Reduction checks: no invented sheets and no loss of cross-worker uniqueness."""
from pathlib import Path
import sys,copy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from verify_corpus_parallel import combine,group_rows

def row(i,profile='test'):
 return {'id':str(i),'profile':profile,'pdf_sha256':str(i)*64}
def accepted(r,sig):return {**r,'status':'passed','evidence':{'pdf_sha256':r['pdf_sha256'],'shape_signature':sig},'normative_screen':{'complete_normative_review':False,'findings':[]}}
def report(rows):return {'target':500,'verified_training_sheets':len(rows),'sheets':rows,'manufacturing_release_allowed':False,'complete_normative_review':False}
a,b=row(1),row(2);m={'target':500,'sheets':[a,b]};outputs=[(report([accepted(a,'one')]),[a]),(report([accepted(b,'two')]),[b])]
assert combine(m,outputs)['verified_training_sheets']==2
r=copy.deepcopy(outputs);r[1][0]['sheets'][0]['evidence']['shape_signature']='one';assert combine(m,r)['verified_training_sheets']==1 and combine(m,r)['cross_worker_duplicate_ids']==['2']
for mutate in (
 lambda x:x.pop(),
 lambda x:x[1][0]['sheets'][0].update(id='1'),
 lambda x:x[0][0].update(verified_training_sheets=2),
 lambda x:x[1][0]['sheets'][0].update(pdf_sha256='wrong'),
 lambda x:x[1][0]['sheets'][0]['evidence'].update(pdf_sha256='wrong'),
 lambda x:x[1][0]['sheets'][0]['normative_screen'].update(complete_normative_review=True),
 lambda x:x[0][0].update(manufacturing_release_allowed=True),
 lambda x:x[0][0]['sheets'][0].update(status='unknown'),
 lambda x:x[0][0]['sheets'][0].update(elapsed_ms=-1),
):
 r=copy.deepcopy(outputs);mutate(r)
 try:combine(m,r)
 except ValueError:pass
 else:raise AssertionError('bad child report accepted')
rows=[row(1,'native_shaft'),row(2,'native_manifold'),row(3),row(4,'two_gear_shaft')];groups=group_rows(rows,3);assert any({r['profile'] for r in g}>={'native_shaft','native_manifold'} for g in groups);assert sorted(r['id'] for g in groups for r in g)==sorted(r['id'] for r in rows)
rows=[row(i,'native_shaft' if i==1 else 'native_manifold' if i==2 else 'test') for i in range(1,19)]
groups=group_rows(rows,6)
assert len(groups)==6 and any({r['profile'] for r in g}>={'native_shaft','native_manifold'} for g in groups)
assert len({r['id'] for g in groups for r in g})==len(rows) and sum(map(len,groups))==len(rows)
for jobs in (0,7,True):
 try:group_rows(rows,jobs)
 except ValueError:pass
 else:raise AssertionError('unsupported group count')
print('PASS: 2 valid reductions, 9 rejected reports, native-pair grouping, 6-way distinct allocation and 3 out-of-range rejections')
