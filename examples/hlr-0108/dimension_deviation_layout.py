"""Render explicit linear/diametric deviations (ГОСТ 2.307-2011, 6.3, 6.6, 6.7).

ReportLab local Cartesian coordinates, millimetres. Caller owns placement,
dimension witnesses, fit lookup and tolerance authority. No fit is calculated
or checked against a standard table by this module.
"""
from reportlab.pdfbase import pdfmetrics
from drawing_numbers import deviation_display
U=72/25.4

def draw_dimension_text(c,x,y,nominal,upper,lower,*,font,cap_ratio,fit=False,rotation=0):
    """x,y: center of full label, nominal baseline, PDF coordinates in mm."""
    if not isinstance(nominal,str) or not nominal.strip() or cap_ratio<=0:
        raise ValueError("Нужны номинал и метрика шрифта.")
    v=deviation_display(upper,lower,with_fit=fit)
    normal=3.5*U/cap_ratio; small=2.5*U/cap_ratio
    gap=.6*U
    w=lambda t,s:pdfmetrics.stringWidth(t,font,s)
    c.saveState()
    try:
        c.translate(x*U,y*U);c.rotate(rotation)
        if v['layout']=='same_height':
            c.setFont(font,normal);c.drawCentredString(0,0,nominal+' '+v['text']);return
        up,lo=v['upper'],v['lower']
        tw=w(nominal,normal);dw=max(w(up,small),w(lo,small))
        # One pair around the whole stack, not a pair around each row.
        # Parentheses retain normal horizontal glyph proportions and span
        # both baselines by local vertical scale. They are actual text.
        par=bool(v['outer_parentheses']);pw=w('(',normal) if par else 0
        rw=w(')',normal) if par else 0
        total=tw+gap+pw+dw+rw+(2*gap if par else 0)
        start=-total/2;c.setFont(font,normal);c.drawString(start,0,nominal)
        xpos=start+tw+gap
        if par:
            c.saveState()
            c.translate(xpos,-1.05*U);c.scale(1,1.60)
            c.drawString(0,0,'(');c.restoreState()
            xpos+=pw+gap
        c.setFont(font,small)
        if up:c.drawString(xpos,(2.45 if lo else 2.1)*U,up)
        if lo:c.drawString(xpos,(-.8 if up else -.65)*U,lo)
        if par:
            c.saveState();c.translate(xpos+dw+gap,-1.05*U);c.scale(1,1.60)
            c.setFont(font,normal);c.drawString(0,0,')');c.restoreState()
    finally:c.restoreState()
