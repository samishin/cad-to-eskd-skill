"""А2: плоскости допуска и коррекции остаются разными объектами."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim
from balanced_rotor_geometry import ID,NAME,PROFILE,validate
from runout_shaft_sheet import finish

X,Y,CX=342,139,112
PLANES=(("К1",-90),("О1",-60),("О2",60),("К2",90))

def station(s,text,x,lo,hi,y):
    # Тонкие обозначения на схеме не являются номинальными кромками.
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
    s.line((X+x,lo),(X+x,hi),.21);s.c.setDash()
    s.text(X+x,y,text,3.8)

def ext(s,a,b,y,label):
    x,ra=a;q,rb=b
    dim(s,(X+x,Y-ra),(X+q,Y-rb),(X+x,y),(X+q,y),label)

def draw(path,g,r,defect=""):
    validate(r)
    if g["length_mm"]!=212 or g["correction_planes_mm"]!=[-90,90] or g["tolerance_planes_mm"]!=[-60,60]:
        raise ValueError("ROTOR_PDF_INTAKE")
    s=Sheet(path,594,420);s.c.setTitle(ID+" • Ротор двухдисковый")
    s.rect(20,5,589,415,.5)
    pts=PROFILE+[(x,-radius) for x,radius in PROFILE[::-1]]
    s.poly([(X+x,Y-r) for x,r in pts],.60)
    for rr in (70,18):
        s.c.setLineWidth(.58*U);s.c.circle(*s.p(CX,Y),rr*U)
    s.c.setLineWidth(.22*U);s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
    for rr in (50,62 if defect!="annulus" else 60):s.c.circle(*s.p(CX,Y),rr*U)
    s.line((CX-77,Y),(CX+77,Y),.22);s.line((CX,Y-77),(CX,Y+77),.22)
    for a,b in ((X-113,332),(340,390),(399,X+113)):s.line((a,Y),(b,Y),.22)
    s.c.setDash()
    s.text(CX,225,"Торцевой вид: зоны коррекции",3.85)
    s.text(X,27,"Главный вид",4.25)
    for sign in (-1,1):
        for x,rad in ((90,70),(74,70),(46,24)):
            s.line((X+sign*x,Y-rad),(X+sign*x,Y+rad),.6)
    for label,x in PLANES:
        mapped=x if defect!="plane" else -55 if label=="О1" else x
        if label.startswith("К"):
            station(s,label,mapped,40,52,38)
        else:
            station(s,label,mapped,104,121,102)
    for a,b,y,label in (((-106,18),(-90,70),63,"16 ±0,10"),
                        ((90,70),(106,18),63,"16 ±0,10"),
                        ((-90,-70),(-74,-70),224,"16 ±0,10"),
                        ((74,-70),(90,-70),224,"16 ±0,10"),
                        ((-74,-70),(-46,-24),237,"28 ±0,10"),
                        ((46,-24),(74,-70),237,"28 ±0,10"),
                        ((-106,-18),(106,-18),254,"212 ±0,15")):
        ext(s,a,b,y,label)
    # Обе шейки и диски попарно одинаковые; пределы и привязка даны в ТТ.
    for pos,d,x,label in ((216,36,-106,"⌀36 ±0,08"),(470,140,90,"⌀140 ±0,15"),
                          (398,44,55,"⌀44 h6"),(339,48,-10,"⌀48 ±0,10")):
        vertical(s,pos,Y-d/2,Y+d/2,X+x,X+x,label)
    finish(s,(X-54,Y-22),"Ra 0,8")
    s.text(33,277,"Технические требования",4.4,False)
    notes=(
        "1. Оба торцевых конца ⌀36, оба диска ⌀140 и обе рабочие шейки ⌀44 h6.",
        "2. Ra обеих рабочих шеек 0,8; остальных поверхностей 3,2. Острые кромки притупить до 0,15 мм.",
        "3. Допуск остаточного дисбаланса установлен отдельно в плоскостях О1 и О2.",
        "4. Плоскости коррекции К1 и К2 совпадают с наружными торцами дисков. Зоны — кольца ⌀100–⌀124.",
        "5. Координаты плоскостей даны от середины отрезка между серединами шеек. Не использовать их как размеры уступов.",
        "6. Обмер после последней операции: записать векторы в К1 и К2 с единым отсчётом фазы.",
    )
    for k,t in enumerate(notes):s.text(33,289+k*6.8,t,3.55,False)
    s.rect(33,334,372,384,.24)
    for x in (74,218,285):s.line((x,334),(x,384),.22)
    for j in range(1,5):s.line((33,334+10*j),(372,334+10*j),.22)
    for j,row in enumerate([("Плоскость","Назначение","Координата, мм","Предел, г·мм"),
                            ("О1","Допуск в опоре","−60","20"),
                            ("О2","Допуск в опоре","+60","20"),
                            ("К1","Измерение и коррекция","−90","—"),
                            ("К2","Измерение и коррекция","+90","—")]):
        for i,(cx,t) in enumerate(zip((53.5,146,251.5,328.5),row)):
            if defect=="table" and j==1 and i==2:t="−90"
            if defect=="limit" and j==2 and i==3:t="25"
            s.text(cx,340.8+10*j,t,3.55)
    s.text(33,401,"Учебный образец. Не для производства.",3.7,False)
    form1(s,designation=ID,name=NAME,material=r["material"],scale="1:1",
          page_format="А2",revision=r["revision"],auxiliary=False)
    s.finish()

def audit(path,g,r):
    validate(r)
    with TemporaryDirectory() as work:
        ref=Path(work)/"ref.pdf";draw(ref,g,r)
        with fitz.open(path) as a,fitz.open(ref) as b:
            page,=a
            verify_form1(page,page_format="А2",designation=ID,name=NAME,
                         material=r["material"],scale="1:1",revision=r["revision"])
            def compare(coords,code):
                rec=fitz.Rect(*(v*U for v in coords));args={"clip":rec,"matrix":fitz.Matrix(3,3),
                    "colorspace":fitz.csGRAY}
                if (page.get_text("words",clip=rec)!=b[0].get_text("words",clip=rec)
                        or page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples):
                    raise ValueError(code)
            compare((31,60,192,226),"ROTOR_PDF_ANNULUS")
            compare((246,39,438,121),"ROTOR_PDF_PLANE")
            compare((205,28,477,258),"ROTOR_PDF_DIMENSIONS")
            compare((30,273,566,325),"ROTOR_PDF_REQUIREMENTS")
            compare((32,333,373,385),"ROTOR_PDF_TABLE")
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А2",
            "manufacturing_release_allowed":False}
