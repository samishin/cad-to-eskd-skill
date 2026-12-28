"""Supplemental physical STEP complement witnesses, not extra portfolio specimens."""
import json,tempfile,cadquery as cq
from pathlib import Path
from geometry import make_model
from check import sha,need,OUT,V,ROOT
def run():
 outer=cq.Workplane('YZ').polyline(OUT).close().extrude(100).val();records={}
 for mode,p,q in[('A_connect',(50,27,22),(50,40,15)),('C_connect',(50,30,39),(50,40,15))]:
  with tempfile.TemporaryDirectory()as td:
   f=Path(td)/'actual.step';make_model(f,mode);s=cq.importers.importStep(str(f)).val();need(s.isValid() and len(s.Solids())==1,'actual mutation one body')
   comp=outer.cut(s).clean();solids=comp.Solids();need(comp.isValid()and len(solids)==2,'actual two connected void solids instead of three')
   both=[a for a in solids if a.isInside(V(*p),1e-8)and a.isInside(V(*q),1e-8)];need(len(both)==1,'both distinct addresses now share actual void solid')
   records[mode]={'source_step_sha256':sha(f),'actual_complement_components':len(solids),'same_void_solid_contains':[p,q],'actual_void_volumes_mm3':[a.Volume()for a in solids],'negative_rejected':True}
 return {'status':'pass','scope':'two supplemental actual connectivity witnesses for existing STEP negative modes; no extra profile count','records':records,'manufacturing_release_allowed':False}
if __name__=='__main__':(ROOT/'connectivity-negative-proof.json').write_text(json.dumps(run(),ensure_ascii=False,indent=2)+'\n')
