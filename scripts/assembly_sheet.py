"""Два связанных документа: сборочный лист и учебная спецификация."""
import argparse
import csv
import ctypes
import errno
import json
import os
from pathlib import Path
import sys
import tempfile

U=72/25.4
SX,SY=222,141
# Положение полок не зависит от порядка тел, прочитанных из STEP.
SHELVES={1:(294,157),2:(229,54),3:(317,54),4:(385,102),5:(252,54)}

class Sheet:
    def __init__(self,path,w,h):
        from reportlab.pdfgen import canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        self.w,self.h=w,h
        pdfmetrics.registerFont(TTFont("Drawing",str(Path(os.environ.get("ESKD_DEJAVU_DIR","/usr/share/fonts/truetype/dejavu"))/"DejaVuSans.ttf")))
        self.c=canvas.Canvas(str(path),pagesize=(w*U,h*U),invariant=True)
        self.c.setAuthor("СПУРВ")
    def p(self,x,y):return x*U,(self.h-y)*U
    def line(self,a,b,width=.24):
        self.c.setLineWidth(width*U);self.c.line(*self.p(*a),*self.p(*b))
    def path(self,points):
        p=self.c.beginPath();p.moveTo(*self.p(*points[0]))
        for point in points[1:]:p.lineTo(*self.p(*point))
        p.close()
        return p
    def poly(self,pts,width=.42,fill=0):
        self.c.setLineWidth(width*U);self.c.drawPath(self.path(pts),stroke=not fill,fill=fill)
    def rect(self,x0,y0,x1,y1,w=.32):
        self.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],w)
    def text(self,x,y,s,size=3.45,center=True):
        self.c.setFont("Drawing",size*U)
        (self.c.drawCentredString if center else self.c.drawString)(*self.p(x,y),s)
    def arrow(self,x,y,dx,dy):
        a,b=x-dx*2.7,y-dy*2.7
        self.poly([(x,y),(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)],fill=1)
    def hatch(self,pts,direction,pitch):
        self.c.saveState();self.c.clipPath(self.path(pts),stroke=0,fill=0)
        if direction==1:
            for k in range(0,720,pitch):self.line((k,0),(k-305,305),.21)
        else:
            for k in range(-310,420,pitch):self.line((k,0),(k+305,305),.21)
        self.c.restoreState()
    def finish(self):
        self.c.showPage();self.c.save()

