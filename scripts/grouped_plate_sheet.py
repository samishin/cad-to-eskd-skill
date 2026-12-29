"""Векторный А2: извлечение исполнений по фактическим ячейкам PDF."""

from hashlib import sha256
from pathlib import Path
import fitz

from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1

CX=(150,420)
B=115
PY=224
TABLE=(57,134,182,285)
Y0=282
ROWS=(294,306,318,330,342)
BORES=((-18,0,6),(0,0,4),(18,0,6),(0,20,5))
CUT=[[(-30,0),(-21,0),(-21,10),(-30,10)],
     [(-15,0),(-2,0),(-2,10),(-15,10)],
     [(2,0),(13,0),(13,2),(15,2),(15,10),(2,10)],
     [(21,10),(21,2),(23,2),(23,0),(30,0),(30,10)]]


def validate(req):
    d=req["designation"]
    if (req["matrix"]!=[[d,1,"3,2"],["-01",2,"3,2"],["-02",1,"1,6"],["-03",2,"1,6"]]
            or req["target"]!="annular_counterbore_floor"
            or req["name"]!="Плита" or req["material"]!="Сталь 45 ГОСТ 1050-2013"
            or req["revision"]!="01" or req["manufacturing_release_allowed"] is not False):
        raise ValueError("Требования не соответствуют утверждённому учебному профилю.")


def rough(s,c,defect,drop=0):
    # Знак с полкой для переменной a. Выноска заканчивается на плоской ступени.
    x,y=c
    end=(x+17,y+15+drop)
    elbow=(x-3,y+8)
    target=(x+2,y+2) if defect else (x,y)
    s.line(target,elbow,.24)
    s.line(elbow,end,.24)
    vx,vy=target[0]-elbow[0],target[1]-elbow[1]
    length=(vx*vx+vy*vy)**.5
    s.arrow(*target,vx/length,vy/length)
    for a,b in (((end[0]-3,end[1]-4),end),(end,(end[0]+5,end[1]-8)),
                ((end[0]+1,end[1]-8),(end[0]+21,end[1]-8))):
        s.line(a,b,.30)
    s.text(end[0]+17,end[1]-9.5,"а",3.9)


def hd(s,a,b,start_a,start_b,y,label):
    for x,v in ((a,start_a),(b,start_b)):
        s.line((x,v),(x,y-2 if y<v else y+2),.22)
    s.line((a,y),(b,y),.22)
    s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
    s.text((a+b)/2,y-1.6,label,3.8)


def vd(s,a,b,start_a,start_b,x,label):
    for y,v in ((a,start_a),(b,start_b)):
        s.line((v,y),(x+2 if x>v else x-2,y),.22)
    s.line((x,a),(x,b),.22)
    s.arrow(x,a,0,-1);s.arrow(x,b,0,1)
    s.c.saveState();s.c.translate(*s.p(x-1.5,(a+b)/2));s.c.rotate(90)
    s.c.setFont("Drawing",3.8*U);s.c.drawCentredString(0,0,label);s.c.restoreState()


def leader(s,tip,end,label,shelf=30):
    s.line(tip,end,.22)
    dx,dy=tip[0]-end[0],tip[1]-end[1]
    length=(dx*dx+dy*dy)**.5
    s.arrow(*tip,dx/length,dy/length)
    s.line(end,(end[0]+shelf,end[1]),.22)
    s.text(end[0]+1,end[1]-1.5,label,3.65,False)


