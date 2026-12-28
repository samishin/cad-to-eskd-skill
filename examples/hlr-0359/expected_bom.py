"""Authored planned BOMs, NOT actual CAD-derived BOM or released specification."""
from pathlib import Path
import json,csv
H=Path(__file__).resolve().parent;Q=json.loads((H/'requirements.json').read_text());p=Q['parts'];
for s in Q['configurations']:
 with (H/f'expected-state-{s["id"]}-bom.plan.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f);w.writerow(['state_id','position','designation','name','quantity','occurrence','status']);
  for r in p:w.writerow([s['id'],r['position'],r['designation'],r['name'],r['quantity'],r['occurrences'][0],'AUTHORED_EXPECTATION_NOT_CAD_DERIVED'])
