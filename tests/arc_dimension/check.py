"""Profile-specific checker: actual STEP circles and PDF vector/text/raster; no renderer imports."""
import math, fitz, cadquery as cq, pathlib, tempfile, subprocess, sys, json, hashlib
P=pathlib.Path(__file__).resolve().parent
MM=72/25.4
def require(ok,why):
    if not ok: raise ValueError(why)
def close(a,b,t=.04):return abs(a-b)<t
def point(p):return (p.x/MM,210-p.y/MM)
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def near(a,b,t=.04):return dist(a,b)<t
def actual(step):
    solids=cq.importers.importStep(str(step)).solids().vals()
    require(len(solids)==2,"solid count")
    result=[]
    for solid in solids:
        edges=[e for e in solid.Edges() if e.geomType()=="CIRCLE" and close(e.startPoint().z,5) and close(e.endPoint().z,5)]
        require(len(edges)==1,"actual top arc count")
        e=edges[0]; ctr=e.arcCenter(); r=e.radius(); a=e.Length()/r
        pts=[e.startPoint(),e.endPoint()]
        require(close(ctr.y,0) and all(close(p.y,r*math.cos(a/2)) for p in pts),"arc orientation")
        result.append((ctr.x,r,a,e.Length()))
    result.sort()
    require(all(close(x,y) for row,expected in zip(result,[(65,40,math.pi/3,40*math.pi/3),(200,30,math.pi/2,15*math.pi)]) for x,y in zip(row,expected)),"STEP fixture geometry")
    return result
