"""Regression for actual embedded cap height, not catalogue nominal font sizes."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_label_font_ratio import audit
class FontRatio(unittest.TestCase):
    def examine(self,sid):
        p=ROOT/f'examples/hlr-{sid}/SPURV-{sid}.pdf'
        if sid=='0018':
            import json
            rows=json.loads((ROOT/'examples/corpus-v1.json').read_text())['sheets']
            p=ROOT/next(x['pdf'] for x in rows if x['id'].endswith(sid))
        return audit(p)
    def test_corrected_0018(self):
        rows=self.examine('0018')
        self.assertEqual(len(rows),2)
        self.assertTrue(all(x['classification']=='selected_ratio_screen_ok' for x in rows))
    def test_corrected_0067_0069(self):
        for sid in ('0067','0068','0069'):
            with self.subTest(sid=sid):
                rows=self.examine(sid)
                self.assertEqual(len(rows),2)
                self.assertTrue(all(1.95<x['ratio']<2.05 for x in rows))
    def test_corrected_0066_and_new_0088(self):
        for sid,n in (('0066',2),('0088',3)):
            with self.subTest(sid=sid):
                rows=self.examine(sid)
                self.assertEqual(len(rows),n)
                self.assertTrue(all(1.95<x['ratio']<2.05 for x in rows))
    def test_already_correct_0082(self):
        rows=self.examine('0082')
        self.assertEqual(len(rows),1)
        self.assertAlmostEqual(rows[0]['ratio'],2,places=1)
    def test_assembly_unknown_is_not_pass(self):
        rows=self.examine('0089')
        self.assertTrue(rows)
        self.assertTrue(all(x['classification']=='unknown_embedded_metrics_or_sample' for x in rows))
if __name__=='__main__':unittest.main()
