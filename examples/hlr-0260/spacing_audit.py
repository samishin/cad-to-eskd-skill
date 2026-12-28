from geometry import ROOT
from pdf_dimension_spacing import inspect
from pdf_text_normcheck import inspect as textnorm
import fitz,json,hashlib
pdf=ROOT/'SPURV-0260.pdf'
pairs=[('overall','contour',(145,45,345,45),(261,85,341,85)),('external length','contour',(145,65,185,65),(147,91,193,91)),('external length/overall','dimension',(145,65,185,65),(145,45,345,45)),('external designation','contour',(125,91,125,139),(145,93,145,137)),('first shoulder','contour',(145,174,193,174),(147,139,193,139)),('second shoulder','contour',(145,194,261,194),(193,141,261,141)),('shoulder pair','dimension',(145,194,261,194),(145,174,193,174)),('right diameter','contour',(365,85,365,145),(345,89,345,141)),('middle diameter','contour',(526,217,594,217),(538.0911,234,581.9089,234)),('inner thread length','contour',(301,472,345,472),(261,450,341,450)),('blind depth','contour',(289,490,345,490),(261,450,341,450)),('inner length/depth','dimension',(289,490,345,490),(301,472,345,472)),('left chamfer','contour',(140,157,179,157),(147,139,193,139)),('right chamfer','contour',(309,157,350,157),(261,145,341,145)),('inner chamfer','contour',(311,377,350,377),(261,390,341,390))]
rows=[{'id':i,'against':k,'dimension':a,'reference':b} for i,k,a,b in pairs]
with fitz.open(pdf) as d:r=inspect(d[0],rows)
print(r);assert all(x['state']=='selected_pair_ok' for x in r);assert textnorm(pdf)==[]
(ROOT/'spacing-audit.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'pairs':r,'manifest':rows,'text_normcheck':[],'scope':'selected actual external dimensions only'},ensure_ascii=False,indent=2)+'\n')
