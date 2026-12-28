from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
from portable_io import intake,cli,report
SOURCE_RECEIPT=intake()
ROOT,OUTPUT=cli('Optional corrected current pinned cut-arrow V7 check','corrected-v7-report.json')
from cut_arrow_gate import verify
H=Path(__file__).resolve().parent
PINS={'0338':'7f510d4f6ebe66632ec38a02a8f1fdcd54b5eb7f00ba026cd5ad0a068b7eca6f','0345':'57622b9cc4f1c7f6623439d75bbb8ced82b811d43366fe96c16c1acefb3a4bee'}
rows=[]
for n,pin in PINS.items():
 p=ROOT/'examples'/('hlr-'+n);r=verify(p/f'SPURV-{n}.pdf',p/'cut-arrow-manifest.json',pin);assert r['selected_clear'] and r['selected']==({'0338':4,'0345':6}[n]);rows.append({'id':n,'result':r})
report(OUTPUT,{'actual':rows,'source_manifest_sha256':SOURCE_RECEIPT,'scope':'selected physical corrected cut arrows; separately pinned addresses; project convention only','manufacturing_release_allowed':False,'complete_normative_review':False})
print('PASS',sum(x['result']['selected'] for x in rows),'actual corrected cut arrows')
