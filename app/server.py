import os,time,json,threading,logging,re
from pathlib import Path
from urllib.parse import quote
import requests
from flask import Flask,request,jsonify,Response,send_file,abort,stream_with_context
from core import ROOT,INDEX,MODEL,OLLAMA,Retriever,prompt_for,checked_ndvi,checked_calculation,review_answer
from verbatim import VerbatimIndex
import teaching
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=128*1024
logging.basicConfig(filename=ROOT/'logs/web.log',level=logging.INFO,format='%(asctime)s %(message)s',encoding='utf-8')
http=requests.Session();http.trust_env=False
retriever=None;retriever_lock=threading.Lock();generation_lock=threading.Lock()
cancel_generation=threading.Event()
verbatim_index=None;verbatim_lock=threading.Lock()
state={'warming':False,'warm_error':None,'warmed':False}
def get_retriever():
    global retriever
    with retriever_lock:
        if retriever is None:retriever=Retriever()
    return retriever
def get_verbatim():
    global verbatim_index
    with verbatim_lock:
        if verbatim_index is None:verbatim_index=VerbatimIndex(INDEX/'pages.jsonl')
    return verbatim_index
def model_info():
    try:
        r=http.get(OLLAMA+'/api/ps',timeout=3);r.raise_for_status()
        return r.json().get('models',[])
    except requests.RequestException:return []
def warm():
    if state['warming']:return
    state['warming']=True;state['warm_error']=None
    try:
        get_retriever()
        check=http.post(OLLAMA+'/api/show',json={'model':MODEL},timeout=10)
        check.raise_for_status()
        finetune=check.json().get('model_info',{}).get('general.finetune','')
        if 'instruct' not in finetune.lower():
            raise RuntimeError('快答模型正在准备，当前仍可使用“只查课件”。')
        r=http.post(OLLAMA+'/api/chat',json={'model':MODEL,'messages':[{'role':'user','content':'只回答：准备好了'}],'think':False,'stream':False,'keep_alive':'60m','options':{'num_ctx':6144,'num_predict':8}},timeout=180)
        r.raise_for_status();data=r.json()
        if data.get('error'):raise RuntimeError(data['error'])
        state['warmed']=True
    except Exception as e:state['warm_error']=str(e);state['warmed']=False
    finally:state['warming']=False
@app.before_request
def local_only():
    if request.remote_addr not in ('127.0.0.1','::1'):abort(403)
    if request.host.split(':')[0] not in ('127.0.0.1','localhost'):abort(403)
    origin=request.headers.get('Origin','')
    if origin and origin not in ('http://127.0.0.1:8765','http://localhost:8765'):abort(403)
@app.get('/')
def home():return send_file(ROOT/'app/index.html')
@app.get('/api/status')
def status():
    docs=json.loads((INDEX/'documents.json').read_text(encoding='utf-8')) if (INDEX/'documents.json').exists() else []
    build=json.loads((INDEX/'build_status.json').read_text(encoding='utf-8')) if (INDEX/'build_status.json').exists() else {}
    ocr=json.loads((INDEX/'ocr_report.json').read_text(encoding='utf-8')) if (INDEX/'ocr_report.json').exists() else None
    models=model_info()
    return jsonify({'model':MODEL,'documents':len(docs),'pages':sum(d['pages'] for d in docs),'build':build,'loaded':bool(models),'models':models,'busy':generation_lock.locked(),**state,'ocr':ocr,'reranking':bool(retriever and retriever.reranker),'rerank_error':retriever.rerank_error if retriever else None,'teacher':teaching.summary()})
@app.post('/api/warm')
def prewarm():
    if not state['warming']:threading.Thread(target=warm,daemon=True).start()
    return jsonify({'ok':True})
def validate_input():
    data=request.get_json(silent=True) or {}
    q=str(data.get('question','')).strip()
    kind=data.get('kind','简答题');length=data.get('length','标准')
    if not 2<=len(q)<=3000:raise ValueError('请输入2至3000字的问题。')
    if kind not in ['填空题','名词解释','简答题','综合题']:raise ValueError('不支持的题型。')
    if length not in ['标准','精简']:length='标准'
    return q,kind,length