def draw(path,req,defect=None):
    validate(req)
    s=Sheet(path,594,420)
    s.c.setTitle(req["designation"]+" • Групповой чертёж")
    s.rect(20,5,589,415,.52)
    sides=(1,-1) if defect!="mirror_geometry" else (1,1)
    for i,(ox,side) in enumerate(zip(CX,sides)):
        letter="АБ"[i]
        s.text(ox,38,f"Рис. {i+1}",5.3)
        s.text(ox,72,f"{letter}–{letter}",7.8)
        for pp in CUT:
            poly=[(ox+2*x*side,B-2*z) for x,z in pp]
            s.hatch(poly,1,4)
            s.poly(poly,.6)
        cb=ox+36*side
        rough(s,(cb+8,B-4),defect=="wrong_target" and i==1,drop=6 if i==1 else 0)
        s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
        for x in (-18,0,18):
            s.line((ox+2*x,B-24),(ox+2*x,B+4),.20)
        s.c.setDash()
        s.rect(ox-60,PY-64,ox+60,PY+24,.6)
        for x,y,d in BORES:
            cx,cy=ox+2*x,PY-2*y
            s.c.setLineWidth(.6*U);s.c.circle(*s.p(cx,cy),d*U,stroke=1,fill=0)
            s.c.setDash([4*U,1.1*U,1*U,1.1*U])
            s.line((cx-d-2,cy),(cx+d+2,cy),.20)
            s.line((cx,cy-d-2),(cx,cy+d+2),.20);s.c.setDash()
        for x in (ox-69,ox+69):
            s.line((x-3,PY),(x+3,PY),.72)
            s.line((x,PY+8),(x,PY),.3);s.arrow(x,PY,0,-1)
            s.text(x,PY+17,letter,7.8)
        if i==0:
            vd(s,B-20,B,90,90,71,"10 ±0,10")
            hd(s,ox-60,ox+60,248,248,263,"60 ±0,20")
            vd(s,160,248,90,90,57,"44 ±0,15")
            # Горизонтальные координаты от левого края, вертикальные от нижнего.
            for x,y,val in ((114,153,"12 ±0,10"),(150,142,"30 ±0,10"),(186,131,"48 ±0,10")):
                hd(s,90,x,160,177 if x==150 else 216,y,val)
            vd(s,224,248,195,210,239,"12 ±0,10")
            vd(s,184,248,158,210,263,"32 ±0,10")
            leader(s,(118.2426,219.7574),(124,206),"2 отв. ⌀6 ±0,05",35)
            leader(s,(152.4,227.2),(163,241),"⌀4 ±0,05",22)
            leader(s,(147,180),(125,169),"⌀5 ±0,05",22)
            # Глубина от нижней плоскости; диаметр и глубина подписаны в ТТ.
    s.text(57,276,"Таблица исполнений",4.3,False)
    x0,x1,x2,x3=TABLE
    s.rect(x0,Y0,x3,ROWS[-1],.50)
    for x in (x1,x2):s.line((x,Y0),(x,ROWS[-1]),.35)
    s.line((x0,ROWS[0]),(x3,ROWS[0]),.35)
    for y in ROWS[1:-1]:
        s.line((x0,y),(x2,y),.25)
    split=ROWS[3] if defect=="shift_cell" else 321 if defect=="off_row" else ROWS[2]
    if defect!="missing_split":
        s.line((x2,split),(x3,split),.25)
    for x,t in ((95.5,"Обозначение"),(158,"Рис."),(233.5,"Шероховатость а, Ra мкм")):
        s.text(x,289.5,t,3.75)
    for i,(ident,num,_) in enumerate(req["matrix"]):
        y=(ROWS[i]+ROWS[i+1])/2+1.25
        if defect=="swap_figures" and i>=2:num=3-num
        s.text(95.5,y,ident,4.0)
        s.text(158,y,str(num),4.0)
    values=("1,6","3,2") if defect=="swap_ra" else ("3,2","1,6")
    for a,b,t in ((ROWS[0],split,values[0]),(split,ROWS[-1],values[1])):
        s.text(233.5,(a+b)/2+1.25,t,4)
    if defect=="mask_split":
        s.c.setFillColorRGB(1,1,1)
        s.c.rect(*s.p(x2+.6,ROWS[2]+.5),(x3-x2-1.2)*U,U,stroke=0,fill=1)
        s.c.setFillColorRGB(0,0,0)
    lines=(
        "1. Все четыре отверстия сквозные.",
        "2. Цековка с нижней стороны: ⌀10 +0,10 мм;",
        "    глубина 2 ±0,10 мм от нижней плоскости.",
        "3. а — шероховатость Ra плоского кольцевого дна",
        "    цековки. Значение — по таблице исполнений.",
        "4. Остальные обработанные поверхности: Ra 6,3 мкм.",
        "5. Острые кромки притупить, не более 0,20 мм.",
        "6. Центры отверстий ⌀4 и ⌀5 на координате 30.",
        "7. Центры ⌀4 и обоих ⌀6 на координате 12 по ширине.",
        "8. Цековка соосна указанному отверстию ⌀6;",
        "    смещение центра цековки не более 0,05 мм.",
    )
    for i,line in enumerate(lines):s.text(408,285+i*7,line,3.85,False)
    s.text(57,375,"Учебный образец. Не для производства.",3.8,False)
    form1(s,designation=req["designation"],name=req["name"],material=req["material"],
          scale="2:1",page_format="А2",revision=req["revision"],auxiliary=True)
    s.finish()


