"""Fixed-address text witnesses for this declared educational profile.
Physical raster height (not typographic point size) and address are checked.
"""
import fitz, math
U=72/25.4
def check_text_norm(page,labels,dimension,tt):
    rows=[]
    for tr in page.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        b=tuple(q/U for q in tr['bbox']);o=tuple(q/U for q in tr['chars'][0][2])
        rows.append((t,b,o,tr['size']/U,tr['dir'],tr['chars']))
    def found(text,xy,left=False):
        items=[r for r in rows if r[0]==text and abs(r[2][1]-xy[1])<.08 and abs((r[2][0] if left else (r[1][0]+r[1][2])/2)-xy[0])<.12]
        assert len(items)==1,('addressed normative text',text,xy,len(items))
        return items[0]
    def height(r,cap,only_digit=False):
        _,b,o,_,direction,chars=r
        if only_digit:
            digit=next(c for c in chars if chr(c[0]).isascii() and chr(c[0]).isdigit())
            b=tuple(q/U for q in digit[3])
        assert abs(direction[0]-1)<.01 and abs(direction[1])<.01
        clip=fitz.Rect((b[0]-.6)*U,(o[1]-cap)*U,(b[2]+.6)*U,(o[1]+.3)*U)
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv
        ys=[k for k in range(pix.height) if min(pixels[k*pix.stride:(k+1)*pix.stride])<100]
        assert ys,('missing raster text',r[0])
        return (max(ys)-min(ys)+1)/(5*U)
    dim=found(*dimension);dh=height(dim,4,only_digit=True)
    assert 3.15<=dh<=4,('physical reference dimension cap height',dh)
    records=[]
    for text,xy in labels:
        r=found(text,xy);h=height(r,7.5);ratio=h/dh
        assert 6.65<=h<=7.35 and 1.75<=ratio<=2.25 and 1.9<=r[3]/dim[3]<=2.1,('physical label cap height',text,xy,h,dh)
        records.append({'label':text,'center_baseline_mm':xy,'ink_height_mm':round(h,3),'ratio_to_dimension':round(ratio,3)})
    assert not any(r[0].strip()=='Технические требования' for r in rows),'TT header without characteristic'
    for text,y in tt:
        r=found(text,(405,y),left=True);b=r[1]
        assert 404<=b[0]<b[2]<=589 and b[3]<358,('TT not above form1',b)
    return {'physical_label_heights':records,'reference_dimension_ink_height_mm':round(dh,3),'tt_header_omitted':True,'tt_above_form1':True}
