"""Generate disposable synthetic PDF fixtures for each rule. No fictitious person/signature."""
import importlib.util
import sys
import tempfile
from pathlib import Path
import fitz
HERE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(HERE/'scripts'))
from pdf_form1_normcheck import audit
from assembly_sheet import Sheet
from form1_layout import form1
import json
def run():
    expected={'designation':'TEST.0001','scale':'1:1','material':'Материал ТЕСТ','assembly':False}
    defaults=dict(designation=expected['designation'],name='Учебная деталь',material=expected['material'],scale=expected['scale'],page_format='А3',auxiliary=False, organization='ТЕСТОВЫЙ РЕКВИЗИТ')
    cases=[]
    def case(name,expected_code,edits=None,mode=None,expect=None):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'fixture.pdf'; s=Sheet(out,420,297)
            s.rect(20,5,415,292,.55)
            kw={**defaults,**(edits or {})}
            if mode=='shift':s.w+=2
            old=s.text
            if mode=='sheet_count':
                s.text=lambda x,y,t,*a,**k: old(x,y,t.replace('Листов  1','Листов  2'),*a,**k)
            if mode=='sheet_blank':
                s.text=lambda x,y,t,*a,**k: old(x,y,t.replace('Листов  1','Листов'),*a,**k)
            if mode=='sheet7_blank':
                s.text=lambda x,y,t,*a,**k: old(x,y,t.replace('Лист  1','Лист'),*a,**k)
            form1(s,**kw)
            if mode=='extra_org_line': s.line((385,277),(385,292),.30)
            s.finish()
            with fitz.open(out) as d:
                if mode=='scale_mask':
                    U=72/25.4
                    d[0].draw_rect(fitz.Rect(*(v*U for v in (398,259,414,271))),color=None,fill=(1,1,1),overlay=True)
                r=audit(d[0],expect or expected)
            codes=[i['code'] for i in r['errors']]; reviews=[i['code'] for i in r['review']]
            assert (expected_code in codes+reviews) if expected_code else not codes,(name,codes,reviews)
            cases.append({'case':name,'expected':expected_code,'errors':codes,'review':reviews,'pass':True})
    case('control',None)
    case('wrong designation','DESIGNATION_MISMATCH',{'designation':'TEST.0002'})
    case('wrong legitimate scale','SCALE_MISMATCH',{'scale':'2:1'})
    case('malformed scale','SCALE_SYNTAX',{'scale':'BIG'})
    case('nonstandard scale even if expected','SCALE_OUTSIDE_GOST_SERIES',{'scale':'3:1'},expect={**expected,'scale':'3:1'})
    case('conditional enlargement','SCALE_CONDITIONAL_ENLARGEMENT',{'scale':'200:1'},expect={**expected,'scale':'200:1'})
    case('standard decimal scale',None,{'scale':'2,5:1'},expect={**expected,'scale':'2,5:1'})
    case('masked real scale with text layer','SCALE_GLYPH_VISIBILITY',mode='scale_mask')
    case('wrong material','MATERIAL_MISMATCH',{'material':'Иной материал'})
    case('missing material','MATERIAL_MISMATCH',{'material':''})
    case('wrong number of sheets','SHEET_COUNT',mode='sheet_count')
    case('empty number of sheets','SHEET_COUNT',mode='sheet_blank')
    case('optional number of single sheet empty',None,mode='sheet7_blank')
    case('shifted stamp','STAMP_LOCATION',mode='shift')
    case('unexpected divider inside graph 9','GRID_ORG_SPLIT',mode='extra_org_line')
    case('empty developer organization','EMPTY_9',{'organization':''})
    case('training status in organization','ORG_PLACEHOLDER',{'organization':'Учебный образец'})
    case('empty name','EMPTY_1',{'name':''})
    case('assembly with no material',None,{'material':''},expect={**expected,'assembly':True,'material':None})
    return cases
if __name__=='__main__':
    r=run();print(json.dumps({'cases':r,'passed':sum(v['pass'] for v in r),'total':len(r)},ensure_ascii=False,indent=2))
