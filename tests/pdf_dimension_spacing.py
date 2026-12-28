"""Vector and visible-raster regressions, paper units, no full ESKD claim."""
from pathlib import Path
import tempfile,sys,hashlib
import fitz
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_dimension_spacing import U,inspect,verify

def line(p,raw,w=.22,c=(0,0,0),dashes=None):
    p.draw_line(tuple(q*U for q in raw[:2]),tuple(q*U for q in raw[2:]),width=w*U,color=c,dashes=dashes)
def setup(gap=10.5,against='contour',vertical=False, *,mask=False,dashed=False,wrong_width=False,split=False):
    d=fitz.open();p=d.new_page(width=100*U,height=100*U)
    a=[20,20,60,20];b=[25,20+gap,55,20+gap]
    if vertical:a=[a[1],a[0],a[3],a[2]];b=[b[1],b[0],b[3],b[2]]
    w=.22 if against=='dimension' else .6
    line(p,a)
    if split:
        mid=[(b[0]+b[2])/2,(b[1]+b[3])/2]
        line(p,b[:2]+mid,w);line(p,mid+b[2:],w)
    else:line(p,b,.22 if wrong_width else w,dashes='[4 2] 0' if dashed else None)
    if mask:
        box=fitz.Rect(min(b[0],b[2])*U-2,min(b[1],b[3])*U-2,max(b[0],b[2])*U+2,max(b[1],b[3])*U+2)
        p.draw_rect(box,color=(1,1,1),fill=(1,1,1))
    return d,p,{'id':'one','against':against,'dimension':a,'reference':b}

checks=[
    (10.5,'contour',False,{},'selected_pair_ok'),
    (7.5,'dimension',True,{},'selected_pair_ok'),
    (9.,'contour',True,{},'below_minimum'),
    (6.5,'dimension',False,{},'below_minimum'),
    (10.,'contour',False,{},'boundary_review'),
    (7.,'dimension',False,{},'boundary_review'),
    (10.5,'contour',False,{'mask':True},'unverified_witness'),
    (10.5,'contour',False,{'dashed':True},'unverified_witness'),
    (10.5,'contour',False,{'wrong_width':True},'unverified_witness'),
    (10.5,'contour',False,{'split':True},'selected_pair_ok'),
]
for gap,k,v,kwargs,expected in checks:
    d,p,s=setup(gap,k,v,**kwargs)
    row=inspect(p,[s])[0]
    assert row['state']==expected,row
    d.close()
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'sample.pdf';d,p,s=setup();d.save(path);d.close()
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    m={'schema':1,'scope':'addressed-external-dimension-spacing','pdf_sha256':h,'page':1,'pairs':[s]}
    assert verify(path,m)['accepted']
    for changed in [{**m,'pdf_sha256':'0'*64},{**m,'pairs':[]},{**m,'pairs':[s,s]},
                    {**m,'pairs':[{**s,'dimension':[20,20,25,25]}]},
                    {**m,'pairs':[{**s,'reference':[65,20,74,20]}]},
                    {**m,'pairs':[{**s,'against':'unknown'}]},
                    {**m,'page':2}]:
        try:verify(path,changed)
        except ValueError:pass
        else:raise AssertionError(changed)
print('PASS: 10 visual/vector scenarios + 7 bad manifests; no universal recognition.')
