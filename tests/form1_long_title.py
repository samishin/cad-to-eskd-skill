from pathlib import Path
import tempfile,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from assembly_sheet import Sheet
from form1_layout import form1
import json
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'fixture.pdf';s=Sheet(p,420,297)
 args=dict(designation='СПУРВ.0017',name='Плита с двумя глухими пазами',material='Сталь 45 ГОСТ 1050-2013',scale='1:1',page_format='А3',revision=None,blank_organization=True,auxiliary=False)
 try:form1(s,**args,name_size=4.7)
 except ValueError as e:assert 'TITLE_DISPLAY' in str(e)
 else:raise AssertionError('Overflow admitted')
 s=Sheet(p,420,297);form1(s,**args,name_size=3.5);s.finish()
print('PASS: oversized 4.7 title rejected; 3.5 fits confirmed field.')
