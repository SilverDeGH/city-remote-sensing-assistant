"""Service lifecycle for this installation only. Never terminates unrelated applications."""
from pathlib import Path
import os,sys,json,time,subprocess,ctypes,requests,shutil
ROOT=Path(__file__).resolve().parent.parent
API='http://127.0.0.1:8765'
OLLAMA='http://127.0.0.1:11439' if (ROOT/'runtime/ollama/ollama.exe').exists() else 'http://127.0.0.1:11434'

def environment():
    env=os.environ.copy()
    folders={'TEMP':'temp','TMP':'temp','UV_CACHE_DIR':'cache/uv','HF_HOME':'cache/huggingface','USERPROFILE':'runtime/profile','LOCALAPPDATA':'cache/local','APPDATA':'cache/roaming','XDG_CACHE_HOME':'cache/desktop','PYTHONPYCACHEPREFIX':'cache/pycache'}
    for name,relative in folders.items():
        folder=ROOT/relative;folder.mkdir(parents=True,exist_ok=True);env[name]=str(folder)
    env.update({'PYTHONUTF8':'1','QT_API':'pyside6','OLLAMA_HOST':OLLAMA.removeprefix('http://')})
    if (ROOT/'runtime/ollama/ollama.exe').exists():env['OLLAMA_MODELS']=str(ROOT/'models/ollama')
    return env

def session():
    s=requests.Session();s.trust_env=False;return s

def status():
    try:
        r=session().get(API+'/api/status',timeout=2);r.raise_for_status();return r.json()
    except Exception:return None

def start():
    python=str(ROOT/'.venv/Scripts/python.exe' if (ROOT/'.venv/Scripts/python.exe').exists() else sys.executable)
    p=subprocess.run([python,str(ROOT/'app/launcher.py'),'--no-browser'],cwd=ROOT/'app',env=environment(),capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW,timeout=100)
    if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-1800:])
    if not status():raise RuntimeError('本地服务没有就绪，请查看 logs 目录。')

def process_path(pid):
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];kernel.OpenProcess.restype=ctypes.c_void_p
    kernel.QueryFullProcessImageNameW.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_uint32)]
    kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=kernel.OpenProcess(0x1000,False,int(pid))
    if not handle:return None
    try:
        buffer=ctypes.create_unicode_buffer(32768);size=ctypes.c_uint32(len(buffer))
        return buffer.value if kernel.QueryFullProcessImageNameW(handle,0,buffer,ctypes.byref(size)) else None
    finally:kernel.CloseHandle(handle)

def terminate_recorded(name):
    record=ROOT/'logs/processes.json'
    if not record.exists():return
    entry=json.loads(record.read_text(encoding='utf-8')).get(name)
    if not entry:return
    actual=process_path(entry['pid'])
    if not actual:return
    real=Path(actual).resolve();expected=Path(entry['executable']).resolve()
    if real!=expected or not real.is_relative_to(ROOT.resolve()):raise RuntimeError('进程归属校验失败，已保留该进程。')
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];kernel.OpenProcess.restype=ctypes.c_void_p
    kernel.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint32];kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=kernel.OpenProcess(1,False,int(entry['pid']))
    if handle:
        try:
            if not kernel.TerminateProcess(handle,0):raise RuntimeError('未能停止本项目服务。')
        finally:kernel.CloseHandle(handle)

def stop(all_services=True):
    s=session()
    try:s.post(API+'/api/cancel',timeout=2)
    except Exception:pass
    if all_services:
        try:
            loaded=s.get(OLLAMA+'/api/ps',timeout=2).json().get('models',[])
            for model in loaded:s.post(OLLAMA+'/api/generate',json={'model':model['name'],'keep_alive':0},timeout=8)
        except Exception:pass
    terminate_recorded('web')
    if all_services:terminate_recorded('ollama')
    for _ in range(30):
        if status() is None:break
        time.sleep(.1)

def restart_web():
    stop(all_services=False)
    start()
