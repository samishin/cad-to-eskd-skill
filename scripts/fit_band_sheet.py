"""Однолистовой эталон разных полей допусков на одном цилиндре."""
import argparse
import json
from pathlib import Path
import tempfile
from assembly_sheet import Sheet,U
from fit_band_values import limits,range_text
from fit_band_audit import audit

def draw(out,g):
    s=Sheet(out,297,210);s.c.setTitle("СПУРВ.0008 • Цилиндр с двумя полями допуска")
    s.rect(20,5,292,205,.48)
    s.text(156,15,"Два поля допуска на одном номинальном цилиндре",4.35)
    s.rect(96,59,176,119,.44)
    s.c.setLineWidth(.43*U);s.c.circle(*s.p(57,89),30*U,stroke=1,fill=0)
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
    s.line((24,89),(90,89),.17);s.line((57,56),(57,122),.17)
    s.line((92,89),(180,89),.17);s.c.setDash()
    s.line((136,59),(136,119),.30)
    for x1,y1,label in ((176,33,"40"),(136,45,"20")):
        s.line((96,y1),(x1,y1),.2)
        for x in (96,x1):s.line((x,y1-1.6),(x,59),.2)
        s.arrow(96,y1,-1,0);s.arrow(x1,y1,1,0)
        s.text((96+x1)/2,y1-1.65,label,3.8)
    for band,x,tx in zip(g["bands"],(118,158),(115,155)):
        s.line((x,59),(x,119),.19)
        s.arrow(x,59,0,-1);s.arrow(x,119,0,1)
        s.c.saveState();s.c.translate(*s.p(tx,74));s.c.rotate(90)
        s.c.setFont("Drawing",3.7*U);s.c.drawCentredString(0,0,"⌀30"+band["shaft"])
        s.c.restoreState()
    s.text(88,126,"Отсчёт от левого торца",3.25)
    s.text(196,47,"СПУРВ.0008",4.35,False)
    s.text(196,57,"Ось · номинал ⌀30",3.6,False)
    s.text(196,70,"Один непрерывный цилиндр.",3.35,False)
    s.text(196,81,"Тонкая линия — граница участков,",3.35,False)
    s.text(196,89,"а не уступ на валу.",3.35,False)
    s.text(196,106,"Поля допусков взяты из учебной КД,",3.35,False)
    s.text(196,114,"а не вычислены из STEP.",3.35,False)
    s.text(155,133,"Проверка сопряжений · отклонения и зазор/натяг в мкм",3.4)
    cols=[26,41,76,108,149,187,276]
    for y in (136,145,160.5,176):s.line((26,y),(276,y),.25)
    for x in cols:s.line((x,136),(x,176),.25)
    for i,value in enumerate(("Уч.","Границы, мм","Посадка","Отверстие","Вал","Результат")):
        s.text((cols[i]+cols[i+1])/2,142,value,2.95)
    for band,y in zip(g["bands"],(153,168)):
        value=limits(g["nominal_mm"],band["hole"],band["shaft"])
        s.text(33.5,y+1,band["id"],3.4)
        s.text(58.5,y+1,f"{band['x_mm'][0]}–{band['x_mm'][1]}",3.4)
        s.text(82,y+1,"⌀30",3.1)
        s.text(96,y-2,band["hole"],3.05);s.line((89,y),(103,y),.25)
        s.text(96,y+4.4,band["shaft"],3.05)
        s.text(128,y+1,range_text(value["hole_um"]),3.3)
        s.text(168,y+1,range_text(value["shaft_um"]),3.3)
        s.text(227,y+1,value["kind"]+" "+"…".join(str(v) for v in value["magnitudes_um"]),3.5)
    s.rect(25,181,292,205,.28)
    s.line((242,181),(242,205));s.line((25,193),(292,193))
    s.text(36,188,"Учебный лист. Не для производства.",3.25,False)
    s.text(248,188,"Масштаб",2.65,False)
    s.text(278,188,"2:1",3.25)
    s.text(36,200,"Материал, шероховатость и полный контроль не назначены.",3.15,False)
    s.text(268,200,"А4 · лист 1",3.2)
    s.finish()

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("geometry",type=Path);cli.add_argument("output",type=Path)
    p=cli.parse_args()
    if p.output.exists() or not p.output.parent.is_dir():cli.error("Нужен новый выходной файл.")
    g=json.loads(p.geometry.read_text(encoding="utf-8"))
    if g.get("profile")!="reference_fit_bands" or g.get("release_allowed") is not False:
        cli.error("Неизвестный либо не учебный профиль.")
    with tempfile.TemporaryDirectory(dir=p.output.parent) as work:
        candidate=Path(work)/"draft.pdf"
        draw(candidate,g);result=audit(candidate,g)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if result["verdict"]!="reference_pass":raise SystemExit(3)
        candidate.replace(p.output)
