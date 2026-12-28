"""GOST 2.302-68, clauses 2, 4, 5: selected printed scale notation.
Physical projection/print scale is a separate geometry check.
Do not apply this table to another edition or construction general plans.
"""
import re
from decimal import Decimal
RATIO=r'[0-9]+(?:[.,][0-9]+)?\s*:\s*[0-9]+(?:[.,][0-9]+)?'
SERIES={'1:1'}|{'1:'+v for v in ('2','2,5','4','5','10','15','20','25','40','50','75','100','200','400','500','800','1000')}|{v+':1' for v in ('2','2,5','4','5','10','20','40','50','100')}
CAPTION=re.compile(r'(?P<label>[А-ЯЁ](?:\s*[-–]\s*[А-ЯЁ])?|[IVX]+)\s*\(\s*(?P<scale>'+RATIO+r')\s*\)')
def classify(text):
    if not isinstance(text,str) or not re.fullmatch(RATIO,text.strip()):return 'unknown_syntax'
    s=re.sub(r'\s+','',text).replace('.',',')
    if s in SERIES:return 'decimal_separator_review' if '.' in text else 'standard_series'
    a,b=(Decimal(v.replace(',','.')) for v in s.split(':'))
    # Clause 4 is a conditional exception, not an unconditional pass.
    if b==1 and a>100 and a%100==0 and re.fullmatch(r'[1-9][0-9]*:1',s):return 'conditional_large_enlargement_review'
    return 'outside_standard_series'
def caption(text):
    m=CAPTION.fullmatch(text.strip())
    return (m['label'],m['scale'],classify(m['scale'])) if m else None
