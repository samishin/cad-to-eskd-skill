"""Fixed educational tolerance-annotation specimen, no CAD or production release."""
import hashlib,json,math,tempfile
from pathlib import Path
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
U=72/25.4
ROOT=Path(__file__).parent
pdfmetrics.registerFont(TTFont("OSI","/usr/share/fonts/truetype/osifont/osifont.ttf"))
# Independent fictional design authority. No inference from geometry.
AUTH={"source":"explicit educational requirements","revision":"01","target":"TOP_GUIDE","datum_surface":"BOTTOM_GUIDE","datum":"A","characteristic":"parallelism","full":"0,07","local":"0,015","length":"60","element_length_mm":120,"manufacturing_release_allowed":False}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def render(path,mode="ok"):
    c=canvas.Canvas(str(path),pagesize=(210*U,148*U),invariant=True)
    def line(a,b,w=.25):
        c.setLineWidth(w*U);c.line(a[0]*U,(148-a[1])*U,b[0]*U,(148-b[1])*U)
    def label(x,y,t):
        c.setFont("OSI",3.5*U);c.drawCentredString(x*U,(148-y)*U,t)
    for a,b in [((35,75),(155,75)),((155,75),(155,91)),((155,91),(35,91)),((35,91),(35,75))]:line(a,b,.6)
    for a,b in [((48,35),(98,35)),((98,35),(98,51)),((98,51),(48,51)),((48,51),(48,35)),((58,35),(58,51)),((88,35),(88,51))]:line(a,b)
    if mode!="no_separator":line((48 if mode=="split_symbol" else 58,43),(98 if mode=="split_datum" else 88,43))
    if mode!="missing_symbol":
        line((51.5,47),(55,39));line((54,47),(57.5,39))
    top,bot=AUTH["full"],AUTH["local"]+"/"+AUTH["length"]
    if mode=="swap":top,bot=bot,top
    if mode=="wrong_length":bot="0,015/50"
    if mode=="wrong_value":top="0,08"
    if mode=="slash_missing":bot="0,015 60"
    if mode=="local_upper":top="0,07/60"
    label(73,40.5,top);label(73,48.5,bot)
    label(93,44.5,"B" if mode=="wrong_datum" else "A")
    if mode=="duplicate_datum":label(93,48.5,"A")
    tx=42 if mode=="wrong_address" else 48
    if mode!="missing_leader":line((48,51),(tx,75))
    if mode!="missing_arrow":
        q=c.beginPath();q.moveTo(tx*U,(148-75)*U);q.lineTo((tx-1)*U,(148-71)*U);q.lineTo((tx+1)*U,(148-71)*U);q.close();c.drawPath(q,fill=1,stroke=0)
    # Datum triangle has base on physical bottom surface, not a row in frame.
    q=c.beginPath();q.moveTo(110*U,(148-91)*U);q.lineTo(114*U,(148-91)*U);q.lineTo(112*U,(148-95)*U);q.close();c.drawPath(q,fill=1,stroke=0)
    line((112,95),(112,104))
    for a,b in [((108,104),(116,104)),((116,104),(116,112)),((116,112),(108,112)),((108,112),(108,104))]:line(a,b)
    label(112,109.5,"A")
    if mode=="mask_local":
        c.setFillColorRGB(1,1,1);c.rect(59*U,(148-49.5)*U,28*U,6*U,stroke=0,fill=1)
    if mode=="mask_arrow":
        c.setFillColorRGB(1,1,1);c.rect(46*U,(148-74.5)*U,4*U,3.8*U,stroke=0,fill=1)
    if mode=="mask_datum":
        c.setFillColorRGB(1,1,1);c.rect(109.5*U,(148-94.5)*U,5*U,3*U,stroke=0,fill=1)
    if mode=="mask_sep":
        c.setFillColorRGB(1,1,1);c.rect(61*U,(148-43.4)*U,23*U,.8*U,stroke=0,fill=1)
    c.showPage();c.save()
def need(x,msg):
    if not x:raise ValueError(msg)
