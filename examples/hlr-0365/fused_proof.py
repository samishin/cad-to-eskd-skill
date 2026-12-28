"""Actual anonymous fused-export negative; no extra accepted sheet."""
from pathlib import Path
import tempfile,json,hashlib
from geometry import ROOT,make_model
from check import one_state
from assembly_intake import read_inventory
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'fused.step';make_model(x,'A','fused')
  inv=read_inventory(x)
  try:one_state(x,'A')
  except (AssertionError,ValueError,RuntimeError) as e:
   out={'scope':'actual fused anonymous assembly negative, not geometry design or release','negative':'fused_loss_of_separate_XCAF_occurrences','actual_mutated_step_sha256':hashlib.sha256(x.read_bytes()).hexdigest(),'actual_root_count':inv['root_count'],'actual_leaf_occurrence_count':inv['expanded_leaf_occurrence_count'],'reason':str(e)}
  else:raise AssertionError('anonymous fused accepted')
  (ROOT/'fused-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
