"""Локальная сверка важных зон одного PDF в режимах Ghostscript View/Print."""
import argparse
from hashlib import sha256
import json
from math import ceil, floor
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import fitz
from PIL import Image,ImageChops

DPI=144


def render(gs,p,work,page,printed):
    output=work/("print.png" if printed else "view.png")
    cmd=[gs,"-q","-dSAFER","-dBATCH","-dNOPAUSE","-dPDFSTOPONERROR",
         "-dUseCropBox","-dPrinted="+str(printed).lower(),"-sDEVICE=png16m",
         "-dGraphicsAlphaBits=4","-dTextAlphaBits=4",f"-r{DPI}",
         f"-dFirstPage={page}",f"-dLastPage={page}",f"-sOutputFile={output}",str(p)]
    env={k:v for k,v in os.environ.items() if not k.startswith(("GS_","GSOPTS"))}
    env["XDG_CACHE_HOME"]=str(work/"cache")
    (work/"cache").mkdir(exist_ok=True)
    subprocess.run(cmd,check=True,timeout=45,capture_output=True,env=env)
    with Image.open(output) as image:
        return image.convert("RGB")


def review(pdf, *, page, zones):
    """Координаты в pt от верхнего левого угла видимой страницы после поворота."""
    data=Path(pdf).read_bytes()
    result={"input_sha256":sha256(data).hexdigest(),"page":page,
            "manufacturing_release_allowed":False,"differences":[]}
    with fitz.open(stream=data,filetype="pdf") as doc:
        if doc.needs_pass or doc.is_repaired or not 1<=page<=len(doc):
            return dict(result,state="not_verified")
        p=doc[page-1]
        ann_kind,ann_value=doc.xref_get_key(p.xref,"Annots")
        if ann_kind=="xref":
            ann_value=doc.xref_object(int(ann_value.split()[0]))
        has_annotations=(ann_kind!="null" and "".join(ann_value.split())!="[]")
        conditional=(doc.xref_get_key(doc.pdf_catalog(),"OCProperties")[0]!="null"
                     or has_annotations)
        if not conditional:
            return dict(result,state="no_detected_layers_or_annotations")
        bounds=p.rect
    if not zones or min(bounds.width,bounds.height)<=0 or bounds.get_area()*(DPI/72)**2>24_000_000:
        return dict(result,state="not_verified")
    for label,coords in zones.items():
        area=fitz.Rect(coords)
        if not label or not area.is_valid or area.is_empty or not bounds.contains(area):
            raise ValueError("PDF_ZONE_OUTSIDE_VISIBLE_PAGE")
    gs=shutil.which("gs")
    if not gs:return dict(result,state="renderer_unavailable")
    with TemporaryDirectory() as place:
        work=Path(place)
        src=work/"input.pdf";src.write_bytes(data)
        try:
            view=render(gs,src,work,page,False);printing=render(gs,src,work,page,True)
        except (OSError,subprocess.SubprocessError):
            return dict(result,state="render_not_verified")
    scale=DPI/72
    if (view.size!=printing.size or abs(view.width-bounds.width*scale)>1
            or abs(view.height-bounds.height*scale)>1):
        return dict(result,state="page_geometry_not_verified")
    for label,rect in zones.items():
        x,y,X,Y=rect
        origin=(floor(x*scale),floor(y*scale))
        pixels=(*origin,min(view.width,ceil(X*scale)),min(view.height,ceil(Y*scale)))
        channels=ImageChops.difference(view.crop(pixels),printing.crop(pixels)).split()
        delta=ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2])
        box=delta.point(lambda px:255 if px>16 else 0).getbbox()
        if box:
            result["differences"].append({"zone":label,"bbox_pt":[
                round((v+origin[i%2])/scale,3) for i,v in enumerate(box)]})
    state="review_required" if result["differences"] else "no_render_difference_in_reviewed_zones"
    return dict(result,state=state,renderer="Ghostscript",dpi=DPI,crop_box=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf",type=Path);cli.add_argument("zones_json",type=Path)
    cli.add_argument("--page",type=int,default=1)
    args=cli.parse_args()
    try:
        r=review(args.pdf,page=args.page,zones=json.loads(args.zones_json.read_text()))
    except (ValueError,TypeError,AttributeError,OSError) as exc:cli.error(str(exc))
    print(json.dumps(r,ensure_ascii=False,indent=2))
    if r["state"] not in {"no_detected_layers_or_annotations","no_render_difference_in_reviewed_zones"}:
        raise SystemExit(2)
