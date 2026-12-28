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
                rows=observations(values)
                for r in rows:r["feature_ref"]={"intended":"A","other_hole":"B","fixed_coordinates":"fixed"}[name]
                self.assertEqual(assess(rows),"declared_trace_"+name)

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

    def test_reject_malformed_or_wrong_control_address(self):
        for rows in (None, {}, [None]*4):
            self.assertEqual(assess(rows),"unconfirmed: malformed trace")
        for name in ("other_hole","fixed_coordinates"):
            rows=observations(EXPECTED[name]) # Wrong declared A address
            self.assertEqual(assess(rows),"unconfirmed: value matches but graphic address not verified")
        rows=observations(EXPECTED["intended"])
        rows[0]["stock_x"]=True
        self.assertTrue(assess(rows).startswith("unconfirmed"))

    def test_reject_nonfinite_and_overflowing_inputs(self):
        for field in ("value","stock_x"):
            for v in (10**1000,float("inf"),float("nan")):
                with self.subTest(field=field,value_type=type(v).__name__):
                    rows=observations(EXPECTED["intended"])
                    rows[1][field]=v
                    self.assertTrue(assess(rows).startswith("unconfirmed:"))

    def test_reject_stage_permutation(self):
        rows=observations(EXPECTED["intended"])
        rows[1],rows[2]=rows[2],rows[1]
        self.assertTrue(assess(rows).startswith("unconfirmed: stage"))

    def test_reject_switching_targets(self):
        self.assertEqual(assess(observations([30,33,27,30])),"unconfirmed: unknown trace")


if __name__=="__main__":
    unittest.main()
