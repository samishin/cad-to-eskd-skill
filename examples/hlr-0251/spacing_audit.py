"""Actual address-specific external orthogonal gap witnesses (not full norm-control)."""
from geometry import ROOT
from pdf_dimension_spacing import inspect
from pdf_text_normcheck import inspect as textnorm
import fitz,json,hashlib
pdf=ROOT/'SPURV-0251.pdf'
pairs=[('body length',(50,75,198,75),(50,98,198,98)),('overall',(50,180,274,180),(50,150,198,150)),('height',(35,98,35,150),(50,98,50,150)),('tang height',(292,104,292,132),(274,104,274,132)),('z offset',(306,132,306,150),(198,132,198,150)),('body width',(35,284,35,360),(50,284,50,360)),('tang width',(310,308,310,348),(274,308,274,348)),('y offset',(324,348,324,360),(198,348,198,360)),('zone length',(553,406,589,406),(513,357,589,357))]
rows=[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs]
with fitz.open(pdf) as d:r=inspect(d[0],rows)
assert all(x['state']=='selected_pair_ok' for x in r);assert textnorm(pdf)==[]
(ROOT/'spacing-audit.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'pairs':r,'manifest':rows,'text_normcheck':[],'scope':'selected actual external dimensions only'},ensure_ascii=False,indent=2)+'\n')
