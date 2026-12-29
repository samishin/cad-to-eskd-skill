"""Синтетические проверки контракта, без CAD и реальных измерений."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from measurement_method_gate import evaluate, SPEC, PARAMETER


def baseline():
    return {'schema': 1, 'specification': deepcopy(SPEC),
            'rule': {'id': 'GOST 8.051-81:1.1-1.2:table:10-18:IT7',
                     'applicability': 'declared_confirmed', 'reference': 'EDU-RULE'},
            'method': {
                'range': {'unit': 'um', 'lower':'10000', 'upper':'18500',
                          'status':'declared_confirmed', 'reference':'EDU-RANGE'},
                'parameter': {'quantity':PARAMETER, 'status':'declared_confirmed', 'reference':'EDU-PARAM'},
                'error': {'unit':'um', 'quantity':'whole_scheme_max_error', 'value':'4',
                          'status':'declared_confirmed', 'reference':'EDU-SCHEME'}}}

class Tests(unittest.TestCase):
    def state(self, row, state):
        r = evaluate(row)
        self.assertEqual(r['state'], state)
        for k in ('measurement_taken','part_conformity_established','method_approved',
                  'manufacturing_release_allowed','drawing_change_allowed'):
            self.assertIs(r[k], False)

    def modified(self, item, **updates):
        r = baseline(); r['method'][item].update(updates); return r

    def test_seven_cases(self):
        for row, state in (
            (self.modified('range',lower='12000',upper='16000'),'range_does_not_cover_field'),
            (self.modified('range',lower='18000',upper='35000'),'range_does_not_cover_field'),
            (self.modified('error',quantity='instrument_accuracy',value='5'),'scheme_error_not_established'),
            (self.modified('parameter',quantity='three_point_bore_diameter',status='unknown',reference=None),'parameter_not_established'),
            (self.modified('error',value='6'),'scheme_error_exceeds_limit'),
            (baseline(),'candidate_for_review_only'),
            (self.modified('error',value='5'),'candidate_for_review_only')):
            with self.subTest(state=state): self.state(row,state)

    def test_exact_threshold_not_rounded(self):
        self.state(self.modified('error',value='5.000001'),'scheme_error_exceeds_limit')
        self.state(self.modified('error',value='4.999999'),'candidate_for_review_only')

    def test_range_edges_inclusive(self):
        self.state(self.modified('range',lower='16000',upper='16018'),'candidate_for_review_only')
        self.state(self.modified('range',lower='16000.000001',upper='16018'),'range_does_not_cover_field')
        self.state(self.modified('range',lower='16000',upper='16017.999999'),'range_does_not_cover_field')

    def test_unknown_range_not_counted(self):
        self.state(self.modified('range',status='unknown',reference=None),'range_not_established')
        self.state(self.modified('range',lower=None,upper=None,status='unknown',reference=None),'range_not_established')

    def test_rule_unknown_or_other_stops(self):
        for status, ref in [('unknown',None),('declared_mismatch','EDU-OTHER')]:
            r=baseline();r['rule'].update(applicability=status,reference=ref)
            self.state(r,'rule_not_established')

    def test_method_parameter_mismatch(self):
        self.state(self.modified('parameter',quantity='three_point_bore_diameter',status='declared_mismatch'),'parameter_mismatch')

    def test_non_scheme_quantities_not_substituted(self):
        for q in ('instrument_accuracy','resolution','repeatability','standard_uncertainty','expanded_uncertainty'):
            with self.subTest(q=q): self.state(self.modified('error',quantity=q,value='0.1'),'scheme_error_not_established')

    def test_unknown_error(self):
        self.state(self.modified('error',status='unknown',reference=None),'scheme_error_not_established')
        self.state(self.modified('error',quantity=None,value=None,status='unknown',reference=None),'scheme_error_not_established')

    def test_explicit_mismatch_on_range(self):
        self.state(self.modified('range',status='declared_mismatch'),'range_does_not_cover_field')

    def test_invalid_numbers(self):
        for v in (True,5,5.0,'-0.1','+5','5e0','NaN','Infinity','5 um','05','5.0000001',' 5'):
            with self.subTest(v=v), self.assertRaises(ValueError): evaluate(self.modified('error',value=v))

    def test_invalid_units(self):
        for key in ('range','error'):
            with self.subTest(key=key),self.assertRaises(ValueError): evaluate(self.modified(key,unit='mm'))

    def test_incomplete_bounds(self):
        with self.assertRaises(ValueError): evaluate(self.modified('range',lower=None))
        with self.assertRaises(ValueError): evaluate(self.modified('range',lower=None,upper=None))
        with self.assertRaises(ValueError): evaluate(self.modified('range',lower='20000',upper='15000'))

    def test_missing_evidence(self):
        for key in ('range','parameter','error'):
            with self.subTest(key=key),self.assertRaises(ValueError): evaluate(self.modified(key,reference=None))
        with self.assertRaises(ValueError): evaluate(self.modified('parameter',status='unknown'))

    def test_false_authority_rejected(self):
        for key,value in [('source_kind','step'),('fit','h7'),('field_um',['16000','16017']),('parameter','other'),('nominal_um','16001')]:
            r=baseline();r['specification'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): evaluate(r)

    def test_unknown_fields_cannot_evade(self):
        r=baseline();r['method']['error']['conflict']=True
        with self.assertRaises(ValueError): evaluate(r)
        r=baseline();r['approved']=True
        with self.assertRaises(ValueError): evaluate(r)

    def test_conflicting_quantity(self):
        with self.assertRaises(ValueError): evaluate(self.modified('parameter',quantity='three_point_bore_diameter'))
        with self.assertRaises(ValueError): evaluate(self.modified('parameter',status='declared_mismatch'))

    def test_wrong_rule_or_schema(self):
        r=baseline();r['rule']['id']='OTHER'
        with self.assertRaises(ValueError): evaluate(r)
        r=baseline();r['schema']=True
        with self.assertRaises(ValueError): evaluate(r)
        r=baseline();r['rule']['id']=None
        with self.assertRaises(ValueError): evaluate(r)

    def test_incomplete_error(self):
        for change in ({'quantity':None},{'value':None},{'quantity':'arbitrary'}):
            with self.subTest(change=change),self.assertRaises(ValueError): evaluate(self.modified('error',**change))

if __name__ == '__main__': unittest.main(verbosity=2)
