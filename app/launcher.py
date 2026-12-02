from pathlib import Path
import os,sys,json,time,subprocess,webbrowser,urllib.request,shutil
ROOT=Path(__file__).resolve().parent.parent
env=os.environ.copy()
for key,rel in {'TEMP':'temp','TMP':'temp','UV_CACHE_DIR':'cache/uv','HF_HOME':'cache/huggingface','HF_HUB_CACHE':'cache/huggingface/hub','TRANSFORMERS_CACHE':'cache/transformers','USERPROFILE':'runtime/profile','LOCALAPPDATA':'cache/local','APPDATA':'cache/roaming','PYTHONPYCACHEPREFIX':'cache/pycache','PLAYWRIGHT_BROWSERS_PATH':'runtime/browsers'}.items():
    folder=ROOT/rel;folder.mkdir(parents=True,exist_ok=True);env[key]=str(folder)
bundled_ollama=ROOT/'runtime/ollama/ollama.exe'
env.setdefault('OLLAMA_HOST','127.0.0.1:11439' if bundled_ollama.exists() else '127.0.0.1:11434')
if bundled_ollama.exists():env.setdefault('OLLAMA_MODELS',str(ROOT/'models/ollama'))
env.update({'OLLAMA_NO_CLOUD':'1','OLLAMA_CONTEXT_LENGTH':'6144','OLLAMA_KEEP_ALIVE':'60m','OLLAMA_NUM_PARALLEL':'1','OLLAMA_MAX_LOADED_MODELS':'1','OLLAMA_VULKAN':'1','PYTHONUTF8':'1'})
def ready(url):
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=2) as r:return r.status==200
    except Exception:return False
processes={}
python_executable=os.environ.get('URBAN_RS_PYTHON') or str(ROOT/'.venv/Scripts/python.exe' if (ROOT/'.venv/Scripts/python.exe').exists() else sys.executable)
ollama_executable=os.environ.get('URBAN_RS_OLLAMA') or str(ROOT/'runtime/ollama/ollama.exe')
if not Path(ollama_executable).exists():ollama_executable=shutil.which('ollama') or ollama_executable
flags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP
def launch(name,args):
    out=(ROOT/'logs'/f'{name}.stdout.log').open('a',encoding='utf-8')
    err=(ROOT/'logs'/f'{name}.stderr.log').open('a',encoding='utf-8')
    p=subprocess.Popen(args,cwd=ROOT/'app',env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,creationflags=flags)
    processes[name]={'pid':p.pid,'executable':args[0]}
    return p
ollama_url='http://'+env['OLLAMA_HOST'].removeprefix('http://').removeprefix('https://')
if not ready(ollama_url+'/api/version'):
    if not Path(ollama_executable).exists():raise RuntimeError('未找到 Ollama，请安装后重试。')
    launch('ollama',[ollama_executable,'serve'])
    for _ in range(60):
        if ready(ollama_url+'/api/version'):break
        time.sleep(1)
    else:raise RuntimeError('模型服务未启动，请查看 E 盘 logs/ollama.stderr.log')
if not ready('http://127.0.0.1:8765/api/status'):
    launch('web',[python_executable,str(ROOT/'app/server.py')])
    for _ in range(60):
        if ready('http://127.0.0.1:8765/api/status'):break
        time.sleep(1)
    else:raise RuntimeError('答题页面未启动，请查看 E 盘 logs/web.stderr.log')
record=ROOT/'logs/processes.json'
previous=json.loads(record.read_text(encoding='utf-8')) if record.exists() else {}
record.write_text(json.dumps({**previous,**processes},ensure_ascii=False,indent=2),encoding='utf-8')
if '--no-browser' not in sys.argv:webbrowser.open('http://127.0.0.1:8765')
print('READY http://127.0.0.1:8765',flush=True)
