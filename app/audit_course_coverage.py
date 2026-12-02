"""Separate indexed pages, teacher citations, explicit suite references and text diagnostics.

None of these counts is an answer-accuracy or semantic course-coverage score.
"""
import json,hashlib,time
from collections import Counter,defaultdict
from core import ROOT
from evidence_text import MATH_GLYPH

def main():
    documents=json.loads((ROOT/'index/documents.json').read_text(encoding='utf-8'))
    pages=[json.loads(line) for line in (ROOT/'index/pages.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    bank=json.loads((ROOT/'teacher/cards.json').read_text(encoding='utf-8'))
    refs=defaultdict(set);topics=defaultdict(set);suite_refs=defaultdict(set);suite_counts={}
    for card in bank['cards']:
        for ref in card['course_refs']:refs[ref['file']].add(ref['page']);topics[ref['file']].add(card['id'])
    for path in (ROOT/'benchmarks/suites').glob('*.json'):
        data=json.loads(path.read_text(encoding='utf-8'))
        cases=data.get('cases',[]);suite_counts[path.name]={'cases':len(cases),'cases_with_explicit_refs':sum(bool(c.get('course_refs')) for c in cases)}
        for case in cases:
            for ref in case.get('course_refs',[]):
                if isinstance(ref,dict) and 'file' in ref and 'page' in ref:suite_refs[ref['file']].add(ref['page'])
    by_file=defaultdict(list)
    for page in pages:by_file[page['file']].append(page)
    records=[]
    for document in documents:
        file=document['file'];items=by_file[file]
        actual=[p['page'] for p in items]
        assert len(actual)==len(set(actual))==document['pages'],file
        assert sorted(actual)==list(range(1,document['pages']+1)),file
        short=[p['page'] for p in items if sum('\u4e00'<=c<='\u9fff' for c in p['text'])<40]
        damaged=[p['page'] for p in items if len(MATH_GLYPH.findall(p['text']))>=3]
        records.append({'file':file,'pages':len(items),'source_type':document['source_type'],'teacher_unique_cited_pages':sorted(refs[file]),'teacher_topics':sorted(topics[file]),'explicit_suite_cited_pages':sorted(suite_refs[file]),'extraction_types':dict(Counter(p.get('extraction','unknown') for p in items)),'needs_ocr_flags':[p['page'] for p in items if p.get('needs_ocr')],'short_chinese_text_pages':short,'damaged_math_glyph_pages':damaged,'empty_text_pages':[p['page'] for p in items if not p['text'].strip()]})
    report={'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'teacher_version':bank['version'],'documents':len(documents),'indexed_pages':len(pages),'semantic_course_coverage_verified':False,'accuracy_score':None,'counts_are_not_exam_coverage':True,'threshold_note':'Fewer than40 Chinese characters and at least3 damaged math glyphs are inspection hints only; figure, title and English pages may be valid. OCR flags are not proof of illegibility.','documents_without_teacher_citation':[r['file'] for r in records if not r['teacher_unique_cited_pages']],'documents_without_explicit_suite_citation':[r['file'] for r in records if not r['explicit_suite_cited_pages']],'suite_reference_metadata':suite_counts,'records':records,'hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['index/documents.json','index/pages.jsonl','teacher/cards.json']}}
    target=ROOT/'benchmarks/course-coverage-audit-stage12.json';target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'documents':len(documents),'pages':len(pages),'no_teacher_citation':report['documents_without_teacher_citation'],'empty_pages':sum(len(r['empty_text_pages']) for r in records),'damaged_math_pages':sum(len(r['damaged_math_glyph_pages']) for r in records),'not_semantic_coverage':True},ensure_ascii=False))

if __name__=='__main__':main()
