"""Независимая приёмка PDF: измеряет конечный лист, не доверяет отчёту генератора."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree as ET

TRANSITION=date(2027,10,1)
BEFORE={"images":"ГОСТ 2.305-2008","dimensions":"ГОСТ 2.307-2011","review":"ГОСТ 2.111-2013"}
AFTER={key:old.split()[1].split("-")[0] for key,old in BEFORE.items()}
AFTER={key:"ГОСТ Р "+number+"-2026" for key,number in AFTER.items()}
PT_PER_MM=72/25.4

def edition(day, early):
    """Только выбор редакций — не заявление об их реализованной проверке."""
    unknown=set(early)-BEFORE.keys()
    if unknown:
        raise ValueError(f"Неизвестная область досрочного применения: {sorted(unknown)}")
    if len(set(early))!=len(early):
        raise ValueError("Повтор досрочного выбора редакции.")
    when=date.fromisoformat(day)
    return {key:AFTER[key] if when>=TRANSITION or key in early else value
            for key,value in BEFORE.items()}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def canonical(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def poppler(*args):
    return subprocess.check_output(args,stderr=subprocess.PIPE,timeout=25)

def pdf_words(path):
    content=poppler("pdftotext","-bbox-layout",str(path),"-")
    return ET.fromstring(content).findall(".//{*}page")

def to_words(page):
    return [(tuple(float(w.get(k))/PT_PER_MM for k in ("xMin","yMin","xMax","yMax")),w.text or "")
            for w in page.findall(".//{*}word")]

def local_words(words,rect):
    x0,y0,x1,y1=rect
    return " ".join(w for _,w in sorted((a,w) for (a,b,c,d),w in words if
                    x0<(a+c)/2<x1 and y0<(b+d)/2<y1))

class Gray:
    def __init__(self,path):
        with tempfile.TemporaryDirectory() as work:
            stem=Path(work)/"sheet"
            poppler("pdftoppm","-r","144","-gray","-f","1","-l","1","-singlefile",str(path),str(stem))
            raw=stem.with_suffix(".pgm").read_bytes()
        m=re.match(rb"P5\s+(\d+)\s+(\d+)\s+255\r?\n",raw)
        if not m:raise ValueError("Не прочитан растр PGM.")
        self.nx,self.ny=map(int,m.groups())
        self.raw=memoryview(raw)[m.end():]
        self.ppmm=144/25.4
        if len(self.raw)!=self.nx*self.ny:raise ValueError("Некорректный растр PDF.")
    def ratio(self,rect):
        a,b,c,d=[round(q*self.ppmm) for q in rect]
        if not (0<=a<c<=self.nx and 0<=b<d<=self.ny):
            raise ValueError("Измерительное окно вне PDF.")
        return sum(sum(z<160 for z in self.raw[y*self.nx+a:y*self.nx+c]) for y in range(b,d))/((c-a)*(d-b))
    def horizontal_dimension(self,rect):
        a,b,c,d=[round(q*self.ppmm) for q in rect]
        spans=[]
        for y in range(b,d):
            data=self.raw[y*self.nx+a:y*self.nx+c]
            dark=[i for i,v in enumerate(data) if v<160]
            if dark:
                span=dark[-1]-dark[0]+1
                if len(dark)/span>.94 and span>.85*(c-a):
                    spans.append((span/self.ppmm,(a+dark[0])/self.ppmm,(a+dark[-1])/self.ppmm))
        if not spans:
            raise ValueError("На ожидаемой размерной линии нет непрерывного отрезка.")
        return sorted(spans)[len(spans)//2]

def check(step,requirements,pdf,spec,day,early=()):
    checks=[]
    def record(code,state,message,**e):
        checks.append({"id":code,"status":state,"message":message,**e})
    if not spec.get("training_fixture"):
        raise ValueError("Этот методический профиль предназначен только для своего тестового изделия.")
    m=json.loads(requirements.read_text(encoding="utf-8"))
    actual=sha(step)
    record("revision","pass" if actual==m.get("sha256")==spec["step_sha256"] and
           canonical(m)==spec["requirements_digest"] else "fail",
           "Сверены байты STEP и содержимое требований с независимо закреплённым учебным заданием.",
           step_sha256=actual,requirements_digest=canonical(m))
    selected=edition(day,early)
    record("editions","pass" if selected==spec["verified_editions"] else "unverified",
           "Определена применимая редакция; набор проверок не переносится автоматически на другую.",
           editions=selected,verified_editions=spec["verified_editions"])
    pages=pdf_words(pdf)
    if len(pages)!=1:
        record("sheet","fail","В PDF должно быть ровно одно полотно.",observed_pages=len(pages))
        return outcome(checks,pdf,day)
    w,h=(float(pages[0].get(k))/PT_PER_MM for k in ("width","height"))
    size=spec["format_mm"]
    fmt=all(abs(ob-exp)<.4 for ob,exp in zip((w,h),size))
    record("sheet","pass" if fmt else "fail","Один лист A2; физический формат сверён с PDF.",
           observed_format_mm=[round(w,3),round(h,3)])
    if not fmt:return outcome(checks,pdf,day)
    words=to_words(pages[0])
    for key in ("header","dimensions","requirements","gdt_labels"):
        bad=[]
        for slot in spec["text_slots"][key]:
            actual=local_words(words,slot["box_mm"])
            if actual!=slot["text"]:bad.append({"expected":slot["text"],"observed":actual,"at_mm":slot["box_mm"]})
        record(key,"fail" if bad else "pass","Прочитаны значения на своих местах в векторном PDF, не просто по поиску строки.",
               checked=len(spec["text_slots"][key]),mismatches=bad)
    pixels=Gray(pdf)
    want=spec["scale_probe"]["length_on_sheet_mm"]
    anchors=spec["scale_probe"]["ends_mm"]
    try:
        measured=pixels.horizontal_dimension(spec["scale_probe"]["search_mm"])
    except ValueError as exc:
        record("scale_geometry","fail",str(exc),expected_mm=want)
    else:
        good=abs(measured[0]-want)<=.7 and all(abs(x-y)<=.7 for x,y in zip(measured[1:],anchors))
        record("scale_geometry","pass" if good else "fail",
               "Номинал 280 мм соответствует физической размерной линии 140 мм в масштабе 1:2.",
               expected_mm=want,observed_mm=round(measured[0],3),physical_endpoints_mm=list(measured[1:]))
    bad=[]; values=[]
    for p in spec["section_probes"]:
        val=pixels.ratio(p["box_mm"])
        e={"element":p["element"],"ink_ratio":round(val,4)}
        values.append(e)
        if not p["range"][0]<=val<=p["range"][1]:bad.append(e)
    record("section_render","fail" if bad else "pass","В контрольных зонах штриховка лежит на металле, а не в полости или в расточках.",
           samples=values,mismatches=bad)
    return outcome(checks,pdf,day)

def outcome(checks,pdf,day):
    complete=all(c["status"]=="pass" for c in checks) and len(checks)==9
    return {"schema":1,"fixture":True,"as_of":day,"pdf_sha256":sha(pdf),
            "verdict":"academic_subset_pass" if complete else "no_pass",
            "production_allowed":False,"checks":checks,"unverified":[
                "Все размеры изготовления и контроля реальной детали.",
                "Полнота нормирования отливки, общие/индивидуальные допуски и утверждённые технические требования.",
                "Утверждение конструктора, нормоконтроль и пригодность для конкретного производства.",
                "Полное покрытие любых типов чертежей и всех положений опубликованных стандартов.",
            ]}

def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("requirements",type=Path)
    cli.add_argument("pdf",type=Path)
    cli.add_argument("--spec",type=Path,required=True)
    cli.add_argument("--as-of",required=True)
    cli.add_argument("--early",action="append",default=[])
    cli.add_argument("--output",type=Path)
    p=cli.parse_args(argv)
    try:
        r=check(p.step,p.requirements,p.pdf,json.loads(p.spec.read_text(encoding="utf-8")),p.as_of,p.early)
    except (ValueError, KeyError, ET.ParseError, OSError, subprocess.SubprocessError) as e:
        cli.exit(2,f"Нет зачёта: {e}\n")
    body=json.dumps(r,ensure_ascii=False,indent=2)+"\n"
    if p.output:
        with p.output.open("x",encoding="utf-8") as f:f.write(body)
    else:
        print(body,end="")
    return 0 if r["verdict"]=="academic_subset_pass" else 3

if __name__=="__main__":
    raise SystemExit(main())
