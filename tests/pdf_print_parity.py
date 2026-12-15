"""Синтетические материалы: условное содержимое не равно браку всей страницы."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from pdf_print_parity import review

zones={"позиционная рамка":[25,25,125,43]}

def sample(path,mode):
    with fitz.open() as d:
        p=d.new_page(width=200,height=100)
        p.draw_rect((25,25,125,43),color=(0,0,0))
        p.insert_text((32,38),"A",fontsize=10)
        dot=(161,64) if mode=="decor" else (95,34)
        if mode in {"layer","decor"}:
            oc=d.add_ocg("Учебный слой")
            d.xref_set_key(oc,"Usage","<< /View << /ViewState /ON >> /Print << /PrintState /OFF >> >>")
            d.xref_set_key(d.pdf_catalog(),"OCProperties/D/AS",
                           f"[ << /Event /View /OCGs [ {oc} 0 R ] /Category [ /View ] >>"
                           f" << /Event /Print /OCGs [ {oc} 0 R ] /Category [ /Print ] >> ]")
        else:oc=0
        if mode!="annotation":
            p.draw_circle(dot,4,color=(0,0,0),fill=None,oc=oc)
            p.insert_text((92,37),"M",fontsize=7,oc=0 if mode=="decor" else oc)
        if mode in {"annotation","stable_annotation","mask"}:
            if mode=="mask":
                a=p.add_rect_annot((90,29,100,39))
                a.set_flags(fitz.PDF_ANNOT_IS_PRINT|fitz.PDF_ANNOT_IS_NO_VIEW)
                a.set_colors(stroke=(1,1,1),fill=(1,1,1))
            else:
                a=p.add_freetext_annot((90,27,105,43),"M",fontsize=9)
                a.set_flags(fitz.PDF_ANNOT_IS_PRINT if mode=="stable_annotation" else 0)
            a.update()
        d.save(path)

with TemporaryDirectory() as work:
    place=Path(work)
    for mode,status in (("normal","no_detected_layers_or_annotations"),
                        ("layer","review_required"),("annotation","review_required"),
                        ("mask","review_required"),("decor","no_render_difference_in_reviewed_zones"),
                        ("stable_annotation","no_render_difference_in_reviewed_zones")):
        f=place/(mode+".pdf");sample(f,mode)
        digest=sha256(f.read_bytes()).hexdigest()
        r=review(f,page=1,zones=zones)
        assert r["state"]==status and r["input_sha256"]==digest,r
        assert sha256(f.read_bytes()).hexdigest()==digest
        assert r["manufacturing_release_allowed"] is False
        if status=="review_required":
            change,=r["differences"]
            assert change["zone"]=="позиционная рамка"
            assert 89<=change["bbox_pt"][0]<100,change
    empty=place/"empty-annots.pdf"
    with fitz.open(place/"normal.pdf") as d:
        ref=d.get_new_xref()
        d.update_object(ref,"[]")
        d.xref_set_key(d[0].xref,"Annots",f"{ref} 0 R")
        d.save(empty)
    assert review(empty,page=1,zones={})["state"]=="no_detected_layers_or_annotations"
    shifted=place/"rotated-crop.pdf"
    with fitz.open(place/"layer.pdf") as d:
        p=d[0]
        p.set_cropbox(fitz.Rect(10,8,195,94))
        p.set_rotation(90)
        d.save(shifted)
    rotated=review(shifted,page=1,zones={"рамка":[50,15,71,115]})
    assert rotated["state"]=="review_required" and len(rotated["differences"])==1,rotated
    assert review(shifted,page=1,zones={})["state"]=="not_verified"
    z=place/"zones.json";z.write_text(json.dumps(zones))
    p=subprocess.run([sys.executable,str(root/"scripts/pdf_print_parity.py"),
                      str(place/"layer.pdf"),str(z)],cwd=work,capture_output=True)
    assert p.returncode==2 and json.loads(p.stdout)["state"]=="review_required", p.stderr
print("PASS: слой, аннотация, печатная маска, декор, стабильная аннотация и обычный лист.")
