import unittest
from copy import deepcopy
from contract import check

def base():
    m=['D-01','03']; d=['D-01-P','02']
    def row(i,a,f,v,s,k='primary',**x):
        return dict(id=i,address=a,field=f,value=v,source=s,kind=k,document=d if s=='drawing' else m,**x)
    return dict(model=dict(designation=m[0],revision=m[1],role='working_emd_confirmed',drawing_ref=d,drawing_ref_confirmed_in_annotation=True,attribute_requirements_explanation_confirmed=True),drawing=dict(designation=d[0],revision=d[1],role='auxiliary',model_ref=m,model_ref_confirmed_in_tt=True),expected=[['hole:L','nominal_mm'],['hole:R','nominal_mm'],['hole:L','upper_mm'],['hole:L','lower_mm'],['hole:R','upper_mm'],['hole:R','lower_mm'],['face:A','ra_um']],rows=[row('g1','hole:L','nominal_mm','20','geometry'),row('g2','hole:R','nominal_mm','20','geometry'),row('a1','hole:L','upper_mm','0.021','annotation','directive'),row('a2','hole:L','lower_mm','0','annotation','directive'),row('a3','hole:R','upper_mm','0.033','attribute'),row('a4','hole:R','lower_mm','0','annotation','directive'),row('ra','face:A','ra_um','1,6','drawing','directive'),row('r1','hole:L','nominal_mm','20.0','annotation','reference',ref_id='g1'),row('r2','hole:R','upper_mm','0.033','drawing','reference',ref_id='a3'),row('s1','face:A','ra_um','6.3','annotation','service')])

class Contract(unittest.TestCase):
    def good(self,b):
        r=check(b);self.assertEqual(r['status'],'SYNTHETIC_CONTRACT_PASSED',r);self.assertFalse(r['manufacturing_release_allowed'])
    def bad(self,b):
        r=check(b);self.assertEqual(r['status'],'REVIEW_REQUIRED',r);self.assertTrue(r['errors']);self.assertFalse(r['manufacturing_release_allowed'])
    def test_base(self): self.good(base())
    def test_default_directive_confirmed_emd(self):
        b=base();del b['rows'][2]['kind'];b['rows'][2]['kind_presence']='confirmed_unmarked';self.good(b)
    def test_no_drawing_confirmed(self):
        b=base();b['drawing']=None;b['model'].pop('drawing_ref');b['model'].pop('drawing_ref_confirmed_in_annotation');b['rows']=[r for r in b['rows'] if r['source']!='drawing'];b['expected'].remove(['face:A','ra_um']);self.good(b)
    def test_mutations(self):
        mutations=[
            ('unknown EMD role',lambda b:b['model'].update(role='STEP')),
            ('wrong draw role',lambda b:b['drawing'].update(role='standalone')),
            ('model references old drawing',lambda b:b['model'].update(drawing_ref=['D-01-P','01'])),
            ('drawing references old model',lambda b:b['drawing'].update(model_ref=['D-01','02'])),
            ('missing reverse link',lambda b:b['model'].pop('drawing_ref')),
            ('old row revision',lambda b:b['rows'][4].update(document=['D-01','02'])),
            ('missing expected',lambda b:b.update(expected=[])),
            ('duplicate expected',lambda b:b['expected'].append(b['expected'][0])),
            ('missing actual req',lambda b:b['rows'].pop(2)),
            ('service cannot replace primary',lambda b:b['rows'][2].update(kind='service')),
            ('unknown kind',lambda b:b['rows'][2].update(kind='guess')),
            ('unknown kind null',lambda b:b['rows'][2].update(kind=None)),
            ('wrong ref same nominal other hole',lambda b:b['rows'][7].update(ref_id='g2')),
            ('unknown reference source',lambda b:b['rows'][7].update(ref_id='none')),
            ('ref wrong field',lambda b:b['rows'][7].update(ref_id='a2')),
            ('ref wrong value',lambda b:b['rows'][7].update(value='20.1')),
            ('ref to service',lambda b:b['rows'][7].update(ref_id='s1')),
            ('drawing tolerance wrong value',lambda b:b['rows'][8].update(value='0.021')),
            ('duplicate ID',lambda b:b['rows'][4].update(id='a1')),
            ('duplicate primary same value',lambda b:b['rows'][7].update(kind='directive')),
            ('conflicting primary',lambda b:b['rows'][7].update(kind='directive',value='20.1')),
            ('geometry missing role',lambda b:b['rows'][0].pop('kind')),
            ('unknown source',lambda b:b['rows'][0].update(source='pixel')),
            ('typed numeric ambiguous',lambda b:b['rows'][0].update(value=20)),
            ('nonfinite',lambda b:b['rows'][0].update(value='NaN')),
            ('zero diameter',lambda b:b['rows'][0].update(value='0')),
            ('inverted limits',lambda b:b['rows'][3].update(value='0.03')),
            ('unknown field',lambda b:b['rows'][0].update(field='unknown')),
            ('no drawing record',lambda b:b.update(drawing=None)),
            ('drawing identity same as model',lambda b:b['drawing'].update(designation='D-01',revision='03')),
            ('tolerance not derived from geometry',lambda b:b['rows'][4].update(source='geometry')),
            ('unknown unit field',lambda b:b['rows'][4].update(field='upper_inch')),
            ('empty address',lambda b:b['rows'][0].update(address='')),
        ]
        for name,change in mutations:
            with self.subTest(name=name): b=base();change(b);self.bad(b)
    def test_independent_adversarial(self):
        def unread(b):
            del b['rows'][2]['kind'];b['rows'][2]['kind_presence']='recognition_unknown'
        mutations=[
            ('missing attribute requirement explanation',lambda b:b['model'].pop('attribute_requirements_explanation_confirmed')),
            ('unread kind',unread),
            ('annotation ref to directive',lambda b:b['rows'].append(dict(b['rows'][7],id='new_Ref',field='upper_mm',value='0.021',ref_id='a1'))),
            ('inverted unlisted interval',lambda b:b['rows'].extend([dict(b['rows'][2],id='new_u',address='hole:extra',value='0'),dict(b['rows'][3],id='new_l',address='hole:extra',value='1')])),
            ('model drawing link guessed',lambda b:b['model'].update(drawing_ref_confirmed_in_annotation=False)),
            ('drawing model link guessed',lambda b:b['drawing'].update(model_ref_confirmed_in_tt=False)),
            ('underscore token',lambda b:b['rows'][0].update(value='2_0')),
        ]
        for name,change in mutations:
            with self.subTest(name=name): b=base();change(b);self.bad(b)
if __name__=='__main__':unittest.main()
