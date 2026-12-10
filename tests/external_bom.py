"""Mutation tests on a real public AP203 JIG assessment."""
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import step_bom_gate as g

step,bom=map(Path,sys.argv[1:3])
raw=step.read_text(encoding="latin-1")
counts=g.semantics(raw,"OpenArmJIG")
qty=g.read_bom(bom,"BOM_20260420")
assert len(counts)==6 and sum(counts.values())==8 and sum(qty.values())==36
rows=g.compare(counts,qty)
assert sum(x["status"]=="not_in_step" for x in rows)==5
assert sum(x["bom"] for x in rows if x["status"]=="not_in_step")==28
print("PASS: 8 CAD-вхождений, BOM 36, 6 позиций совпали, 5 не представлены в STEP.")
# Удаление одного вхождения не должно исчезнуть при сворачивании одинаковых деталей.
hits=re.findall(r"#\d+\s*=\s*NEXT_ASSEMBLY_USAGE_OCCURRENCE[^;]+;",raw)
assert len(hits)==8
parts=g.semantics(raw.replace(hits[5],""),"OpenArmJIG")
assert parts["WGHJ-60-30-20"]==1
assert next(r for r in g.compare(parts,qty) if r["designation"]=="WGHJ-60-30-20")["status"]=="quantity_mismatch"
assert g.semantics(raw.replace(hits[5],hits[5].replace("#11615","#91615")), "OpenArmJIG")==counts
print("PASS: минус одно реальное вхождение фиксируется; переименование номера связи не меняет счёт.")
try:g.semantics(raw,"Wrong")
except ValueError:pass
else:raise AssertionError("Wrong root accepted")
print("PASS: несовпадающий корень отклонён.")
