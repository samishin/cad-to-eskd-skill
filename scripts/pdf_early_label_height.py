"""Physical glyph-height witnesses for three fixed educational early drawing generators."""
import fitz
from fontTools.ttLib import TTFont
U=72/25.4
def check_labels(page,dim_box,labels):
    chars=[(ch,sp["size"],sp["font"]) for block in page.get_text("rawdict")["blocks"] if block["type"]==0 for line in block["lines"] for sp in line["spans"] for ch in sp["chars"]]
    def in_zone(ch,box):
        x,y,X,Y=ch["bbox"];a,b,c,d=box
        return a<(x+X)/2/U<c and b<(y+Y)/2/U<d
    with TTFont("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") as tt:
        em=tt["head"].unitsPerEm
        def glyph_h(ch,sz,font):
            if font!="DejaVuSans":raise ValueError("PDF_LABEL: неожиданный шрифт.")
            g=tt["glyf"][tt.getBestCmap()[ord(ch["c"])]]
            return (g.yMax-g.yMin)/em*sz/U
        def raster_h(ch,sz,font):
            h=glyph_h(ch,sz,font);baseline=ch["origin"][1]/U
            r=fitz.Rect(ch["bbox"][0],(baseline-h-.25)*U,ch["bbox"][2],(baseline+.2)*U)
            scale=8;px=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=r,colorspace=fitz.csGRAY,alpha=False)
            buf=px.samples_mv
            rows=[i for i in range(px.height) if any(v<145 for v in buf[i*px.stride:i*px.stride+px.width])]
            return (max(rows)-min(rows)+1)/(U*scale) if rows else 0
        nums=[(ch,sz,font) for ch,sz,font in chars if ch["c"].isascii() and ch["c"].isdigit() and in_zone(ch,dim_box)]
        if not nums:raise ValueError("PDF_LABEL: нет размерной цифры.")
        n=nums[0];dh=glyph_h(*n);dr=raster_h(*n)
        if abs(dh-dr)>.24:raise ValueError("PDF_LABEL: размерная цифра не видна.")
        witnesses=[]
        for letter,box in labels:
            rows=[(ch,sz,font) for ch,sz,font in chars if ch["c"]==letter and in_zone(ch,box)]
            if len(rows)!=1:raise ValueError("PDF_LABEL: не найдена однозначная буква "+letter)
            h=glyph_h(*rows[0]);actual=raster_h(*rows[0]);ratio=actual/dr
            if abs(h-actual)>.24 or not 1.8<=ratio<=2.2:
                raise ValueError(f"PDF_LABEL: физическая высота буквы {letter} {actual:.3f} мм, отношение {ratio:.3f}, не около 2.")
            witnesses.append({'letter':letter,'glyph_height_mm':round(h,3),'raster_height_mm':round(actual,3),'ratio':round(ratio,3)})
    return {'digit':n[0]['c'],'dimension_glyph_mm':round(dh,3),'dimension_raster_mm':round(dr,3),'letters':witnesses}
