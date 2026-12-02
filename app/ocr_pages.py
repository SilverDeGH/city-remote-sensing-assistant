from pathlib import Path
import os,json,time,sys,re
import pymupdf as fitz
import numpy as np
from rapidocr_onnxruntime import RapidOCR
ROOT=Path(__file__).resolve().parent.parent
index=ROOT/'index';cache=index/'ocr_pages';cache.mkdir(exist_ok=True)
candidates=json.loads((index/'ocr_candidates.json').read_text(encoding='utf-8'))
engine=RapidOCR(det_use_cuda=False,cls_use_cuda=False,rec_use_cuda=False,intra_op_num_threads=2,inter_op_num_threads=1)
started=time.time();results=[];failed=[];doc=None;current=None
for i,item in enumerate(candidates):
    cachefile=cache/(str(i)+'.json')
    if cachefile.exists():results.append(json.loads(cachefile.read_text(encoding='utf-8')));continue
    try:
        if current!=item['file']:
            if doc:doc.close()
            current=item['file'];doc=fitz.open(ROOT/'sources'/current)
        page=doc[item['page']-1]
        scale=min(2.1,1700/max(page.rect.width,page.rect.height))
        pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        image=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)[:,:,::-1].copy()
        raw,_=engine(image,use_cls=False)
        kept=[{'text':r[1],'confidence':round(float(r[2]),3)} for r in raw or [] if float(r[2])>=.5]
        text='\n'.join(r['text'] for r in kept)
        result={**item,'ocr_text':text,'lines':kept}
        cachefile.write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8');results.append(result)
    except Exception as e:failed.append({**item,'error':str(e)})
    if (i+1)%5==0:print(f'OCR {i+1}/{len(candidates)}',flush=True)
if doc:doc.close()
lookup={(r['file'],r['page']):r for r in results}
pages=[];improved=0
for line in (index/'pages.jsonl').open(encoding='utf-8'):
    page=json.loads(line);extra=lookup.get((page['file'],page['page']))
    if extra and len(extra['ocr_text'].strip())>=25:
        # Preserve native text; OCR text is explicitly labelled and original page remains available.
        page['text']=page['text']+'\n[图片文字识别]\n'+extra['ocr_text']
        page['extraction']='原生文字+OCR';page['ocr_confidence_note']='图片文字经自动识别，公式和数字请核对原页'
        improved+=1
    pages.append(page)
tmp=index/'pages-ocr.jsonl'
with tmp.open('w',encoding='utf-8') as f:
    for p in pages:f.write(json.dumps(p,ensure_ascii=False)+'\n')
os.replace(tmp,index/'pages.jsonl')
report={'candidate_pages':len(candidates),'processed_pages':len(results),'pages_with_added_text':improved,'failed':failed,'elapsed_seconds':round(time.time()-started),'note':'仅对文字稀少且图片占比明显的候选页执行OCR；其他图表的图内文字可能仍需看原页，公式与数字须核对。'}
(index/'ocr_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
