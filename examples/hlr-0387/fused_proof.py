"""Actual anonymous union preserving gross geometry cannot stand for observed assembly."""
import tempfile,json,hashlib
from pathlib import Path
from geometry import ROOT,make_model
from check import check_model
from assembly_intake import read_inventory
import cadquery as cq
def main():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'fused.step';make_model(p,'fused')
  sh=cq.importers.importStep(str(p)).val();assert sh.isValid()
  inv=read_inventory(p)
  assert inv['expanded_leaf_occurrence_count']!=2 or inv['unique_leaf_definition_count']!=2
  try:check_model(p,ROOT/'P1.step',ROOT/'P2.step')
  except (AssertionError,ValueError) as e:reason=str(e)
  else:raise AssertionError('anonymous fusion accepted as source assembly')
  r={'actual_anonymous_step_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actual_def_count':inv['unique_leaf_definition_count'],'actual_occ_count':inv['expanded_leaf_occurrence_count'],'actual_solids':len(sh.Solids()),'actual_volume_mm3':sh.Volume(),'negative_rejected':True,'reason':reason,'manufacturing_release_allowed':False}
  (ROOT/'fused-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
if __name__=='__main__':main()