def sources_for(q,kind):
    count={'填空题':3,'名词解释':4,'简答题':5,'综合题':6}[kind]
    rows,seconds=get_retriever().search(q,count,kind,rerank=checked_calculation(q) is None)
    docs=json.loads((INDEX/'documents.json').read_text(encoding='utf-8'))
    ids={d['file']:i for i,d in enumerate(docs)}
    for i,r in enumerate(rows,1):
        r['label']=f'S{i}';r['pdf_url']=f'/pdf/{ids[r["file"]]}#page={r["page"]}';r['preview_url']=f'/page/{ids[r["file"]]}/{r["page"]}'
    return rows,seconds
@app.post('/api/search')
def search():
    try:q,kind,length=validate_input();rows,seconds=sources_for(q,kind);return jsonify({'sources':rows,'search_seconds':seconds})
    except ValueError as e:return jsonify({'error':str(e)}),400
    except Exception as e:logging.exception('Search failed');return jsonify({'error':'资料检索暂不可用：'+str(e)}),503
@app.post('/api/answer')
def answer():
    try:q,kind,length=validate_input()
    except ValueError as e:return jsonify({'error':str(e)}),400
    mode=(request.get_json(silent=True) or {}).get('mode','标准参考')
    if mode not in ['标准参考','资料要点','深入推理']:return jsonify({'error':'不支持的作答模式。'}),400
    if not generation_lock.acquire(blocking=False):return jsonify({'error':'上一题还在回答，请先等待或停止。'}),409
    cancel_generation.clear()
    def emit(data):return json.dumps(data,ensure_ascii=False)+'\n'
    @stream_with_context
    def generate():
        text='';rows=[]
        def direct_source(direct):
            docs=json.loads((INDEX/'documents.json').read_text(encoding='utf-8'))
            docid=next(i for i,d in enumerate(docs) if d['file']==direct['file'])
            source={k:direct[k] for k in ['file','page','source_type','extraction']}
            source.update({'label':'S1','text':direct['answer'],'pdf_url':f'/pdf/{docid}#page={direct["page"]}','preview_url':f'/page/{docid}/{direct["page"]}'})
            return source
        flow=None
        try:
            from answer_engine import AnswerEngine
            engine=AnswerEngine(get_verbatim,sources_for,http,state,cancel_generation,direct_source)
            flow=engine.answer(q,kind,length,mode)
            for event in flow:
                if event['type']=='token':text+=event['text']
                elif event['type']=='sources':rows=event['sources']
                if event['type'] in ('done','cancelled') or event['type']=='part_done':
                    metadata=event.get('partial_result',event)
                    with (ROOT/'logs/answers.jsonl').open('a',encoding='utf-8') as log:
                        log.write(json.dumps({'time':time.strftime('%Y-%m-%d %H:%M:%S'),'question':q,'kind':kind,'answer':text,'sources':rows,**metadata},ensure_ascii=False)+'\n')
                yield emit(event)
        except GeneratorExit:raise
        except Exception as e:logging.exception('Answer failed');yield emit({'type':'error','message':'回答未完成：'+str(e)})
        finally:
            try:
                if flow is not None:flow.close()
            finally:
                generation_lock.release()
    return Response(generate(),mimetype='application/x-ndjson',headers={'Cache-Control':'no-store','X-Accel-Buffering':'no'})

@app.post('/api/cancel')
def cancel():
    cancel_generation.set()
    return jsonify({'ok':True,'busy':generation_lock.locked()})
def document(docid):
    docs=json.loads((INDEX/'documents.json').read_text(encoding='utf-8'))
    if not 0<=docid<len(docs):abort(404)
    path=ROOT/'sources'/docs[docid]['file']
    if path.parent.resolve()!=(ROOT/'sources').resolve():abort(403)
    return path
@app.get('/pdf/<int:docid>')
def pdf(docid):return send_file(document(docid),mimetype='application/pdf',conditional=True)
@app.get('/page/<int:docid>/<int:page>')
def page(docid,page):
    import fitz,io
    with fitz.open(document(docid)) as doc:
        if not 1<=page<=len(doc):abort(404)
        p=doc[page-1];scale=min(1.5,1400/max(p.rect.width,p.rect.height))
        data=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).tobytes('png')
    return send_file(io.BytesIO(data),mimetype='image/png')
if __name__=='__main__':
    (ROOT/'logs').mkdir(exist_ok=True)
    threading.Thread(target=warm,daemon=True).start()
    app.run(host='127.0.0.1',port=8765,threaded=True,debug=False,use_reloader=False)
