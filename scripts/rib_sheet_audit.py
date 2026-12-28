"""Независимые пробы PDF: металл без штриховки — не то же самое, что пустота."""
import argparse
import json
from pathlib import Path
from academic_audit import Gray, pdf_words, to_words, local_words, PT_PER_MM, sha

# Эталонные зоны фиксируются заранее и не читаются из JSON генератора.
PROBES={
    "long_rib_blank":((270,116,280,126),(0,.012)),
    "long_rib_contour":((267,133.65,281,134.35),(.21,.98)),
    "long_wall_hat":((324,109,331,122),(.033,.20)),
    "long_body_hat":((244,138,258,143),(.033,.20)),
    "transverse_rib_hat":((109,214,115,233),(.033,.20)),
    "transverse_base_hat":((83,239,98,246),(.033,.20)),
    "transverse_outside_blank":((94,211,103,224),(0,.012)),
}

def audit(pdf):
    pages=pdf_words(pdf)
    findings=[]
    def record(id,ok,**kw):
        findings.append({"check":id,"pass":ok,**kw})
    record("one_sheet",len(pages)==1,found_pages=len(pages))
    if len(pages)==1:
        p=pages[0]
        dims=[float(p.get(k))/PT_PER_MM for k in ("width","height")]
        fmt=all(abs(v-e)<.35 for v,e in zip(dims,(420,297)))
        record("a3_landscape",fmt,size_mm=dims)
        if fmt:
            for label,box in (("А–А",(272,45,296,54)),("Б–Б",(101,178,125,188))):
                record(label,local_words(to_words(p),box)==label)
            from form1_layout import verify_form1
            import fitz
            try:
                with fitz.open(pdf) as doc:
                    form=verify_form1(doc[0],page_format="А3",designation="СПУРВ.0006",
                        name="Кронштейн с ребром",scale="1:1", material="",blank_organization=True)
                record("form1",True,details=form)
            except ValueError as exc:
                record("form1",False,reason=str(exc))
            raster=Gray(pdf)
            for key,(box,limits) in PROBES.items():
                ratio=raster.ratio(box)
                record(key,limits[0]<=ratio<=limits[1],ink_ratio=round(ratio,5))
    return {"verdict":"reference_pass" if all(f["pass"] for f in findings) and len(findings)==12 else "fail",
            "checks":findings,"release_allowed":False,"pdf_sha256":sha(pdf)}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf",type=Path)
    p=cli.parse_args()
    r=audit(p.pdf)
    print(json.dumps(r,ensure_ascii=False,indent=2))
    raise SystemExit(0 if r["verdict"]=="reference_pass" else 3)
