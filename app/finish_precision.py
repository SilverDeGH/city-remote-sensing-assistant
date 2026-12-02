from pathlib import Path
import ast
root=Path(__file__).resolve().parent.parent
p=root/'app/launcher.py'
p.write_text(p.read_text(encoding='utf-8').replace("'OLLAMA_CONTEXT_LENGTH':'4096'","'OLLAMA_CONTEXT_LENGTH':'6144'"),encoding='utf-8')
p=root/'app/index.html'
s=p.read_text(encoding='utf-8')
s=s.replace("output='';$('answer').className", "output='';$('stats').classList.remove('error');$('answer').className")
s=s.replace("秒${data.truncated?", "秒${data.warnings?.length?' · '+data.warnings.join(' '):''}${data.truncated?")
p.write_text(s,encoding='utf-8')
for p in (root/'app').glob('*.py'):ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('Precision settings updated; Python syntax valid.')