def verify(path,auth):
    need(auth==AUTH,"unsupported/unsupplied authority")
    with fitz.open(path) as d:
        need(len(d)==1 and not d[0].rotation,"page");p=d[0]
        lines=[];filled=[]
        for dr in p.get_drawings():
            for it in dr["items"]:
                if it[0]=="l":
                    a,b=[tuple(n/U for n in z) for z in it[1:]]
                    if dr["type"]=="s":lines.append((a,b,dr["width"]/U))
                    elif dr["type"]=="f":filled.extend((a,b))
        # Independently enumerated expected vectors. Whole value cell only divided.
        frame=[((48,35),(98,35)),((98,35),(98,51)),((98,51),(48,51)),((48,51),(48,35)),((58,35),(58,51)),((88,35),(88,51)),((58,43),(88,43)),((51.5,47),(55,39)),((54,47),(57.5,39))]
        lead=[((48,51),(48,75)),((112,95),(112,104)),((108,104),(116,104)),((116,104),(116,112)),((116,112),(108,112)),((108,112),(108,104))]
        part=[((35,75),(155,75)),((155,75),(155,91)),((155,91),(35,91)),((35,91),(35,75))]
        near=lambda a,b:math.dist(a,b)<.02
        eq=lambda a,b,c,e:(near(a,c) and near(b,e)) or (near(a,e) and near(b,c))
        need(len(lines)==len(frame+lead+part),"unexpected/missing stroke")
        for a,b in frame+lead+part:
            w=.6 if (a,b) in part else .25
            need(any(eq(a,b,c,e) and abs(v-w)<.003 for c,e,v in lines),"frame/leader/surface")
        need(all(any(near(q,t) for q in filled) for t in [(48,75),(47,71),(49,71),(110,91),(114,91),(112,95)]),"arrow/datum")
        spans=[s for b in p.get_text("dict")["blocks"] for l in b.get("lines",[]) for s in l["spans"]]
        for x,y,t in [(73,40.5,AUTH["full"]),(73,48.5,AUTH["local"]+"/"+AUTH["length"]),(93,44.5,"A"),(112,109.5,"A")]:
            need(sum(s["text"]==t and abs((s["bbox"][0]+s["bbox"][2])/2/U-x)<.05 and abs(s["origin"][1]/U-y)<.05 for s in spans)==1,"value or cell address")
        need(len(spans)==4,"duplicate text")
        pix=p.get_pixmap(dpi=600,colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv;scale=600/25.4
        def ink(q):
            x,y=[round(n*scale) for n in q];return any(buf[j*pix.stride+i]<155 for i in range(x-1,x+2) for j in range(y-1,y+2))
        n=0
        for a,b in frame+lead+part:
            for i in range(1,10):
                need(ink(tuple(a[j]+(b[j]-a[j])*i/10 for j in (0,1))),"masked vector");n+=1
        need(all(ink(q) for q in [(48,72),(48,73),(112,92),(112,93)]),"masked arrow/datum")
        # Text-only witness from explicit source independently positioned.
        import io,numpy as np
        b=io.BytesIO();c=canvas.Canvas(b,pagesize=(210*U,148*U),invariant=True);c.setFont("OSI",3.5*U)
        for x,y,t in [(73,40.5,"0,07"),(73,48.5,"0,015/60"),(93,44.5,"A"),(112,109.5,"A")]:c.drawCentredString(x*U,(148-y)*U,t)
        c.showPage();c.save()
        with fitz.open(stream=b.getvalue(),filetype="pdf") as m:
            for s in spans:
                r=fitz.Rect(s["bbox"]);a=p.get_pixmap(dpi=600,clip=r,colorspace=fitz.csGRAY,alpha=False);b=m[0].get_pixmap(dpi=600,clip=r,colorspace=fitz.csGRAY,alpha=False)
                aa=np.frombuffer(a.samples,np.uint8);bb=np.frombuffer(b.samples,np.uint8);sel=bb<100
                need(sel.sum()>40 and np.mean(aa[sel]<155)>.99,"masked text")
        return {"sha256":sha(path),"raster_vector_witnesses":n,"text_cells":4,"scope":"fixed educational PDF annotation specimen","manufacturing_release_allowed":False}
if __name__=="__main__":
    positive=ROOT/"positive.pdf";render(positive);report=verify(positive,AUTH);neg=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"test.pdf";render(p);need(sha(p)==sha(positive),"exact repeat")
        for mode in ["no_separator","split_symbol","split_datum","missing_symbol","swap","wrong_length","wrong_value","slash_missing","local_upper","wrong_datum","duplicate_datum","wrong_address","missing_leader","missing_arrow","mask_local","mask_sep","mask_arrow","mask_datum"]:
            render(p,mode)
            try:verify(p,AUTH)
            except ValueError as e:neg.append([mode,str(e)])
            else:raise AssertionError(mode+" accepted")
        for k,v in [("target","OTHER"),("datum_surface","TOP_GUIDE"),("full","0,08"),("local","0,016"),("length","59"),("manufacturing_release_allowed",True)]:
            try:verify(positive,{**AUTH,k:v})
            except ValueError as e:neg.append(["authority_"+k,str(e)])
            else:raise AssertionError(k+" accepted")
    (ROOT/"report.json").write_text(json.dumps({"positive":report,"exact_repeat":True,"negative_count":len(neg),"negatives":neg},indent=2)+"\n")
    (ROOT/"requirements.json").write_text(json.dumps(AUTH,indent=2)+"\n")
    print("PASS",len(neg))
