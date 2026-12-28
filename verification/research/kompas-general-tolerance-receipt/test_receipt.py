from copy import deepcopy
from receipt import verify,sha,DECL,NOTE
import json
from pathlib import Path
D=lambda k,c,n,r='working',**kw:dict(feature_id=k,kind=c,nominal=n,role=r,unit='deg' if c=='angle' else 'mm',**kw)
A={'declaration':DECL,'note':NOTE,'model_sha256':'a'*64,'pdf_sha256':'b'*64,'tolerance_file_sha256':'c'*64,'rows':[D('length','linear','2'),D('edge','chamfer_height','2'),D('r','outer_edge_radius','3.01'),D('ang','angle','45',short_side_mm='10'),D('explicit','linear','10',deviations=['-.02','.04']),D('reference','linear','2',r='reference'),D('basic','linear','2',r='theoretical_exact')]}
O=lambda r,s,l,t=None:dict(feature_id=r['feature_id'],kind=r['kind'],role=r['role'],nominal=r['nominal'],unit=r['unit'],applied_source=s,limits=l,table=t,**({'short_side_mm':r['short_side_mm']} if 'short_side_mm' in r else {}))
R={'scope':'synthetic_mock','authority_sha256':sha(A),'model_sha256':A['model_sha256'],'pdf_sha256':A['pdf_sha256'],'observed_note':NOTE,'document_general_enabled':True,'tolerance_file_state':'observed_available','tolerance_file_sha256':'c'*64,'observed_class':'m','observations':[O(A['rows'][0],'general_m',['1.90','2.1'],1),O(A['rows'][1],'general_m',['1.8','2.2'],2),O(A['rows'][2],'general_m',['2.51','3.51'],2),O(A['rows'][3],'general_m',['44','46'],3),O(A['rows'][4],'individual',['9.98','10.04']),O(A['rows'][5],'none',None),O(A['rows'][6],'none',None)]}
results=[]
def check(name,a=A,r=R,trust=None,good=False):
 x=verify(a,trust or sha(a),r);assert (x['status']=='MOCK_MATCH')==good,(name,x);assert x['manufacturing_release_allowed'] is False and x['native_observation'] is False;results.append({'name':name,**x})
check('seven features',good=True); r=deepcopy(R);r['observations'].reverse();check('reordered exact identities',r=r,good=True)
for k,v in [('scope','native'),('authority_sha256','d'*64),('model_sha256','d'*64),('pdf_sha256','d'*64),('observed_note',''),('document_general_enabled',False),('tolerance_file_state','missing'),('tolerance_file_sha256',''),('tolerance_file_sha256','d'*64),('observed_class','f')]:
 r=deepcopy(R);r[k]=v;check(k,r=r)
for k,v in [('kind','linear'),('role','reference'),('nominal','3'),('unit','deg'),('applied_source','individual'),('table',1),('limits',['1.9','2.1']),('limits',['2.2','1.8']),('limits',['NaN','2.2']),('limits',[True,'2.2']),('limits',[1.8,2.2]),('limits',['1.8'])]:
 r=deepcopy(R);r['observations'][1][k]=v;check('edge '+k+' '+str(v),r=r)
for title,i,k,v in [('rounding',2,'limits',['2.51','3.5101']),('angle side',3,'short_side_mm','10.001'),('angle table',3,'table',1),('individual override',4,'applied_source','general_m'),('individual table',4,'table',1),('reference applied',5,'applied_source','general_m'),('basic limits',6,'limits',['1.9','2.1'])]:
 r=deepcopy(R);r['observations'][i][k]=v;check(title,r=r)
r=deepcopy(R);r['observations'][1]['feature_id']='length';check('duplicate observation',r=r)
r=deepcopy(R);r['observations'].pop();check('missing row',r=r)
r=deepcopy(R);r['observations'].append({**r['observations'][0],'feature_id':'extra'});check('unexpected row',r=r)
for title,k,v in [('small edge','nominal','0.49'),('fit unsupported','fit','h7'),('other standard','other_standard','GOST-other')]:
 a=deepcopy(A);a['rows'][1][k]=v;r=deepcopy(R);r['authority_sha256']=sha(a)
 if k=='nominal':r['observations'][1][k]=v
 check(title,a,r)
a=deepcopy(A);a['declaration']={**DECL,'process':'casting'};r=deepcopy(R);r['authority_sha256']=sha(a);check('unsupported process',a,r)
a=deepcopy(A);a['rows'][1]['nominal']='3';r=deepcopy(R);r['authority_sha256']=sha(a);check('tampered authority',a,r,trust=sha(A))
print(json.dumps({'scope':'synthetic only','positive':sum(x['status']=='MOCK_MATCH' for x in results),'negative':sum(x['status']=='BLOCKED' for x in results),'results':results},ensure_ascii=False,indent=2))
