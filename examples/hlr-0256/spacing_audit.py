from geometry import ROOT
from pdf_dimension_spacing import inspect
from pdf_text_normcheck import inspect as textnorm
import fitz,json,hashlib
pdf=ROOT/'SPURV-0256.pdf'
pairs=[('body length',(50,324,266,324),(50,300,266,300)),('body height',(35,236,35,300),(50,236,50,300)),('body width',(35,366,35,510),(50,366,50,510)),('round diameter',(386,100,446,100),(386,116,446,116)),('rect length',(488,203,548,203),(488,180,548,180)),('rect width',(254,103,254,151),(238,103,238,151))]
rows=[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs]
with fitz.open(pdf) as d:r=inspect(d[0],rows)
assert all(x['state']=='selected_pair_ok' for x in r);assert textnorm(pdf)==[]
(ROOT/'spacing-audit.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'pairs':r,'manifest':rows,'text_normcheck':[],'scope':'selected actual external dimensions only'},ensure_ascii=False,indent=2)+'\n')
