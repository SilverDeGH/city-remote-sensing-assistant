from pathlib import Path
p=Path(__file__).resolve().parent/'index.html'
s=p.read_text(encoding='utf-8')
s=s.replace('<h2>参考答案</h2>','<h2 id="answerTitle">参考答案</h2>')
s=s.replace("output='';$('stats').classList.remove('error');", "output='';$('answerTitle').textContent='参考答案';$('stats').classList.remove('error');")
s=s.replace("output='';$('question').value='';", "output='';$('answerTitle').textContent='参考答案';$('question').value='';")
s=s.replace("else if(data.type==='done'){clearInterval(ticker);", "else if(data.type==='done'){clearInterval(ticker);$('answerTitle').textContent=data.verbatim?'文档原文（未改写）':'参考答案';")
s=s.replace('`检索 ${data.search_seconds} 秒 · 首字', "`${data.verbatim?'原文直出 · 未改写 · ':''}检索 ${data.search_seconds} 秒 · 首字")
s=s.replace('Ctrl + Enter 作答 · 难题可选深入推理（较慢） · 关键结论请核对原页','优先返回完整原文，不改写 · 未命中再生成 · Ctrl + Enter 作答')
p.write_text(s,encoding='utf-8')
print('Verbatim status added to UI.')
