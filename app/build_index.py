from pathlib import Path
import os,json,re,time,sqlite3,hashlib,sys
import fitz,numpy as np
from core import ROOT,INDEX,DB,Encoder,tokens
INDEX.mkdir(exist_ok=True)
status=INDEX/'build_status.json'
def save_status(**kw):status.write_text(json.dumps({'time':time.strftime('%Y-%m-%d %H:%M:%S'),**kw},ensure_ascii=False),encoding='utf-8')
def clean(text):
    text=text.replace('\x00','')
    lines=[re.sub(r'\s+',' ',x).strip() for x in text.splitlines()]
    return '\n'.join(x for x in lines if x and not re.fullmatch(r'\d{1,4}',x))
def chunks(text, reviewed_short_caption=False):
    # 380 characters keep Chinese BGE documents within its 512-token input limit.
    text=text.strip()
    # Only individually reviewed image captions may bypass the normal length
    # threshold. Never pad a short source with invented explanatory prose.
    minimum=8 if reviewed_short_caption else 25
    if len(text)<=480:return [text] if len(text)>=minimum else []
    result=[];start=0
    while start<len(text):
        end=min(start+420,len(text))
        if end<len(text):
            p=max(text.rfind('\n',start+240,end),text.rfind('。',start+240,end))
            if p>start:end=p+1
        result.append(text[start:end]);start=max(start+1,end-65)
        if end==len(text):break
    return result
started=time.time();pages_path=INDEX/'pages.jsonl';rows=[];docs=[];low=[];page_total=0
extracted=pages_path.exists() and (INDEX/'extraction_complete.json').exists()
if not extracted:
    with pages_path.open('w',encoding='utf-8') as output:
        for path in sorted((ROOT/'sources').glob('*.pdf')):
            doc=fitz.open(path)
            source_type='书稿' if any(x in path.name for x in ['书稿','书稿','立体','提取评价与度量']) else '课件'
            doc_info={'file':path.name,'pages':len(doc),'bytes':path.stat().st_size,'source_type':source_type,'sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest()}
            docs.append(doc_info)
            for i,page in enumerate(doc):
                text=clean(page.get_text('text',sort=True))
                han=len(re.findall(r'[\u4e00-\u9fff]',text))
                entry={'file':path.name,'page':i+1,'text':text,'source_type':source_type,'extraction':'原生文字','chinese_chars':han}
                if han<20 and len(text)<160:
                    area=page.rect.get_area();image_area=0
                    for image in page.get_images(full=True):
                        try:
                            for rect in page.get_image_rects(image[0]):image_area=max(image_area,rect.get_area()/max(1,area))
                        except Exception:pass
                    if image_area>.22:
                        entry['needs_ocr']=True;low.append({'file':path.name,'page':i+1,'native_chars':len(text),'image_coverage':round(image_area,2)})
                output.write(json.dumps(entry,ensure_ascii=False)+'\n');page_total+=1
            save_status(stage='文字提取',file=path.name,pages_done=page_total)
            print(f'Extracted {path.name}: {len(doc)} pages',flush=True)
            doc.close()
    (INDEX/'documents.json').write_text(json.dumps(docs,ensure_ascii=False,indent=2),encoding='utf-8')
    (INDEX/'ocr_candidates.json').write_text(json.dumps(low,ensure_ascii=False,indent=2),encoding='utf-8')
    (INDEX/'extraction_complete.json').write_text(json.dumps({'pages':page_total,'documents':len(docs),'ocr_candidates':len(low)}),encoding='utf-8')
for line in pages_path.open(encoding='utf-8'):
    p=json.loads(line)
    review=p.get('caption_review',{})
    reviewed_short=(review.get('status')=='visually_verified'
                    and review.get('text_sha256')==hashlib.sha256(p['text'].encode('utf-8')).hexdigest()
                    and 'OCR' in p.get('extraction',''))
    for n,part in enumerate(chunks(p['text'], reviewed_short)):
        rows.append({'id':len(rows)+1,'file':p['file'],'page':p['page'],'text':part,'source_type':p['source_type'],'extraction':p.get('extraction','原生文字')})
print(f'Chunks: {len(rows)}',flush=True)
old_vectors=None;old_lookup={}
if (INDEX/'vectors.npy').exists() and (INDEX/'chunks.json').exists():
    old_rows=json.loads((INDEX/'chunks.json').read_text(encoding='utf-8'))
    old_vectors=np.load(INDEX/'vectors.npy',mmap_mode='r')
    if len(old_rows)==len(old_vectors):
        old_lookup={(r['file'],r['page'],r['text']):i for i,r in enumerate(old_rows)}
con=sqlite3.connect(DB);con.execute('DROP TABLE IF EXISTS fts');con.execute('CREATE VIRTUAL TABLE fts USING fts5(words, tokenize="unicode61")')
con.executemany('INSERT INTO fts(rowid,words) VALUES (?,?)',[(r['id'],' '.join(tokens(r['text']))) for r in rows]);con.commit();con.close()
(INDEX/'chunks.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
encoder=Encoder();batch=24
vec=np.lib.format.open_memmap(INDEX/'vectors-building.npy',mode='w+',dtype=np.float32,shape=(len(rows),512))
for start in range(0,len(rows),batch):
    part=rows[start:start+batch]
    # Prefix a short title to disambiguate terse slide fragments.
    texts=[r['file'].replace('.pdf','')[:45]+'\n'+r['text'] for r in part]
    encoded=np.zeros((len(part),512),dtype=np.float32)
    missing=[]
    for i,r in enumerate(part):
        old_i=old_lookup.get((r['file'],r['page'],r['text']))
        if old_i is None:missing.append(i)
        else:encoded[i]=old_vectors[old_i]
    if missing:
        new_vecs=encoder.encode([texts[i] for i in missing])
        for i,v in zip(missing,new_vecs):encoded[i]=v
    if encoded.shape[1]!=vec.shape[1]:raise RuntimeError('Unexpected embedding dimension')
    vec[start:start+len(part)]=encoded
    if start%(batch*10)==0:
        save_status(stage='语义索引',done=start+len(part),total=len(rows),elapsed_seconds=round(time.time()-started))
        print(f'Embedded {start+len(part)}/{len(rows)}',flush=True)
vec.flush();del vec
if old_vectors is not None:del old_vectors
os.replace(INDEX/'vectors-building.npy',INDEX/'vectors.npy')
save_status(stage='完成',chunks=len(rows),elapsed_seconds=round(time.time()-started))
print('INDEX READY',flush=True)
