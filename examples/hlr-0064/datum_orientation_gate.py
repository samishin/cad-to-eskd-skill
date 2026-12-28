"""Narrow ГОСТ Р 2.308-2023 §6.4 full-planar-element physical gate."""
import fitz, math
U=72/25.4
def check(path,x,y,letter,frame_offset=8):
    def eq(a,b,t=.015):return len(a)==len(b) and all(abs(v-w)<t for v,w in zip(a,b))
    def xy(p):return tuple(v/U for v in p)
    def line(q,a,b,w):
        return q['type']=='s' and abs(q['width']/U-w)<.015 and any(i[0]=='l' and ((eq(xy(i[1]),a) and eq(xy(i[2]),b)) or (eq(xy(i[2]),a) and eq(xy(i[1]),b))) for i in q['items'])
    base=((x-1.7,y),(x+1.7,y));tip=(x,y+3.1)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0];paths=p.get_drawings();tri=[]
        for q in paths:
            if q['type']!='f' or q.get('fill')!=(0.,0.,0.) or len(q['items'])!=3 or any(it[0]!='l' for it in q['items']):continue
            pp=[xy(it[1]) for it in q['items']]
            if all(any(eq(a,b) for b in pp) for a in (*base,tip)) and len(pp)==3:tri.append(q)
        assert len(tri)==1,'planar datum must have triangle base on contour, apex toward frame'
        sup=[]
        for q in paths:
            if q['type']!='s' or abs(q['width']/U-.6)>.01:continue
            for it in q['items']:
                if it[0]=='re':
                    x0,y0,x1,y1=[v/U for v in it[1]]
                    # True support is bottom edge of actual rectangle projection.
                    if abs(y1-y)<.015 and x0<base[0][0] and x1>base[1][0]:sup.append(((x0,y1),(x1,y1)))
                    continue
                if it[0]!='l':continue
                a,b=xy(it[1]),xy(it[2])
                if abs(a[1]-y)<.015 and abs(b[1]-y)<.015 and min(a[0],b[0])<base[0][0] and max(a[0],b[0])>base[1][0]:sup.append((a,b))
        assert sup,'base endpoints not supported by actual heavy contour'
        fy=y+frame_offset
        assert sum(line(q,tip,(x,fy),.22) for q in paths)==1,'actual unchanged stem meets triangle apex'
        frames=[q for q in paths if q['type']=='s' and abs(q['width']/U-.24)<.015 and len(q['items'])==1 and q['items'][0][0]=='re' and eq(tuple(v/U for v in q['rect']),(x-4,fy,x+4,fy+7))]
        assert len(frames)==1,'actual datum frame'
        labels=[q for q in p.get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])==letter and x-4<q['bbox'][0]/U<q['bbox'][2]/U<x+4 and fy<q['bbox'][1]/U<q['bbox'][3]/U<fy+7.3]
        assert len(labels)==1,'actual datum letter in frame'
        pix=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-2.3,y-.5,x+2.3,y+frame_offset+.5)]),colorspace=fitz.csGRAY,alpha=False)
        def ink(a,b):
            px=round(a*600/25.4)-pix.x;py=round(b*600/25.4)-pix.y
            return pix.samples_mv[py*pix.stride+px]<150
        black=[(x-.85,y+.5),(x+.85,y+.5),(x-.45,y+1.4),(x+.45,y+1.4),(x,y+2.7),(x,y+3.3),(x,y+frame_offset-.4),(x-1.5,y),(x+1.5,y)]
        white=[(x-1.35,y+2.5),(x+1.35,y+2.5)]
        assert all(ink(a,b) for a,b in black),'physical datum triangle/support/stem masked'
        assert not any(ink(a,b) for a,b in white),'physical triangle inverted or extra ink'
    return {'label':letter,'contact_mm':[x,y],'triangle_base_mm':[list(a) for a in base],'apex_mm':list(tip),'unchanged_nominal_height_mm':3.1,'unchanged_nominal_width_mm':3.4,'actual_support_segment_count':len(sup),'actual_black_probes':len(black),'actual_white_probes':len(white),'scope':'only §6.4 orientation and addressed ink; dimensions not claimed appendix A conformity'}
