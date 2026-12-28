"""Read-only adapter for the exact existing 0324 A4 specification. No generic OCR."""
from pathlib import Path
import csv,json,re
import fitz
from detail_register_gate import sha,audit
ROOT=Path(__file__).parent
P=ROOT/'fixtures/0324'
H={
'SPURV-0324.step':'89bb2600607fc1cb221488e97d292f6b54ecee43d05e417a9c01de0de1e8fa8b',
'SPURV-0324.pdf':'f0069442910f55598619ebc34af5405f95040b2797a07767e87e4a1bfb151846',
'specification.pdf':'5c00d8f3e5a1aecdee742f1012d69078bc21e0a23edaed415b5fd901a654278e',
'requirements.json':'15a57f6beebf4973033d606519a28b8b14d5e506b352ec141e47b2ce3f174105',
'report.json':'1ad9a922184d7242890dc532d27cfcbb2fcaee5d295cd797483489d87c19c48b',
'corpus-passport.json':'bf4471babfcacc2a0d1b444c3c1f16dab0bfce0739fe85f938720adbec5ba6bc',
'occurrences.csv':'cde667b49086129d0e8ca242cd6023ac8f3dc6481b5b98c11e4f1f870f260c1a',
'specification.csv':'531cc8721d246406ec9a27eb2b9adffe9cd92f540d4c9ce90e06797f43254875'
}
def load_fixture():
 data={n:(P/n).read_bytes() for n in H};assert all(sha(data[n])==h for n,h in H.items()),'actual fixture SHA'
 req,report,passport=[json.loads(data[n]) for n in ('requirements.json','report.json','corpus-passport.json')]
 assert req['designation']==passport['designation']=='СПУРВ.0324' and req['revision']==passport['revision']=='01'
 assert passport['step_sha256']==H['SPURV-0324.step'] and passport['pdf_sha256']==H['SPURV-0324.pdf'] and passport['profile_requirements_sha256']==H['requirements.json'] and passport['report_sha256']==H['report.json']
 assert all(passport['linked_sha256'][n]==H[n] for n in ('specification.pdf','occurrences.csv','specification.csv'))
 g=report['geometry'];assert g['step_sha256']==H['SPURV-0324.step'] and g['xcaf_named_occurrences']==g['xcaf_unique_definitions']==4
 assert report['exact_pdf_spec_csv_replay'] is True and report['specification']['spec_sha256']==H['specification.pdf']
 occ=g['occurrences'];assert len({tuple(x['address']) for x in occ.values()})==4
 expected=[{**{k:p[k] for k in ('position','designation','name','quantity','occurrences')},'part_revision':None} for p in req['parts']]
 assert set(occ)=={o for p in expected for o in p['occurrences']}
 assert all(g['quantities'][str(p['position'])]==p['quantity'] for p in expected)
 with (P/'occurrences.csv').open(encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 assert set(tuple(x) for x in actual[1:])=={(str(p['position']),o,p['designation']) for p in expected for o in p['occurrences']}
 with (P/'specification.csv').open(encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 assert actual[1:]==[[str(p['position']),'Детали',p['designation'],p['name'],str(p['quantity'])] for p in expected]
 U=72/25.4
 with fitz.open(stream=data['specification.pdf'],filetype='pdf') as f:
  assert len(f)==1;p=f[0];assert abs(p.rect.width/U-210)<.02 and abs(p.rect.height/U-297)<.02
  def text(x0,y0,x1,y1):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)])).split())
  assert text(85,252,205,267)=='СПУРВ.0324' and text(110,52,173,60)=='Детали'
  rows=[]
  for i in range(4):
   y=60+i*8
   rows.append({'position':int(text(32,y,40,y+8)),'designation':text(40,y,110,y+8),'name':text(110,y,173,y+8),'quantity':int(text(173,y,183,y+8)),'format':text(20,y,26,y+8),'note':text(183,y,205,y+8)})
 assembly={'designation':'СПУРВ.0324','revision':'01','step_sha256':H['SPURV-0324.step'],'drawing_sha256':H['SPURV-0324.pdf'],'requirements_sha256':H['requirements.json'],'specification_sha256':H['specification.pdf']}
 observation={'assembly_designation':assembly['designation'],'assembly_revision':assembly['revision'],'specification_sha256':assembly['specification_sha256'],'rows':rows}
 blobs={sha(v):v for v in data.values()}
 return assembly,expected,observation,[],blobs,{}
if __name__=='__main__':
 v=audit(*load_fixture());assert not v['document_traceability_complete'] and len(v['rows'])==4 and all(r['state']=='PENDING_DETAIL_NO_DOCUMENT' for r in v['rows'])
 print(json.dumps(v,ensure_ascii=False,indent=2))