def audit(path,g,req):
    validate(req)
    with fitz.open(path) as d:
        page,=d
        verify_form1(page,page_format="А2",designation=req["designation"],name=req["name"],
                     material=req["material"],scale="2:1",revision=req["revision"])
        segments=[]
        circles=[]
        for p in page.get_drawings():
            if p["color"] is None or max(p["color"])>.1:continue
            w=(p["width"] or 0)/U
            if len(p["items"])==4 and all(k[0]=="c" for k in p["items"]):
                circles.append((tuple(v/U for v in p["rect"]),w))
            for op,*q in p["items"]:
                if op=="l":
                    a,b=[(round(t.x/U,3),round(t.y/U,3)) for t in q]
                    segments.append((tuple(sorted((a,b))),w))
                elif op=="re":
                    a,b,c,e=(round(v/U,3) for v in q[0])
                    for j,k in [((a,b),(c,b)),((c,b),(c,e)),((c,e),(a,e)),((a,e),(a,b))]:
                        segments.append((tuple(sorted((j,k))),w))

        def ink(x,y,delta=.21):
            clip=fitz.Rect(*[(x-delta)*U,(y-delta)*U,(x+delta)*U,(y+delta)*U])
            pix=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=clip,colorspace=fitz.csGRAY)
            return any(v<120 for v in pix.samples)

        def segment(a,b,w=None):
            return any(key==tuple(sorted((a,b))) and (w is None or abs(width-w)<.025)
                       for key,width in segments)

        def visible(a,b):
            return all(ink(a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])) for k in (.15,.36,.56,.78,.9))

        def words(x0,y0,x1,y1):
            values=page.get_text("words",clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U))
            if any(not any(ink((a+(b-a)*t)/U,(c+(e-c)*v)/U,.45)
                           for t in (.15,.40,.65,.85) for v in (.35,.55,.72))
                   for a,c,b,e,*_ in values):
                raise ValueError("PDF_HIDDEN_TEXT")
            return " ".join(v[4] for v in values)

        for i,(cx,f) in enumerate(zip(CX,g["figures"]),1):
            if words(cx-25,30,cx+25,41)!=f"Рис. {i}":
                raise ValueError("PDF_FIGURE_TITLE")
            ox=cx+2*f["x_mm"]
            y=B-2*f["floor_z_mm"]
            for xc in (cx-36,cx+36):
                for a,b in ((xc-10,xc-6),(xc+6,xc+10)):
                    expected=xc==ox
                    if segment((a,y),(b,y),.6)!=expected or (expected and not visible((a,y),(b,y))):
                        raise ValueError("PDF_FLOOR")
            drop=6 if i==2 else 0
            for a,b in (((ox+8,y),(ox+5,y+8)),((ox+5,y+8),(ox+25,y+15+drop))):
                if not segment(a,b,.24) or not visible(a,b):
                    raise ValueError("PDF_RA_TARGET")
            if words(ox+35,y+1+drop,ox+48,y+8+drop)!="а":
                raise ValueError("PDF_RA_LABEL")
            for x,y,diameter in BORES:
                a,b=cx+2*x,PY-2*y
                e=(a-diameter,b-diameter,a+diameter,b+diameter)
                if not any(abs(w-.6)<.025 and max(abs(j-k) for j,k in zip(t,e))<.04 for t,w in circles):
                    raise ValueError("PDF_PLAN")

        required_labels=(
            ((92,144,114,153),"12 ±0,10"),((108,133,145,142),"30 ±0,10"),
            ((126,122,174,131),"48 ±0,10"),((124,198,161,205),"2 отв. ⌀6 ±0,05"),
            ((163,232,187,240),"⌀4 ±0,05"),((125,160,148,168),"⌀5 ±0,05"),
            ((133,255,170,263),"60 ±0,20"),((50,187,56.9,220),"44 ±0,15"),
            ((65,94,70.9,116),"10 ±0,10"),((232,224,238.9,248),"12 ±0,10"),
            ((256,199,262.9,235),"32 ±0,10"),
            ((407,288,585,302),"2. Цековка с нижней стороны: ⌀10 +0,10 мм; глубина 2 ±0,10 мм от нижней плоскости."),
            ((407,301,585,315),"3. а — шероховатость Ra плоского кольцевого дна цековки. Значение — по таблице исполнений."),
        )
        for coords,label in required_labels:
            if words(*coords)!=label:
                raise ValueError(f"PDF_DIMENSION {label}")
        x0,x1,x2,x3=TABLE
        def separators(left,right):
            y_values=[]
            for (p,q),_ in segments:
                if p[0]==left and q[0]==right and p[1]==q[1] and ROWS[0]<=p[1]<=ROWS[-1]:
                    if not visible(p,q):
                        raise ValueError("PDF_HIDDEN_BORDER")
                    y_values.append(p[1])
            return sorted(set(y_values))

        # Левая граница полной строки проходит через две графы, правая
        # графа может иметь объединения, но не произвольный сдвиг границы.
        body=[ROWS[0],*separators(x0,x2),ROWS[-1]]
        m=[ROWS[0],*separators(x2,x3),ROWS[-1]]
        if body!=list(ROWS) or any(t not in body for t in m):
            raise ValueError("PDF_ROW_BOUNDARIES")
        for a,b in (((x0,Y0),(x3,Y0)),((x0,ROWS[0]),(x3,ROWS[0])),((x0,ROWS[-1]),(x3,ROWS[-1])),
                    *((((x,Y0),(x,ROWS[-1])) for x in TABLE))):
            if not segment(a,b) or not visible(a,b):
                raise ValueError("PDF_TABLE_FRAME")
        for (a,b),label in zip(zip(TABLE,TABLE[1:]),("Обозначение","Рис.","Шероховатость а, Ra мкм")):
            if words(a+.5,Y0+.5,b-.5,ROWS[0]-.5)!=label:
                raise ValueError("PDF_TABLE_HEADER")
        cells=[(a,b,words(x2+.5,a+.5,x3-.5,b-.5)) for a,b in zip(m,m[1:])]
        if any(c not in ("3,2","1,6") for _,_,c in cells):
            raise ValueError("PDF_RA_CELLS")
        matrix=[]
        for a,b in zip(body,body[1:]):
            ident=words(x0+.5,a+.5,x1-.5,b-.5)
            f=words(x1+.5,a+.5,x2-.5,b-.5)
            if f not in ("1","2"):
                raise ValueError("PDF_FIGURE_NUMBER")
            ra,=[c for low,high,c in cells if low<=a<b<=high]
            matrix.append([ident,int(f),ra])
        for want,got in zip(req["matrix"],matrix):
            if want!=got:
                raise ValueError(f"PDF_EXECUTION {want[0]}: ожидалось рис. {want[1]}, Ra {want[2]}; прочитано рис. {got[1]}, Ra {got[2]}.")
        # The four source-defined references are Unicode Cyrillic а (not Latin a).
        # A visible comma or other word glyph must not hide a missing reference.
        target_texts=("а","Шероховатость а, Ra мкм","3. а — шероховатость Ra плоского кольцевого дна")
        traces=page.get_texttrace()
        def trace_text(q):return "".join(chr(c[0]) for c in q["chars"])
        local_refs=sorted([q for q in traces if trace_text(q)==target_texts[0]],key=lambda q:q["bbox"][0])
        header_refs=[q for q in traces if trace_text(q)==target_texts[1]]
        tt_refs=[q for q in traces if trace_text(q)==target_texts[2]]
        if len(local_refs)!=2 or len(header_refs)!=1 or len(tt_refs)!=1:
            raise ValueError("PDF_ROUGHNESS_REF_CODEPOINT")
        if any(abs((q["bbox"][0]+q["bbox"][2])/2/U-x)>.04 or abs(q["chars"][0][2][1]/U-y)>.04
               for q,x,y in zip(local_refs,(228,426),(116.5,122.5))):
            raise ValueError("PDF_ROUGHNESS_REF_ADDRESS")
        refs=[(local_refs[0],0),(local_refs[1],0),(header_refs[0],14),(tt_refs[0],3)]
        if any(q["chars"][j][0]!=0x430 for q,j in refs) or header_refs[0]["chars"][18][0]!=0x61 or tt_refs[0]["chars"][22][0]!=0x61:
            raise ValueError("PDF_ROUGHNESS_REF_CODEPOINT")
        from tempfile import TemporaryDirectory
        from pdf_glyph_collision_screen import layers,raster
        try:
            with TemporaryDirectory() as work:
                text_path=Path(work)/"text.pdf";stroke_path=Path(work)/"stroke.pdf"
                layers(path,text_path,stroke_path)
                with fitz.open(text_path) as text_doc:
                    if text_doc[0].rect!=page.rect:raise ValueError("page geometry")
                    for q,j in refs:
                        box=fitz.Rect(q["chars"][j][3]);k,full=raster(page,box,600);l,expected=raster(text_doc[0],box,600)
                        dark=expected<128
                        if k!=l or not dark.any() or (dark & ~(full<128)).any():raise ValueError("glyph hidden")
        except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,AssertionError,OverflowError,OSError) as exc:
            raise ValueError("PDF_ROUGHNESS_REF_VISIBILITY") from exc
        return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"matrix":matrix,"ra_boundaries_mm":m}
