"""Numerical display contract. No inference of tolerances from STEP."""
import sys,json
from pathlib import Path
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from drawing_numbers import deviation_display
cases=[
 ((.021,0,True),dict(layout='stack',upper='(+0,021)',lower='',outer_parentheses=False)),
 ((.033,0,True),dict(upper='(+0,033)',lower='')),
 ((.2,0,False),dict(upper='+0,2',lower='')),
 ((0,-.015,False),dict(upper='',lower='-0,015')),
 ((0,-.015,True),dict(upper='',lower='(-0,015)')),
 ((.1,-.1,False),dict(layout='same_height',text='±0,1')),
 ((.1,-.1,True),dict(layout='same_height',text='(±0,1)')),
 ((.14,-.3,False),dict(upper='+0,14',lower='-0,30',outer_parentheses=False)),
 ((-.032,-.059,True),dict(upper='-0,032',lower='-0,059',outer_parentheses=True)),
 ((.123456,0,False),dict(upper='+0,123456',lower='')),
 ((Decimal('0.000001'),Decimal('-0.0000001'),False),dict(upper='+0,0000010',lower='-0,0000001')),
 ((.02,.01,False),dict(upper='+0,02',lower='+0,01')),
]
checked=[]
for (u,l,f),expected in cases:
 actual=deviation_display(u,l,with_fit=f)
 assert all(actual[k]==v for k,v in expected.items()),(u,l,f,actual,expected)
 checked.append({'upper':str(u),'lower':str(l),'fit':f,'actual':actual})
for u,l in [(0,0),(.01,.02),(True,0),(float('nan'),0),('0.1',0)]:
 try:deviation_display(u,l)
 except ValueError:pass
 else:raise AssertionError((u,l))
print(json.dumps({'positive':checked,'invalid_rejected':5,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
