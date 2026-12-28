"""Private TechDraw print-role settings and independent vector export check.
The CAD object policy is separate from the final PDF check. A draft cannot be approved by this module.
"""
from pathlib import Path
import math
MAIN=.60;THIN=.25
def apply(doc):
    records=[]
    for obj in doc.Objects:
        kind=obj.TypeId
        if kind in ('TechDraw::DrawViewPart','TechDraw::DrawViewSection'):
            props={'LineWidth':MAIN,'HiddenWidth':THIN,'IsoWidth':THIN}
            if kind=='TechDraw::DrawViewSection':props['WeightPattern']=THIN
        elif kind=='TechDraw::DrawViewDimension':props={'LineWidth':THIN}
        else:continue
        for key,val in props.items():
            if key not in obj.ViewObject.PropertiesList:raise RuntimeError('TECHDRAW_MISSING_STYLE_PROPERTY: '+obj.Name+'.'+key)
            setattr(obj.ViewObject,key,val)
        records.append({'name':obj.Name,'kind':kind,'properties':props})
    if not records:raise RuntimeError('TECHDRAW_NO_PRINT_ROLES')
    check(doc,records)
    return records

def check(doc,records):
    for record in records:
        obj=doc.getObject(record['name'])
        if obj is None or obj.TypeId!=record['kind']:raise RuntimeError('TECHDRAW_ROLE_NOT_RESTORED')
        for key,target in record['properties'].items():
            actual=float(getattr(obj.ViewObject,key))
            if not math.isclose(actual,target,rel_tol=0,abs_tol=1e-8):raise RuntimeError('TECHDRAW_STYLE_NOT_RESTORED: '+obj.Name+'.'+key)

def chromatic_areas(pdf):
    """Diagnostic vector color guard; allow neutral black/white/grays; not a universal color or visibility check.
    CAD system Python has no PyMuPDF, use Poppler SVG output in this environment.
    """
    import subprocess,tempfile,re,xml.etree.ElementTree as ET
    findings=[]
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/'page.svg'
        info=subprocess.run(['pdfinfo',str(pdf)],check=True,capture_output=True,text=True,timeout=30)
        pages=int(re.search(r'^Pages:\s+(\d+)',info.stdout,re.M).group(1))
        for i in range(1,pages+1):
            subprocess.run(['pdftocairo','-f',str(i),'-l',str(i),'-svg',str(pdf),str(target)],check=True,capture_output=True,timeout=30)
            root=ET.parse(target).getroot()
            for node in root.iter():
                style=node.attrib.get('style','')
                for attr in ('fill','stroke'):
                    value=node.attrib.get(attr)
                    if value is None:
                        match=re.search(r'(?:^|;)'+attr+r':([^;]+)',style)
                        value=match.group(1).strip() if match else None
                    if not value or value=='none':continue
                    m=re.fullmatch(r'rgb\(([^,]+),([^,]+),([^,]+)\)',value)
                    if m:
                        vals=[float(v.rstrip('%'))/(100 if v.endswith('%') else 255) for v in m.groups()]
                    elif re.fullmatch(r'#[0-9a-fA-F]{6}',value):vals=[int(value[j:j+2],16)/255 for j in (1,3,5)]
                    else:continue # Unknown syntax is not certified by this limited guard.
                    if max(vals)-min(vals)>.02:
                        findings.append({'page':i,'attribute':attr,'color':value,'element':node.tag.rsplit('}',1)[-1]})
    return findings
