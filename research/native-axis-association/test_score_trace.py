import unittest
from score_trace import EXPECTED_STAGES, EXPECTED, assess


def observations(vals):
    return [dict(stage=s,value=v,stock_x=80,same_drawing=True,
                 reopened_after_rebuild=True, model_revision_verified=True,
                 base_ref="X0",feature_ref="A")
            for s,v in zip(EXPECTED_STAGES,vals)]


class TraceTest(unittest.TestCase):
    def test_controls(self):
        for name,values in EXPECTED.items():
            with self.subTest(name=name):
                self.assertEqual(assess(observations(values)),name)

    def test_reject_incomplete_evidence(self):
        for field,value,reason in (
            ("feature_ref","B","value matches"),
            ("model_revision_verified",False,"reference model"),
            ("same_drawing",False,"same rebuilt"),
            ("reopened_after_rebuild",False,"same rebuilt"),
            ("value",True,"invalid value"),
        ):
            with self.subTest(field=field):
                rows=observations(EXPECTED["intended"])
                rows[1][field]=value
                self.assertTrue(assess(rows).startswith("unconfirmed: "+reason))

    def test_reject_stage_permutation(self):
        rows=observations(EXPECTED["intended"])
        rows[1],rows[2]=rows[2],rows[1]
        self.assertTrue(assess(rows).startswith("unconfirmed: stage"))

    def test_reject_switching_targets(self):
        self.assertEqual(assess(observations([30,33,27,30])),"unconfirmed: unknown trace")


if __name__=="__main__":
    unittest.main()
