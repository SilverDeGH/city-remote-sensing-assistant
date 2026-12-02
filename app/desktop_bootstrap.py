"""Windowless entrypoint with project-local logs and environment paths."""
from pathlib import Path
import os,sys,runpy,traceback,ctypes
root=Path(__file__).resolve().parent.parent
(root/'logs').mkdir(exist_ok=True)
sys.stdout=(root/'logs/desktop.stdout.log').open('a',encoding='utf-8',buffering=1)
sys.stderr=(root/'logs/desktop.stderr.log').open('a',encoding='utf-8',buffering=1)
sys.path.insert(0,str(root/'app'))
try:
    from desktop_services import environment
    os.environ.update(environment())
    runpy.run_path(str(root/'app/desktop_app.py'),run_name='__main__')
except SystemExit:raise
except Exception:
    text=traceback.format_exc();sys.stderr.write(text)
    ctypes.windll.user32.MessageBoxW(None,'应用启动未完成。详细原因已保存到 E 盘项目 logs/desktop.stderr.log。','城市遥感助手',0x10)
