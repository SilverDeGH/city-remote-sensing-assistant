"""Exercise actual indexing in an isolated fixture, never the active corpus."""
from pathlib import Path
import json,time,subprocess
from unittest.mock import patch
import pymupdf as fitz
import library_update as lib

actual=lib.ROOT
fixture=actual/'temp'/('import-check-'+str(time.time_ns()))
for folder in ['index','sources','logs','app']:(fixture/folder).mkdir(parents=True,exist_ok=True)
(fixture/'index/documents.json').write_text('[]',encoding='utf-8')
(fixture/'index/pages.jsonl').write_text('',encoding='utf-8')
(fixture/'index/extraction_complete.json').write_text('{}',encoding='utf-8')
source=fixture/'input.pdf'
with fitz.open() as doc:
    page=doc.new_page()
    page.insert_text((40,60),'城市遥感测试资料：城市绿视率用于描述人在街道视角观察到的绿色植被比例。',fontname='china-s',fontsize=12)
    doc.save(source)
original_popen=subprocess.Popen
def run_index(args,**kwargs):
    args=[str(actual/'runtime/venv/Scripts/python.exe'),str(actual/'app/build_index.py')]
    kwargs['cwd']=actual/'app'
    return original_popen(args,**kwargs)
with patch.object(lib,'ROOT',fixture),patch.object(lib,'status',return_value={'busy':False}),patch.object(lib,'stop') as stopped,patch.object(lib,'start',return_value={}),patch.object(lib.subprocess,'Popen',side_effect=run_index):
    result=lib.update([str(source)])
    assert result['added']==1 and result['added_pages']==1
    assert Path(result['backup']).is_dir() and stopped.call_count==1
    before=(fixture/'index/pages.jsonl').read_bytes()
    assert '城市绿视率' in before.decode('utf-8')
    assert lib.update([str(source)])['added']==0
    broken=fixture/'broken.pdf';broken.write_bytes(b'not a PDF')
    try:lib.update([str(broken)])
    except Exception:pass
    else:raise AssertionError('Invalid PDF should fail')
    assert (fixture/'index/pages.jsonl').read_bytes()==before
    other=fixture/'other.pdf'
    with fitz.open() as doc:
        page=doc.new_page();page.insert_text((40,60),'另一份资料用于检查资料库切换失败后自动恢复原有索引和已有答案来源。',fontname='china-s',fontsize=12);doc.save(other)
    with patch.object(lib,'start',side_effect=[RuntimeError('simulated restart failure'),{}]):
        try:lib.update([str(other)])
        except RuntimeError as error:assert 'simulated' in str(error)
        else:raise AssertionError('Expected simulated failure')
    assert (fixture/'index/pages.jsonl').read_bytes()==before
report={'isolated_fixture':str(fixture),'actual_embedding_build':True,'import_and_backup':True,'duplicate_skipped':True,'invalid_pdf_keeps_index':True,'restart_failure_rolls_back':True}
(actual/'benchmarks/library-import-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