def check(step,pdf):
    rows=actual(step)
    doc=fitz.open(pdf); require(len(doc)==1,"page count")
    p=doc[0]; require(close(p.rect.width/MM,297) and close(p.rect.height/MM,210),"page format")
    draws=p.get_drawings()
    require(len(draws)==18,"unexpected vector count")
    spans=[s for b in p.get_text("dict")["blocks"] if "lines" in b for l in b["lines"] for s in l["spans"]]
    require(len(spans)==3,"unexpected texts")
    pix=p.get_pixmap(matrix=fitz.Matrix(4,4),alpha=False)
    def black(q):
        x=round(q[0]*MM*4);y=round((210-q[1])*MM*4)
        return min(min(pix.pixel(i,j)) for i in range(x-2,x+3) for j in range(y-2,y+3))<90
    def in_region(d,cx):
        q=d["rect"];return abs((q.x0+q.x1)/2/MM-cx)<65
    def line(d):return len(d["items"])==1 and d["items"][0][0]=="l"
    def curve(d):return all(it[0]=="c" for it in d["items"])
    def width(d,w):return d["width"] is not None and close(d["width"]/MM,w,.01)
    def sample(d):
        out=[]
        for it in d["items"]:
            q=list(map(point,it[1:]))
            for i in range(21):
                t=i/20; out.append(tuple(sum(c*x[j] for c,x in zip(((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3),q)) for j in (0,1)))
        return out
    def radial(d,center,r):
        return all(close(dist(q,center),r,.025) and black(q) for q in sample(d))
    for cx,r,a,length in rows:
        center=(cx,70); dx=r*math.sin(a/2); dy=r*math.cos(a/2); R=r+13; ey=math.sqrt(R*R-dx*dx)
        paths=[d for d in draws if in_region(d,cx)]
        require(len(paths)==9,"local object count")
        borders=[d for d in paths if width(d,.5) and line(d)]
        require(len(borders)==2,"sector straight boundaries")
        for side in (-1,1):
            target=(cx+side*dx,70+dy)
            require(any(near(point(d["items"][0][1]),center) and near(point(d["items"][0][2]),target) for d in borders),"border geometry")
        outer=[d for d in paths if width(d,.5) and curve(d)]
        require(len(outer)==1 and radial(outer[0],center,r),"actual arc not visible/concentric")
        thin_curves=[d for d in paths if width(d,.25) and curve(d)]
        require(len(thin_curves)==2,"dimension arc/glyph missing")
        dim=[d for d in thin_curves if radial(d,center,R)]
        require(len(dim)==1,"dimension arc not concentric/visible")
        endpoints=[sample(dim[0])[0],sample(dim[0])[-1]]
        extensions=[d for d in paths if width(d,.25) and line(d)]
        arrows=[d for d in paths if d["type"]=="f"]
        require(len(extensions)==len(arrows)==2,"extensions/arrows")
        for side in (-1,1):
            bottom=(cx+side*dx,70+dy); tip=(cx+side*dx,70+ey); top=(cx+side*dx,72+ey)
            require(any(near(tip,q) for q in endpoints),"arc-end binding")
            require(any(near(point(d["items"][0][1]),bottom) and near(point(d["items"][0][2]),top) for d in extensions) and black((bottom[0],(bottom[1]+top[1])/2)),"bisector extension")
            arr=[d for d in arrows if near(point(d["items"][0][1]),tip)]
            require(len(arr)==1 and len(arr[0]["items"])==3 and black(tip),"arrow tip")
            b1,b2=point(arr[0]["items"][0][2]),point(arr[0]["items"][1][2])
            mid=((b1[0]+b2[0])/2,(b1[1]+b2[1])/2)
            v=((tip[0]-mid[0])/3,(tip[1]-mid[1])/3)
            require(near(v,(side*ey/R,-dx/R),.03) and close(dist(b1,b2),.8,.03) and black(mid),"tangent arrow direction")
        number=str(round(length,1)).replace(".",",")
        texts=[s for s in spans if s["text"]==number and abs((s["bbox"][0]+s["bbox"][2])/2/MM-cx)<2]
        require(len(texts)==1,"arc length or addressed text")
        origin=point(fitz.Point(texts[0]["origin"]))
        require(close(origin[1],70+R+2),"text placement")
        sym=[d for d in thin_curves if d is not dim[0]][0]
        q=sample(sym); sx=(q[0][0]+q[-1][0])/2
        require(close(sx,cx) and close(dist(q[0],q[-1]),2*math.sqrt(2)) and close(max(t[1] for t in q),70+R+7.4) and all(black(t) for t in q),"arc symbol above dimension")
    return {"status":"PASS","step_sha256":hashlib.sha256(pathlib.Path(step).read_bytes()).hexdigest(),"pdf_sha256":hashlib.sha256(pathlib.Path(pdf).read_bytes()).hexdigest(),"physical_dimensions":len(rows),"vectors":len(draws),"production_release":False}
def main():
    report=check(P/"sectors.step",P/"arc.pdf")
    from draw import make
    modes=["nonconcentric","chord_line","missing_arc","wrong_extension","short_extension","missing_arrow","reverse_arrow","arrow_shift","radial_arrow","chord_value","angle_value","dimradius_value","swapped_value","missing_symbol","symbol_shift","symbol_low"]
    neg={}
    with tempfile.TemporaryDirectory() as tmp:
        f=pathlib.Path(tmp)/"m.pdf"
        for m in modes:
            make(f,m)
            try:check(P/"sectors.step",f)
            except ValueError as e:neg[m]=str(e)
            else:raise RuntimeError("accepted "+m)
        make(f)
        require(f.read_bytes()==(P/"arc.pdf").read_bytes(),"PDF repeat")
        doc=fitz.open(f); page=doc[0];page.draw_rect(fitz.Rect(120,220,245,280),color=None,fill=(1,1,1),overlay=True);doc.save(str(f)+".masked");doc.close()
        try:check(P/"sectors.step",str(f)+".masked")
        except ValueError as e:neg["white_mask"]=str(e)
        else:raise RuntimeError("accepted mask")
        # Move one entire solid by 1 mm without changing its volume/radius/arc length.
        solids=cq.importers.importStep(str(P/"sectors.step")).solids().vals()
        solids.sort(key=lambda s:s.Center().x)
        mutated=cq.Compound.makeCompound([solids[0].translate((1,0,0)),solids[1]])
        bad=pathlib.Path(tmp)/"m.step";cq.exporters.export(mutated,str(bad))
        try:check(bad,P/"arc.pdf")
        except ValueError as e:neg["shifted_STEP_same_length"]=str(e)
        else:raise RuntimeError("accepted shifted STEP")
    report.update(negative_count=len(neg),negatives=neg,pdf_exact_repeat=True)
    (P/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
if __name__=="__main__":main()
