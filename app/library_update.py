"""Import PDFs into a staged index and activate it only after validation."""
from pathlib import Path
import sys,json,hashlib,shutil,time,subprocess,os,re,uuid
import pymupdf as fitz
from desktop_services import ROOT,environment,status,stop,start

def progress(message):print(message,flush=True)
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def clean(text):
    lines=[re.sub(r'\s+',' ',x).strip() for x in text.replace('\x00','').splitlines()]
    return '\n'.join(x for x in lines if x and not re.fullmatch(r'\d{1,4}',x))

def update(paths):
    current=status()
    if current and current.get('busy'):raise RuntimeError('请先等待当前题目完成，再更新资料库。')
    active=ROOT/'index';stamp=time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
    staged=ROOT/('index-staging-'+stamp)
    backup=ROOT/'backups/indices'/stamp
    for path in [active,staged,backup]:
        if not path.resolve().is_relative_to(ROOT.resolve()):raise RuntimeError('资料库路径校验失败。')
    progress('准备资料库副本，原资料保持可用……')
    shutil.copytree(active,staged)
    docs=json.loads((staged/'documents.json').read_text(encoding='utf-8'))
    known={d['sha256'] for d in docs};names={d['file'] for d in docs}
    pages=[];ocr=None;added=0;ocr_added=0
    for source in paths:
        source=Path(source).resolve()
        if source.suffix.lower()!='.pdf' or not source.is_file():raise ValueError('请选择有效的 PDF 文件。')
        checksum=digest(source)
        if checksum in known:progress('已存在，跳过：'+source.name);continue
        with fitz.open(source) as doc:
            if doc.needs_pass:raise ValueError('请先解除 PDF 密码保护：'+source.name)
            filename=source.name
            destination=ROOT/'sources'/filename
            if filename in names or (destination.exists() and digest(destination)!=checksum):
                filename=source.stem+'-'+checksum[:8]+'.pdf';destination=ROOT/'sources'/filename
            if not destination.exists():shutil.copy2(source,destination)
            info={'file':filename,'pages':len(doc),'bytes':destination.stat().st_size,'source_type':'课件','sha256':checksum}
            for i,page in enumerate(doc):
                text=clean(page.get_text('text',sort=True));extraction='原生文字'
                if len(text)<100 and page.get_images():
                    if ocr is None:
                        from rapidocr_onnxruntime import RapidOCR
                        ocr=RapidOCR(det_use_cuda=False,cls_use_cuda=False,rec_use_cuda=False,intra_op_num_threads=2,inter_op_num_threads=1)
                    import numpy as np
                    scale=min(2,1600/max(page.rect.width,page.rect.height));pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
                    image=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)[:,:,::-1].copy()
                    found,_=ocr(image,use_cls=False)
                    extra='\n'.join(x[1] for x in found or [] if x[2]>=.5)
                    if len(extra.strip())>=25:text+='\n[图片文字识别]\n'+extra;extraction='原生文字+OCR';ocr_added+=1
                pages.append({'file':filename,'page':i+1,'text':text,'source_type':'课件','extraction':extraction,'chinese_chars':len(re.findall(r'[\u4e00-\u9fff]',text))})
                if i%10==0:progress(f'读取 {filename} · 第 {i+1}/{len(doc)} 页')
            docs.append(info);known.add(checksum);names.add(filename);added+=1
    if not added:
        progress('所选资料已在库中，无需更新。')
        return {'added':0,'documents':len(docs)}
    with (staged/'pages.jsonl').open('a',encoding='utf-8') as f:
        for page in pages:f.write(json.dumps(page,ensure_ascii=False)+'\n')
    (staged/'documents.json').write_text(json.dumps(docs,ensure_ascii=False,indent=2),encoding='utf-8')
    (staged/'extraction_complete.json').write_text(json.dumps({'documents':len(docs),'added_documents':added,'added_pages':len(pages)}),encoding='utf-8')
    env=environment();env['URBAN_RS_INDEX']=str(staged)
    progress('更新关键词和语义索引，已有向量会复用……')
    process=subprocess.Popen([str(ROOT/'runtime/venv/Scripts/python.exe'),str(ROOT/'app/build_index.py')],cwd=ROOT/'app',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
    for line in process.stdout:progress(line.strip())
    if process.wait():raise RuntimeError('索引构建未完成，原资料库仍保持不变。')
    import numpy as np
    rows=json.loads((staged/'chunks.json').read_text(encoding='utf-8'))
    vector=np.load(staged/'vectors.npy',mmap_mode='r')
    if len(vector)!=len(rows) or not rows:raise RuntimeError('新资料库校验失败，未切换。')
    del vector
    current=status()
    if current and current.get('busy'):raise RuntimeError('资料已整理，但当前正在作答，暂未切换。稍后重新导入即可继续。')
    progress('资料校验通过，正在切换并重新加载……')
    stop(all_services=False)
    backup.parent.mkdir(parents=True,exist_ok=True)
    active.rename(backup)
    try:
        staged.rename(active)
        start()
    except Exception:
        if active.exists():active.rename(ROOT/('index-failed-'+stamp))
        backup.rename(active);start();raise
    report={'added':added,'added_pages':len(pages),'added_ocr_pages':ocr_added,'documents':len(docs),'chunks':len(rows),'backup':str(backup)}
    (ROOT/'logs/last-import.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    try:
        job=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
        report=update(job['paths']);print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
    except Exception as e:
        import traceback
        traceback.print_exc();sys.exit(1)