def drawing(path,m):
    s=Sheet(path,420,297)
    s.c.setTitle(m["designation"]+" СБ • Роликовая опора")
    s.rect(20,5,415,292,.5)
    # Отдельный простой вид сверху для габарита/сечения. Принадлежность
    # интервалов проверена реальными телами STEP; невидимые элементы не рисуем.
    x,y=42,57
    found={a["occurrence"]:a["bbox_mm"] for a in m["instances"]}
    s.rect(x,y,x+160,y+80,.4)
    for k in ("left_bush","right_bush"):
        a,b,*_=found[k]
        s.line((x+a,y),(x+a,y+80),.37);s.line((x+b,y),(x+b,y+80),.37)
    for k in ("shaft","roller","left_bush","right_bush","left_spacer","right_spacer"):
        a,b,c,d,_,_=found[k]
        if k=="shaft":
            for k0,k1 in ((a,8),(22,32),(128,138),(152,b)):
                s.line((x+k0,y+c),(x+k1,y+c),.36);s.line((x+k0,y+d),(x+k1,y+d),.36)
            s.line((x+a,y+c),(x+a,y+d),.36);s.line((x+b,y+c),(x+b,y+d),.36)
        elif k in ("roller","left_spacer","right_spacer"):
            s.rect(x+a,y+c,x+b,y+d,.36)
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U]);s.line((x-2,y+40),(x+162,y+40),.19);s.c.setDash()
    for a in (x-8,x+168):
        s.line((a-3,y+40),(a+3,y+40),.61)
        s.line((a,y+49),(a,y+40),.41);s.arrow(a,y+40,0,-1)
        s.text(a,y+55,"А",4.1)
    for a in (x,x+160):s.line((a,y),(a,44),.21)
    s.line((x,46),(x+160,46),.22);s.arrow(x,46,-1,0);s.arrow(x+160,46,1,0)
    s.text(x+80,44,"160")
    for a in (y,y+80):s.line((x,a),(26,a),.19)
    s.line((28,y),(28,y+80),.20);s.arrow(28,y,0,-1);s.arrow(28,y+80,0,1)
    s.c.saveState();s.c.translate(*s.p(26,y+40));s.c.rotate(90)
    s.c.setFont("Drawing",3.4*U);s.c.drawCentredString(0,0,"80");s.c.restoreState()
    s.text(x+80,151,"Вид сверху")
    s.text(SX+80,39,"А–А",4.7)
    for row in m["instances"]:
        p=row["position"]
        for polygon in row["section_polygons"]:
            poly=[(SX+x,SY-z) for x,z in polygon]
            if row["hatch"]:
                # Соседние компоненты различаются направлением и/или шагом.
                s.hatch(poly,-1 if p in (2,3) else 1,{1:4,2:4,3:5,5:3}.get(p,4))
            s.poly(poly,.46)
    s.c.setDash([7*U,1.3*U,1.2*U,1.3*U])
    s.line((SX-3,SY-44),(SX+163,SY-44),.18);s.c.setDash()
    for row in m["instances"]:
        tip=row["label_target_xz_mm"]
        if tip is None:continue
        pos=row["position"];lx,ly=SHELVES[pos]
        x,z=tip;tx,ty=SX+x,SY-z
        # У начала выноски точка внутри проверенной области нужного компонента.
        color=35/255
        s.c.setStrokeColorRGB(color,color,color);s.c.setFillColorRGB(color,color,color)
        s.line((tx,ty),(lx,ly),.24)
        s.line((lx,ly),(lx+9,ly),.24)
        s.c.circle(*s.p(tx,ty),.69*U,stroke=0,fill=1)
        s.c.setStrokeColorRGB(0,0,0);s.c.setFillColorRGB(0,0,0)
        s.text(lx+4.5,ly-1.6,str(pos),4.4)
    for x,y in ((SX+124,SY-70),(SX+160,SY)):
        s.line((x,y),(406,y),.22)
    s.line((404,SY-70),(404,SY),.22)
    s.arrow(404,SY-70,0,-1);s.arrow(404,SY,0,1)
    s.c.saveState();s.c.translate(*s.p(402,SY-35));s.c.rotate(90)
    s.c.setFont("Drawing",3.4*U);s.c.drawCentredString(0,0,"70");s.c.restoreState()
    s.text(225,183,"Технические требования",4.1,False)
    s.text(225,194,"Состав узла: спецификация СПУРВ.0007.",3.35,False)
    s.text(225,204,"Посадки и осевая фиксация не назначены.",3.35,False)
    s.text(225,214,"Рабочие чертежи позиций не входят в комплект.",3.35,False)
    s.text(225,233,"УЧЕБНЫЙ ЛИСТ. НЕ ДЛЯ ПРОИЗВОДСТВА",3.0,False)
    s.rect(230,241,415,292,.43)
    s.line((230,253),(415,253));s.line((230,272),(415,272))
    s.line((351,253),(351,292));s.line((384,253),(384,292))
    s.text(322,249,m["designation"]+" СБ",4.1)
    s.text(290,265,"Роликовая опора",4.0)
    s.text(290,284,"Сборочный чертёж",3.5)
    s.text(368,260,"Масштаб",2.9);s.text(368,269,"1:1",3.3)
    s.text(400,260,"Формат",2.9);s.text(400,269,"А3",3.3)
    s.text(368,279,"Лист",2.9);s.text(368,287,"1",3.3)
    s.text(400,279,"Листов",2.9);s.text(400,287,"1",3.3)
    s.finish()

