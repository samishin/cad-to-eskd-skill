from pathlib import Path
import math,sys,fitz,tempfile,json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from pdf_view_arrows import view_arrow_at,U
def synthetic(p,head=5.5,free=5.5,angle=17.5,mask=False,short_mask=False,stem_width=.22,dashed=False):
    d=fitz.open();page=d.new_page(width=100*U,height=80*U);tip=(50,40);base=(50-head,40);w=head*math.tan(math.radians(angle/2))
    def pt(x,y):return fitz.Point(x*U,y*U)
    page.draw_line(pt(50-head-free,40),pt(*tip),color=(0,0,0),width=stem_width*U,dashes="[2 2] 0" if dashed else None)
    sh=page.new_shape();sh.draw_polyline([pt(*tip),pt(base[0],base[1]-w),pt(base[0],base[1]+w),pt(*tip)]);sh.finish(color=None,fill=(0,0,0),width=0);sh.commit()
    if mask:page.draw_rect(fitz.Rect((50-head-free+.3)*U,39*U,(50-head-.3)*U,41*U),fill=(1,1,1),color=(1,1,1),overlay=True)
    if short_mask:page.draw_rect(fitz.Rect((50-head-free+.5)*U,39*U,(50-head-free+1.6)*U,41*U),fill=(1,1,1),color=(1,1,1),overlay=True)
    d.save(p);d.close()
def main():
    report=[]
    for sid,anchors in [('0070',[((63,76),(1,0)),((491,78-10/math.sqrt(3)),(-math.sqrt(3)/2,-.5))]),('0071',[((143,39+10*math.sqrt(3)),(.5,math.sqrt(3)/2))]),('0229',[((756,271.5),(-math.sqrt(3)/2,.5))]),('0094',[((533,196),(-math.sqrt(3)/2,.5))]),('0172',[((51+2.5*(34+24*math.sqrt(3)/2),110-2.5*(18-4*math.sqrt(3)/2)),(.5,math.sqrt(3)/2))])]:
        with fitz.open(ROOT/f'examples/hlr-{sid}/SPURV-{sid}.pdf') as d:
            for tip,direction in anchors:report.append({'case':sid,'witness':view_arrow_at(d[0],tip,direction)})
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'arrow.pdf'
        for name,kw in [('valid',{}),('paper_030',{'stem_width':.30}),('dashed_stem',{'dashed':True}),('short_mask',{'short_mask':True}),('dimension_arrow',{'head':2.7,'free':8}),('short_stem',{'free':3}),('wide_head',{'angle':24}),('masked_stem',{'mask':True})]:
            synthetic(p,**kw)
            with fitz.open(p) as d:
                try:r=view_arrow_at(d[0],(50,40),(1,0));accepted=True
                except AssertionError as e:r=str(e);accepted=False
            assert accepted==(name in ('valid','paper_030')),(name,r)
            report.append({'case':name,'accepted':accepted,'witness':r})
    print(json.dumps({'cases':report,'scope':'declared view arrows only'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
