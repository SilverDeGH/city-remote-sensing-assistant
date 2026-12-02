"""Stage and validate one visually checked OCR caption, then activate with rollback.

This is a targeted maintenance operation, not a bulk OCR rerun. The exact image
and PDF identities are pinned in the review record before mutation.
"""
import json,hashlib,shutil,subprocess,time,uuid,re
from pathlib import Path
from desktop_services import ROOT,status,environment,stop,start

FILE='城市遥感基础(1).pdf'
PAGE=13
TEXT='大连港口全色\n多光谱融合2.1米'

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
    current=status()
    if current and current.get('busy'):raise RuntimeError('当前正在作答，未修改资料库。')
    audit_path=ROOT/'benchmarks/empty-page-render-audit-stage12.json'
    audit=json.loads(audit_path.read_text(encoding='utf-8'))
    entry=next(r for r in audit['records'] if r['file']==FILE and r['page']==PAGE)
    image=Path(entry['image'])
    assert sha(image)==entry['image_sha256']
    ocr=json.loads((ROOT/'benchmarks/caption-ocr-stage12.json').read_text(encoding='utf-8'))
    assert '\n'.join(r[1] for r in ocr['result'])==TEXT
    assert all(r[2]>.98 for r in ocr['result'])
    active=ROOT/'index'
    pages=[json.loads(line) for line in (active/'pages.jsonl').read_text(encoding='utf-8').splitlines()]
    matches=[r for r in pages if r['file']==FILE and r['page']==PAGE]
    assert len(matches)==1
    page=matches[0]
    if page['text']==TEXT and page.get('caption_review',{}).get('status')=='visually_verified':
        print('Already recovered; no mutation.');return
    assert not page['text'].strip(), 'Refuse to overwrite existing extracted text'
    docs=json.loads((active/'documents.json').read_text(encoding='utf-8'))
    document=next(d for d in docs if d['file']==FILE)
    assert sha(ROOT/'sources'/FILE)==document['sha256']
    review={'status':'visually_verified','text_sha256':hashlib.sha256(TEXT.encode('utf-8')).hexdigest(),
            'image_sha256':entry['image_sha256'],'source_pdf_sha256':document['sha256'],
            'ocr_record':'benchmarks/caption-ocr-stage12.json','image':entry['image'],
            'scope':'Caption characters only. No interpretation of aerial image content.'}
    page.update(text=TEXT,extraction='OCR（图片说明人工核对）',chinese_chars=len(re.findall(r'[\u4e00-\u9fff]',TEXT)),needs_ocr=False,caption_review=review)
    stamp='caption-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
    staged=ROOT/('index-staging-'+stamp);backup=ROOT/'backups/indices'/stamp
    shutil.copytree(active,staged)
    with (staged/'pages.jsonl').open('w',encoding='utf-8') as stream:
        for record in pages:stream.write(json.dumps(record,ensure_ascii=False)+'\n')
    env=environment();env['URBAN_RS_INDEX']=str(staged)
    log=ROOT/'logs'/('build-'+stamp+'.log')
    with log.open('w',encoding='utf-8') as output:
        result=subprocess.run([str(ROOT/'runtime/venv/Scripts/python.exe'),str(ROOT/'app/build_index.py')],cwd=ROOT/'app',env=env,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:raise RuntimeError('Staging build failed; active index untouched: '+str(log))
    import numpy as np
    old=json.loads((active/'chunks.json').read_text(encoding='utf-8'))
    rows=json.loads((staged/'chunks.json').read_text(encoding='utf-8'))
    key=lambda row:(row['file'],row['page'],row['text'],row['extraction'])
    expected=(FILE,PAGE,TEXT,page['extraction'])
    assert len(rows)==len(old)+1 and {key(r) for r in rows}=={key(r) for r in old}|{expected}
    vectors=np.load(staged/'vectors.npy',mmap_mode='r')
    assert vectors.shape==(len(rows),512) and np.isfinite(vectors).all()
    del vectors
    # Check both full-text and semantic retrieval from the staging directory.
    probe=ROOT/'temp'/('probe-'+stamp+'.json')
    code="import json; from core import Retriever; r=Retriever().search('大连港口全色 多光谱融合2.1米',limit=5); print(json.dumps(r,ensure_ascii=False))"
    result=subprocess.run([str(ROOT/'runtime/venv/Scripts/python.exe'),'-c',code],cwd=ROOT/'app',env=env,capture_output=True,text=True,encoding='utf-8',creationflags=subprocess.CREATE_NO_WINDOW)
    probe.write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
    assert result.returncode==0,result.stderr
    retrieved=json.loads(result.stdout)
    assert any(r['file']==FILE and r['page']==PAGE and r['text']==TEXT for r in retrieved),'Recovered caption not retrievable'
    current=status()
    if current and current.get('busy'):raise RuntimeError('当前正在作答，保留暂存索引，未切换。')
    stop(all_services=False)
    backup.parent.mkdir(parents=True,exist_ok=True)
    active.rename(backup)
    try:
        staged.rename(active);start()
        assert status() and not status().get('busy')
    except Exception:
        if active.exists():active.rename(ROOT/('index-failed-'+stamp))
        backup.rename(active);start();raise
    for item in audit['records']:
        item['visual_review_status']='verified_blank' if item['non_white_pixel_fraction']==0 else 'verified_image_caption'
    audit.update(index_modified=True,recovered_caption={'file':FILE,'page':PAGE,'text':TEXT,'review':review},
                 note='Six pages visually verified blank; one image caption recovered with checked OCR. This is not whole-course OCR verification.')
    audit_path.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    report={'activated':True,'original_pages':len(pages),'old_chunks':len(old),'new_chunks':len(rows),'other_chunk_text_unchanged':True,
            'backup':str(backup),'staging_retrieval_probe':str(probe),'review':review,'weight_training':False}
    (ROOT/'benchmarks/caption-recovery-stage12.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