SPECCOLS=(20,28,36,45,95,160,172,205)
def specification(path,m):
    s=Sheet(path,210,297);s.c.setTitle(m["designation"]+" • Спецификация")
    s.rect(20,5,205,292,.46)
    s.text(112,20,"Спецификация",5.2)
    s.text(112,29,m["designation"]+" · Роликовая опора",3.8)
    s.text(112,42,"Учебный лист. Не для производства",3.4)
    cols=SPECCOLS
    top=54
    for i in range(12):s.line((20,top+i*8),(205,top+i*8),.24)
    for x in cols[1:-1]:s.line((x,top),(x,top+88),.24)
    # На чертеже позиций документов нет: позициями обозначены только детали.
    headers=["Ф-т","Зона","Поз.","Обозначение","Наименование","Кол.","Примечание"]
    for i,t in enumerate(headers):s.text((cols[i]+cols[i+1])/2,59.2,t,2.7)
    s.text((95+160)/2,67.1,"Документация",3.5)
    s.text(50,75.2,m["designation"]+" СБ",3.15,False)
    s.text(98,75.2,"Сборочный чертёж",3.15,False)
    s.text((95+160)/2,83.0,"Детали",3.5)
    for i,row in enumerate(m["parts"]):
        y=91.1+8*i
        s.text(40.5,y,str(row["position"]),3.35)
        s.text(50,y,row["designation"],3.15,False)
        s.text(98,y,row["name"],3.15,False)
        s.text(166,y,str(row["quantity"]),3.35)
    s.text(25,164,"Количество проверено по вхождениям в сборочном STEP.",3.25,False)
    s.text(25,174,"Два одинаковых вхождения могут иметь одну позицию.",3.25,False)
    s.rect(20,252,205,292,.37)
    s.line((20,265),(205,265));s.line((20,280),(205,280))
    s.text(112,261,m["designation"],4.0)
    s.text(112,275,"Роликовая опора",4.0)
    s.text(112,288,"Спецификация · лист 1 из 1",3.3)
    s.finish()

def publish_directory(source, destination):
    """Показать весь комплект сразу, не заменяя даже пустой каталог."""
    if os.name == "nt":
        # В Windows os.rename не заменяет существующий путь.
        source.rename(destination)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    file_arg = ctypes.c_char_p
    flag_arg = ctypes.c_uint
    src, dst = os.fsencode(source), os.fsencode(destination)
    if sys.platform == "linux" and hasattr(libc, "renameat2"):
        rename = libc.renameat2
        rename.argtypes = [ctypes.c_int, file_arg, ctypes.c_int, file_arg, flag_arg]
        rename.restype = ctypes.c_int
        # AT_FDCWD=-100, RENAME_NOREPLACE=1.
        result = rename(-100, src, -100, dst, 1)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        rename = libc.renamex_np
        rename.argtypes = [file_arg, file_arg, flag_arg]
        rename.restype = ctypes.c_int
        result = rename(src, dst, 4)  # RENAME_EXCL.
    else:
        raise OSError(errno.ENOTSUP, "Нет безопасного переименования без замены")
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(source), None, str(destination))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("out",type=Path)
    p=cli.parse_args()
    if p.out.exists() or p.out.is_symlink() or not p.out.parent.is_dir():
        cli.error("Нужна новая папка результата.")
    m=json.loads(p.geometry.read_text(encoding="utf-8"))
    if m.get("designation")!="СПУРВ.0007" or m.get("release_allowed") is not False:
        cli.error("Неизвестный либо не учебный комплект.")
    with tempfile.TemporaryDirectory(prefix=".assembly-", dir=p.out.parent) as temp:
        t=Path(temp)/"payload"
        t.mkdir()
        sheet=t/"assembly.pdf"; spec=t/"specification.pdf"
        drawing(sheet,m);specification(spec,m)
        csvpath=t/"specification.csv"
        with csvpath.open("w",encoding="utf-8-sig",newline="") as stream:
            w=csv.writer(stream,delimiter=";");w.writerow(("Поз.","Обозначение","Наименование","Кол."))
            w.writerows((r["position"],r["designation"],r["name"],r["quantity"]) for r in m["parts"])
        from assembly_audit import audit
        r=audit(sheet,spec,csvpath,m)
        if r["verdict"]!="reference_pass":
            cli.exit(3,"Сборочный комплект не подтверждён: "+json.dumps(r,ensure_ascii=False)+"\n")
        report=t/"acceptance.json"
        report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        try:
            publish_directory(t, p.out)
        except FileExistsError:
            cli.exit(4, "Выходной путь появился во время сборки; существующий результат сохранён.\n")
        except OSError as exc:
            cli.exit(4, f"Невозможно выдать комплект без замены: {exc.strerror}.\n")
        print("Проверены: сборочный лист, спецификация и CSV.")
if __name__=="__main__":
    main()
