"""Addressed small-figure centerlines (ГОСТ 2.303-68 п.11).
Requires independently confirmed paper-space circle and axis witnesses, not recognition.
"""
import argparse,hashlib,json,math
from pathlib import Path
import fitz
U=72/25.4

def verify(pdf,record):
    p=Path(pdf);sha=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha!=record['pdf_sha256']:raise ValueError('PDF revision mismatch')
    witnesses=record['witnesses'];seen=set();out=[]
    if not isinstance(witnesses,list) or not witnesses:raise ValueError('missing confirmed small figures')
    with fitz.open(p) as doc:
      for w in witnesses:
        ident=w['id'];page=w['page'];x,y=w['center_mm'];d=w['diameter_mm'];extent=w['half_lengths_mm'];s=w['main_line_width_mm']
        if ident in seen or not isinstance(ident,str) or not ident.strip():raise ValueError('duplicate/invalid address')
        seen.add(ident)
        if type(page)is not int or not 1<=page<=len(doc) or len(extent)!=2 or not all(math.isfinite(v) for v in (x,y,d,*extent,s)) or not 0<d<12 or not .5<=s<=1.4 or min(extent)<d/2:raise ValueError('invalid/inapplicable witness')
        if w.get('figure_confirmed') is not True:raise ValueError('figure address lacks confirmation')
        pg=doc[page-1]; found=[]
        for (dx,dy),half in zip(((1,0),(0,1)),extent):
          ints=[]
          for dr in pg.get_drawings():
            width=(dr.get('width') or 0)/U
            if not s/3-.01<=width<=s/2+.01 or dr.get('dashes') not in ('[] 0',None) or dr.get('color')!=(0.,0.,0.):continue
            for it in dr['items']:
              if it[0]!='l':continue
              a,b=[(v.x/U,v.y/U) for v in it[1:]]
              along=lambda q:(q[0]-x)*dx+(q[1]-y)*dy; normal=lambda q:abs((q[0]-x)*dy-(q[1]-y)*dx)
              if max(normal(a),normal(b))>.035:continue
              lo,hi=sorted((along(a),along(b)))
              if hi<-half-.05 or lo>half+.05:continue
              ints.append((lo,hi))
          merged=[]
          for lo,hi in sorted(ints):
            if merged and lo<=merged[-1][1]+.025:merged[-1]=(merged[-1][0],max(merged[-1][1],hi))
            else:merged.append((lo,hi))
          if not any(lo<=-half+.04 and hi>=half-.04 for lo,hi in merged):raise ValueError(f'{ident}: axis {(dx,dy)} not continuous across confirmed extent')
          # Independently sample actual visible ink; masking a line cannot pass the vector witness alone.
          scale=8;clip=fitz.Rect((x-half-1)*U,(y-half-1)*U,(x+half+1)*U,(y+half+1)*U)
          pix=pg.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=clip,colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
          n=math.ceil(2*half/.08)
          for k in range(n+1):
            t=-half+.04+(2*half-.08)*k/n; px=round((x+t*dx)*U*scale-pix.x);py=round((y+t*dy)*U*scale-pix.y)
            if not any(buf[(py+j)*pix.stride+px+i]<155 for j in (-1,0,1) for i in (-1,0,1)):raise ValueError(f'{ident}: masked or broken axis at {t:.2f} mm')
          found.append({'direction':[dx,dy],'checked_half_length_mm':half,'raster_samples':n+1})
        out.append({'id':ident,'page':page,'diameter_mm':d,'axes':found})
    return {'status':'SELECTED_PHYSICAL_WITNESSES_PASSED','pdf_sha256':sha,'witnesses':out,'manufacturing_release_allowed':False,'scope':'confirmed selected addresses only; circle geometry not independently recognized'}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf',type=Path);p.add_argument('witnesses',type=Path);a=p.parse_args()
 try:print(json.dumps(verify(a.pdf,json.loads(a.witnesses.read_text())),ensure_ascii=False,indent=2))
 except (ValueError,OSError,KeyError,TypeError) as e:p.exit(2,f'Review blocked: {e}\n')
