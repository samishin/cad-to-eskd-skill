"""Synthetic fixture records; no real names, signatures, or production approvals generated."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from form1_requirements import assess, SCHEMA, main
def f(v):return {"state":"confirmed","value":v,"source_ref":"Учебная фикстура теста, не документ о фактах."}
def omit(b):return {"state":"blank_allowed","basis":b,"source_ref":"Тестовый источник применимости"}
def na(b):return {"state":"not_applicable","basis":b,"source_ref":"Тестовый источник применимости"}
class Form1(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'fixture.step';self.path.write_bytes(b'ISO-10303-21;\nEND-ISO-10303-21;\n')
        self.hash=hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.c={"schema":SCHEMA,"step_sha256":self.hash,"document_kind":f("part"),"medium":f("paper"),"name":f("Учебная плита"),
                "designation":f("TEST.0001"),"organization":f("TEST-ORG-CODE"),"material":f("Сталь 45 ГОСТ 1050-2013"),
                "scale":f("1:1"),"sheet_count":f(1),"stage":f("prototype"),"litera_policy":f("not_required_here"),"mass":omit("prototype_part")}
    def tearDown(self):self.temp.cleanup()
    def result(self,d=None,p=None):return assess(self.c if d is None else d,self.path if p is None else p)
    def codes(self,r):return {q["code"] for q in r["questions"]}
    def field(self,r,k):return r["fields"][k]["state"]
    def calc(self):
        return f({"method":"calculated","step_sha256":self.hash,"designation":"TEST.0001","volume_mm3":"100000",
                  "density_kg_m3":"7850","volume_ref":"Тестовое значение объёма","density_ref":"Тестовый источник плотности",
                  "display_unit":"kg","decimal_places":3})
    def weighed(self):
        return f({"method":"weighed","step_sha256":self.hash,"designation":"TEST.0001","measurement_ref":"Тестовая фикстура",
                  "quantity":"785","unit":"g","display_unit":"kg","decimal_places":3})
    def test_part_ok_no_release(self):
        r=self.result();self.assertTrue(r["ready_for_review"]);self.assertFalse(r["manufacturing_release_allowed"]);self.assertFalse(r["signature_rendering_allowed"])
        self.assertEqual(self.field(r,"mass"),"blank_allowed");self.assertNotIn("5",r["form1_display_candidates"])
    def test_single_sheet_number_optional(self):
        r=self.result();self.assertEqual(self.field(r,"sheet_number"),"blank_allowed");self.assertEqual(r["form1_display_candidates"]["8"],"1")
        self.assertNotIn("7",r["form1_display_candidates"])
    def test_explicit_unknown_optional_graphs(self):
        self.c["sheet_number"]={"state":"unknown"};self.c["revision"]={"state":"unknown"}
        r=self.result();self.assertEqual(self.field(r,"sheet_number"),"blank_allowed");self.assertEqual(self.field(r,"revision"),"blank_allowed")
        self.assertTrue(r["ready_for_review"])
    def test_missing_hash_is_unknown(self):
        self.c["step_sha256"]=None;r=self.result();self.assertEqual(self.field(r,"step_sha256"),"unknown");self.assertFalse(r["may_generate_unsigned_preview"])
    def test_multiple_needs_number(self):
        self.c["sheet_count"]=f(3);r=self.result();self.assertEqual(self.field(r,"sheet_number"),"unknown");self.assertFalse(r["drawing_inputs_complete"])
        self.c["sheet_number"]=f(4);self.assertEqual(self.field(self.result(),"sheet_number"),"invalid")
        self.c["sheet_number"]=f(2);self.assertEqual(self.result()["form1_display_candidates"]["7"],"2")
    def test_assembly_material_na(self):
        self.c["document_kind"]=f("assembly");self.c["designation"]=f("TEST.0001 СБ");self.c.pop("material");self.c["mass"]=f({"method":"calculated","step_sha256":self.hash,"designation":"TEST.0001 СБ","volume_mm3":"100000","density_kg_m3":"7850","volume_ref":"Тест объёма","density_ref":"Тест плотности","display_unit":"kg","decimal_places":3})
        r=self.result();self.assertEqual(self.field(r,"material"),"not_applicable");self.assertNotIn("3",r["form1_display_candidates"]);self.assertEqual(r["form1_display_candidates"]["5"],"0,785")
    def test_assembly_unknown_material_not_required(self):
        self.c["document_kind"]=f("assembly");self.c["material"]={"state":"unknown"};self.assertEqual(self.field(self.result(),"material"),"not_applicable")
    def test_assembly_material_bad(self):
        self.c["document_kind"]=f("assembly");r=self.result();self.assertIn("MATERIAL_SCOPE",self.codes(r))
    def test_part_material_missing_ref(self):
        self.c["material"]={"state":"confirmed","value":"Сталь 45"};r=self.result();self.assertEqual(self.field(r,"material"),"invalid")
    def test_part_material_false_na(self):
        self.c["material"]=na("not_a_part_drawing");self.assertIn("INVALID_OMISSION",self.codes(self.result()))
    def test_missing_organization(self):
        self.c.pop("organization");r=self.result();self.assertEqual(self.field(r,"organization"),"unknown");self.assertFalse(r["drawing_inputs_complete"])
    def test_placeholder_org(self):
        self.c["organization"]=f(" Учебный образец ");r=self.result();self.assertEqual(self.field(r,"organization"),"invalid");self.assertNotIn("9",r["form1_display_candidates"])
    def test_wrong_hash(self):
        self.c["step_sha256"]="0"*64;r=self.result();self.assertIn("STEP_HASH_MISMATCH",self.codes(r));self.assertFalse(r["may_generate_unsigned_preview"]);self.assertEqual(r["form1_display_candidates"],{})
    def test_missing_file(self):
        r=assess(self.c);self.assertIn("STEP_NOT_READ",self.codes(r));self.assertFalse(r["step_sha256_verified"])
    def test_scale_nonstandard(self):
        self.c["scale"]=f("3:1");self.assertEqual(self.field(self.result(),"scale"),"invalid")
        self.c["scale"]=f("2,5:1");self.assertEqual(self.result()["form1_display_candidates"]["6"],"2,5:1")
        self.c["scale"]=f("200:1");self.assertIn("SPECIAL_SCALE_REVIEW",self.codes(self.result()))
    def test_assembly_mass_not_optional(self):
        self.c["document_kind"]=f("assembly");self.c.pop("material");self.assertIn("INVALID_OMISSION",self.codes(self.result()))
    def test_installation_mass_omission(self):
        self.c["document_kind"]=f("installation");self.c.pop("material");self.c.pop("stage");self.c["mass"]=omit("installation_or_outline")
        r=self.result();self.assertEqual(self.field(r,"mass"),"blank_allowed");self.assertEqual(self.field(r,"stage"),"not_applicable")
    def test_oneoff_part_mass_omission(self):
        self.c["stage"]=f("O1_or_later");self.c["production_context"]=f("one_off");self.c["mass"]=omit("one_off_part")
        self.assertEqual(self.field(self.result(),"mass"),"blank_allowed")
    def test_calc(self):
        self.c["mass"]=self.calc();self.assertEqual(self.result()["form1_display_candidates"]["5"],"0,785")
    def test_mass_stale(self):
        self.c["mass"]=self.calc();self.c["mass"]["value"]["step_sha256"]="1"*64;self.assertIn("MASS_SOURCE",self.codes(self.result()))
    def test_mass_missing_density_authority(self):
        self.c["mass"]=self.calc();del self.c["mass"]["value"]["density_ref"];self.assertIn("MASS_SOURCE",self.codes(self.result()))
    def test_O1_calculation_not_justified(self):
        self.c["stage"]=f("O1_or_later");self.c["mass"]=self.calc();self.assertIn("MASS_SOURCE",self.codes(self.result()))
        self.c["mass"]["value"].update(exception="heavy",exception_ref="Подтверждённое исключение теста",government_order=True)
        self.assertIn("MASS_SOURCE",self.codes(self.result()))
        self.c["mass"]["value"]["customer_approval_ref"]="Тестовая ссылка на согласование";self.assertEqual(self.result()["form1_display_candidates"]["5"],"0,785")
    def test_O1_weighed(self):
        self.c["stage"]=f("O1_or_later");self.c["mass"]=self.weighed();self.assertEqual(self.result()["form1_display_candidates"]["5"],"0,785")
    def test_no_litera_if_policy_not_required(self):
        self.assertEqual(self.field(self.result(),"litera"),"blank_allowed")
        self.c["litera_policy"]=f("required_here");self.assertEqual(self.field(self.result(),"litera"),"unknown")
        self.c["litera"]=f("О1");self.assertEqual(self.result()["form1_display_candidates"]["4"],"О1")
    def test_signed_roles_only_real_evidence_refs(self):
        r=self.result();self.assertEqual(self.field(r,"signed_developer"),"unknown")
        d={"surname":"Фамилия", "date":"01.01.2026","status":"signed","method":"handwritten","record_ref":"Учебная фикстура","document_version_ref":"Версия тестовой фикстуры","step_sha256":self.hash,"designation":"TEST.0001"}
        self.c["signed_actions"]={"developer":f(d)};self.assertEqual(self.field(self.result(),"signed_developer"),"invalid")
        d["surname"]="ТЕСТОВЫЙ_ОБЪЕКТ";d["signature_image"]="malformed";r=self.result();self.assertEqual(self.field(r,"signed_developer"),"invalid");self.assertFalse(r["signature_rendering_allowed"])
        d.pop("signature_image");r=self.result();self.assertEqual(self.field(r,"signed_developer"),"confirmed");self.assertNotIn(d["surname"],json.dumps(r,ensure_ascii=False));self.assertFalse(r["manufacturing_release_allowed"])
    def test_electronic_records_not_printed_required(self):
        self.c["medium"]=f("electronic")
        r=self.result();self.assertTrue(r["ready_for_review"]);self.assertFalse(r["signature_rendering_allowed"])
        self.c["signed_actions"]={"developer":f({"surname":"ТЕСТОВЫЙ_ОБЪЕКТ","date":"01.01.26","status":"signed","method":"electronic","record_ref":"Тестовая запись ЭП","document_version_ref":"Версия тестовой фикстуры","step_sha256":self.hash,"designation":"TEST.0001"})}
        self.assertEqual(self.field(self.result(),"signed_developer"),"invalid")
        self.c["signed_actions"]["developer"]["value"]["date"]="01.01.2026";self.assertEqual(self.field(self.result(),"signed_developer"),"confirmed")
    def test_invalid_calendar_date(self):
        self.c["signed_actions"]={"developer":f({"surname":"ТЕСТОВЫЙ_ОБЪЕКТ","date":"31.02.2026","status":"signed","method":"handwritten","record_ref":"Тестовая запись","document_version_ref":"Версия тестовой фикстуры","step_sha256":self.hash,"designation":"TEST.0001"})}
        self.assertEqual(self.field(self.result(),"signed_developer"),"invalid")
    def test_malformed_nested_value(self):
        self.c["mass"]=self.calc();self.c["mass"]["value"]["method"]=[]
        self.assertIn("MASS_SOURCE",self.codes(self.result()))
        self.c["organization"]={"state":[]};self.assertIn("INVALID_STATE",self.codes(self.result()))
    def test_unknown_does_not_render_value(self):
        self.c["organization"]={"state":"unknown","value":"Подставленная компания"};r=self.result();self.assertIn("UNKNOWN_WITH_VALUE",self.codes(r));self.assertNotIn("9",r["form1_display_candidates"])
if __name__=="__main__":unittest.main(verbosity=2)
