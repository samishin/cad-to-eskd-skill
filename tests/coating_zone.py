"""Два одинаковых итоговых Ø, разная толщина; зоны и неопределённость независимы."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from coating_stage import interval
from coating_zone import check_local_thickness

IDS = dict(designation="СПУРВ.ТЕСТ", revision="01", surface_id="wall-A",
           entry_face_id="entry-top", layer_id="Zn", stage="after")
REQ = dict(IDS, requirement_ref="Учебная КД 01, зона А",
           decision_rule="closed_interval", start_depth_um=16000,
           end_depth_um=20000, min_thickness_um=8)
OBS = dict(IDS, quantity="coating_thickness", footprint_start_um=17800,
           footprint_end_um=18200, method_suitable_for_location=True,
           method_ref="Учебный протокол", record_ref="Синтетический обмер 1",
           specimen_id="sample-1", is_expanded_uncertainty=True,
           thickness_um=10, uncertainty_um=1)


class CoatingZone(unittest.TestCase):
    def test_equal_final_diameter_and_equal_entry_are_not_evidence(self):
        for before, local, expected in ((10040, 10, "local_conforms_by_interval"),
                                       (10026, 3, "local_does_not_conform_by_interval")):
            with self.subTest(local=local):
                d = interval((before, before), (local, local), (local, local), surface="internal")
                self.assertEqual(d, (10020, 10020))
                mouth = dict(OBS, footprint_start_um=0, footprint_end_um=200)
                self.assertEqual(check_local_thickness(REQ, mouth)["reason"], "outside_required_zone")
                reading = check_local_thickness(REQ, dict(OBS, thickness_um=local))
                self.assertEqual(reading["state"], expected)
                self.assertFalse(reading["release_allowed"])

    def test_incomplete_or_wrong_binding(self):
        for key, value in (("revision", "02"), ("surface_id", "wall-B"),
                           ("entry_face_id", "bottom"), ("layer_id", "top-coat"),
                           ("stage", "before"), ("quantity", "diameter")):
            with self.subTest(key=key):
                verdict = check_local_thickness(REQ, dict(OBS, **{key: value}))
                self.assertEqual(verdict["reason"], "wrong_quantity_or_binding")
        for patch in (dict(footprint_start_um=15999), dict(footprint_end_um=20001),
                      dict(footprint_end_um=17799), dict(footprint_start_um=True)):
            self.assertEqual(check_local_thickness(REQ, dict(OBS, **patch))["reason"],
                             "outside_required_zone")

    def test_missing_definition_or_method(self):
        for patch in (dict(min_thickness_um=None), dict(requirement_ref=" "),
                      dict(start_depth_um=20000), dict(decision_rule=None)):
            self.assertEqual(check_local_thickness(dict(REQ, **patch), OBS)["reason"],
                             "missing_requirement")
        for patch in (dict(method_suitable_for_location=False), dict(specimen_id=""),
                      dict(method_ref=None), dict(is_expanded_uncertainty=False)):
            self.assertEqual(check_local_thickness(REQ, dict(OBS, **patch))["reason"],
                             "method_or_uncertainty_unconfirmed")
        self.assertEqual(check_local_thickness(REQ, None)["reason"], "missing_local_measurement")
        for value in (None, -1, True):
            self.assertEqual(check_local_thickness(REQ, dict(OBS, uncertainty_um=value))["reason"],
                             "invalid_measurement")

    def test_closed_interval_at_limit(self):
        for v, state in ((6, "local_does_not_conform_by_interval"),
                         (7, "local_inconclusive_interval"), (8, "local_inconclusive_interval"),
                         (9, "local_conforms_by_interval")):
            result = check_local_thickness(REQ, dict(OBS, thickness_um=v))
            self.assertEqual(result["state"], state)
            self.assertEqual(result["interval_um"], (v - 1, v + 1))
            self.assertFalse(result["release_allowed"])


if __name__ == "__main__":
    unittest.main()
