"""Verify the real recovery preserved every other page and existing embedding."""
import json,hashlib,time,subprocess
import numpy as np
from core import ROOT
from desktop_services import status,session,environment

def read(path):return json.loads(path.read_text(encoding='utf-8'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

report=read(ROOT/'benchmarks/caption-recovery-stage12.json')
backup=__import__('pathlib').Path(report['backup']);active=ROOT/'index'
old_pages=[json.loads(line) for line in (backup/'pages.jsonl').read_text(encoding='utf-8').splitlines()]
pages=[json.loads(line) for line in (active/'pages.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(old_pages)==len(pages)==4804
changes=[(a,b) for a,b in zip(old_pages,pages) if a!=b]
assert len(changes)==1
before,after=changes[0]
assert before['file']==after['file']=='城市遥感基础(1).pdf' and before['page']==after['page']==13
assert before['text']=='' and after['text']=='大连港口全色\n多光谱融合2.1米'
assert digest(active/'documents.json')==digest(backup/'documents.json')
old_rows=read(backup/'chunks.json');rows=read(active/'chunks.json')
key=lambda row:(row['file'],row['page'],row['text'])
lookup={key(row):i for i,row in enumerate(rows)}
original=np.load(backup/'vectors.npy',mmap_mode='r');actual=np.load(active/'vectors.npy',mmap_mode='r')
assert all(np.array_equal(original[i],actual[lookup[key(row)]]) for i,row in enumerate(old_rows))
assert len(rows)==len(old_rows)+1
del original,actual
assert status() and not status().get('busy')
s=session();started=time.perf_counter()
response=s.post('http://127.0.0.1:8765/api/search',json={'question':'大连港口全色 多光谱融合2.1米','kind':'简答题'},timeout=60)
response.raise_for_status();retrieved=response.json()['sources']
assert any(key(row)==key(after) for row in retrieved),retrieved
hashes={name:digest(active/name) for name in ['pages.jsonl','chunks.json','vectors.npy','course.sqlite3']}
result=subprocess.run([str(ROOT/'runtime/venv/Scripts/python.exe'),str(ROOT/'app/recover_verified_caption.py')],env=environment(),cwd=ROOT/'app',capture_output=True,text=True,encoding='utf-8')
assert result.returncode==0 and 'Already recovered' in result.stdout,result.stderr
assert hashes=={name:digest(active/name) for name in hashes}
out={'pages':len(pages),'only_target_page_changed':True,'documents_manifest_unchanged':True,
     'old_vectors_exactly_preserved':len(old_rows),'new_chunks':len(rows),'live_api_retrieval':True,
     'retrieval_and_idempotence_seconds':round(time.perf_counter()-started,2),'rerun_no_mutation':True,
     'ocr_not_mislabeled_native_text': 'OCR' in after['extraction'],'index_hashes':hashes,
     'source_pdf_not_modified':digest(ROOT/'sources'/after['file'])==after['caption_review']['source_pdf_sha256'],
     'scope':'One short caption; not semantic interpretation of the aerial image or verification of all OCR pages.'}
assert out['source_pdf_not_modified']
(ROOT/'benchmarks/caption-recovery-check-stage12.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False))
