"""Read-only source/PDF role review; no CAD, no paper/plotter claim."""
import fitz,hashlib,math,json,numpy as np,sys
from pathlib import Path
root=Path(sys.argv[1]);report=Path(sys.argv[2]);OUT=Path(__file__).parent;leaf=root/'examples/hlr-0372';p=leaf/'SPURV-0372.pdf';U=72/25.4
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
raw=json.loads((leaf/'requirements.json').read_text());q=raw['geometry'];A=q['web_A']['opening'];hx,hz=A['center_xz'];r=A['diameter'];BASE=q['base']['through_holes'];assert len(BASE)==2
# Actual source-derived, independent of renderer calls. Scale2 and basis verified in full leaf report.
centers=[('A_opening_front',(80+2*hx,140-2*hz),r),('base_hole_1_plan',(80+2*BASE[0]['xy'][0],370-2*BASE[0]['xy'][1]),BASE[0]['diameter']),('base_hole_2_plan',(80+2*BASE[1]['xy'][0],370-2*BASE[1]['xy'][1]),BASE[1]['diameter']),('A_opening_rear_of_G_cut',(690-2*hx,449-2*hz),r),('A_opening_longitudinal_A_cut',(690-2*hx,112-2*hz),r)]
rows=[];summary=[];source=json.loads(report.read_text());row=next(r for r in source['sheets']if r['id']=='СПУРВ.0372');assert row['pdf_sha256']==sha(p)=='205305feb4d0b8cf5d44add1b5d9be8983772eee7ca03138655239a99d420502'
with fitz.open(p)as doc:
 page=doc[0];ds=page.get_drawings();W,H=page.rect.width/U,page.rect.height/U
 for i,v in enumerate(ds):
  w=(v.get('width')or 0)/U;b=v['rect']
  if v.get('type')not in('s','fs')or v.get('color')!=(0.,0.,0.)or w<=0 or max(b.width,b.height)/U<1 or v.get('stroke_opacity',1)==0 or w>=.296:continue
  assert len(v['items'])==1 and v['items'][0][0]=='l' and abs(w-.28)<.00001
  a,b=[tuple(n/U for n in z)for z in v['items'][0][1:]];ax=0 if abs(a[1]-b[1])<.001 else 1;assert abs(a[ax]-b[ax])>1
  hit=[(name,c,radius)for name,c,radius in centers if abs(a[1-ax]-c[1-ax])<.001 and abs(b[1-ax]-c[1-ax])<.001 and max(abs(a[ax]-c[ax]),abs(b[ax]-c[ax]))<=radius+3.001];assert len(hit)==1;name,c,radius=hit[0]
  # Independently confirm visible actual raster core, not physical plotter width.
  dd=tuple((y-x)/math.dist(a,b)for x,y in zip(a,b));n=(-dd[1],dd[0]);margin=.4;pix=page.get_pixmap(dpi=1200,clip=fitz.Rect((min(a[0],b[0])-margin)*U,(min(a[1],b[1])-margin)*U,(max(a[0],b[0])+margin)*U,(max(a[1],b[1])+margin)*U),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride));scale=1200/25.4;X,Y=np.meshgrid((pix.x+np.arange(pix.width)+.5)/scale-a[0],(pix.y+np.arange(pix.height)+.5)/scale-a[1]);L=X*dd[0]+Y*dd[1];N=X*n[0]+Y*n[1];mask=(L>.08)&(L<math.dist(a,b)-.08)&(abs(N)<.07);assert mask.sum()>10 and np.all(im[mask]<140)
  rows.append({'actual_path_index':i,'role':'thin_chain_centerline_component','source_feature':name,'actual_segment_paper_mm':[a,b],'center_paper_mm':c,'axis':'horizontal'if ax==0 else'vertical','width_mm':w,'length_mm':math.dist(a,b),'visible_1200dpi_core_samples':int(mask.sum())})
 assert len(rows)==50 and [r['actual_path_index']for r in rows]==list(range(2745,2775))+list(range(2821,2841))
 for name,c,radius in centers:
  contour=[]
  for v in ds:
   w=(v.get('width')or 0)/U
   if v.get('type')!='s' or abs(w-.6)>.005:continue
   for it in v['items']:
    if it[0]!='l':continue
    a,b=[tuple(x/U for x in z)for z in it[1:]]
    if max(abs(math.dist(a,c)-radius),abs(math.dist(b,c)-radius))<.003:contour.append(w)
  assert len(contour)>20
  groups=[]
  for ax in ('horizontal','vertical'):
   hit=[r for r in rows if r['source_feature']==name and r['axis']==ax];assert len(hit)==5;k=0 if ax=='horizontal'else 1;iv=sorted(tuple(sorted((r['actual_segment_paper_mm'][0][k],r['actual_segment_paper_mm'][1][k])))for r in hit);gaps=[b[0]-a[1]for a,b in zip(iv,iv[1:])];assert all(abs(g-1.5)<.002 for g in gaps) and iv[2][0]<c[k]<iv[2][1];groups.append({'axis':ax,'actual_lengths_mm':[b-a for a,b in iv],'actual_gaps_mm':gaps})
  summary.append({'source_feature':name,'center_mm':c,'physical_circle_diameter_mm':radius*2,'actual_contour_segment_count':len(contour),'actual_contour_width_mm':contour[0],'ratio_centerline_to_main':rows[0]['width_mm']/contour[0],'actual_segments':groups})
assert row['pages'][0]['candidate_paths_below']==50
result={'status':'REVIEW_SELECTED_STROKE_CANDIDATES_ROLE_CLASSIFIED','pdf_sha256':sha(p),'source_requirements_sha256':sha(leaf/'requirements.json'),'drawing_source_sha256':sha(leaf/'drawing.py'),'centerlines_source_sha256':sha(leaf/'centerlines.py'),'corpus_registry_sha256':sha(root/'examples/corpus-v1.json'),'poststrict_width_report_sha256':sha(report),'paper_mm':[W,H],'actual_centerline_path_count':len(rows),'all_paths_classified':True,'actual_path_rows':rows,'five_crosses':summary,'authority':{'relative':'ГОСТ 2.303-68 табл.1 строка5: штрихпунктирная тонкая s/3..s/2, actual .28/.6≈.4667 in range','absolute':'ГОСТ 2.303-68 §6 табл.2: paper larger side≥841 mm, ink/pencil minimum .3 mm','source':'https://helpeng.ru/public/normdoc/eskd/gost_2.303-68.pdf#page=5','visual_table_read':True,'electronic_scope_caveat':'Primary displayed issue has amendments1/2; post-amendment3 electronic scope distinct, table rule still paper-drawing ink/pencil; actual print process not measured.'},'classification':'All 50 actual centerline components, no undersized contour/hatch/dimension. Ratio consistent, nominal paper vector .28 below absolute .30 selected A1 ink-like screen. Retain REVIEW, not paper conformity or verified deficient physical plot. No freeze change requested.','future_correction_if_adopted':'Use .30 nominal for A1 center strokes and narrow PDF decimal precision handling for centerline check; preserve endpoints, dash pattern, address, do not weaken normative .30 threshold. New source/replay/locality and negative test required.','manufacturing_release_allowed':False}
(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(len(rows),sum(r['visible_1200dpi_core_samples']for r in rows),[s['ratio_centerline_to_main']for s in summary]);print(sha(OUT/'report.json'))
