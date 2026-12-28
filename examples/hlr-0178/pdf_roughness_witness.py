"""Fixed-profile witness only: independently checks output PDF, not drawing events.
Not a general OCR detector and not a numerical ГОСТ tolerance. Positions are
approved per sheet; the 0.035 paper-mm matching tolerance is a vector export
roundoff allowance, not a normative roughness tolerance.
"""
import math
import fitz
U=72/25.4
def check_general_finish(pdf,*,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3'):
    with fitz.open(pdf) as d:
        p=d[0];lines=[]
        for path in p.get_drawings():
            for i in path['items']:
                if i[0]=='l' and path['color'] is not None:
                    lines.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),path['width']/U))
        def near(a,b):return math.dist(a,b)<.035
        def exact(a,b,w):
            return sum(abs(w-z)<.003 and ((near(a,c) and near(b,e)) or (near(a,e) and near(b,c)) ) for c,e,z in lines)
        for t,k in [(tip,1.5),(bracket_tip,1.0)]:
            x,y=t; a=(x-2.5*k,y-4*k); b=t;c=(x+4.5*k,y-7.8*k)
            assert exact(a,b,.22*k)==1, 'roughness short leg'
            assert exact(b,c,.22*k)==1, 'roughness long leg'
            if k==1.5:
                assert exact(c,(x+24*k,y-7.8*k),.22*k)==1,'roughness shelf'
            else:
                assert not any((near(c,j) or near(c,l)) and abs(j[1]-l[1])<.035 and math.dist(j,l)>1 for j,l,z in lines),'bare bracket sign shelf'
            # no unauthorized short leg connector in these specific basic-sign fixtures
            assert not any((near(a,j) or near(a,l)) and abs(j[1]-l[1])<.035 and math.dist(j,l)>1 for j,l,z in lines),'unauthorized removal bridge'
        # Physical parameter and parentheses scoped to top-right only.
        rect=fitz.Rect(518*U,5*U,589*U,38*U)
        spans=[]
        for b in p.get_text('dict',clip=rect)['blocks']:
            for line in b.get('lines',[]):
                spans += [sp for sp in line['spans'] if sp['text'].strip()]
        matches=[sp for sp in spans if sp['text'].strip()==value]
        assert len(matches)==1,'roughness parameter text'
        # The baseline must be under the shelf and remain above the sign tip.
        x,y=matches[0]['origin'];assert 530<x/U<550 and 10.3<y/U<22,'roughness text address'
        assert sum(sp['text'].strip()=='(' for sp in spans)==1,'roughness open bracket'
        assert sum(sp['text'].strip()==')' for sp in spans)==1,'roughness close bracket'
        return {'result':'pass','main_scale':1.5,'bracket_scale':1,'parameter':value}
