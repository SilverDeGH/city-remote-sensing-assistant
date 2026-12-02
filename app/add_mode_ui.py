from pathlib import Path
p=Path(__file__).resolve().parent/'index.html'
s=p.read_text(encoding='utf-8')
s=s.replace('<select id="length"', '<select id="mode" aria-label="作答模式"><option>标准参考</option><option>深入推理</option></select><select id="length"')
s=s.replace("JSON.stringify({question,kind,length:$('length').value})", "JSON.stringify({question,kind,length:$('length').value,mode:$('mode').value})")
s=s.replace('Ctrl + Enter 作答 · 独立题目分别检索 · 引用页码可打开原课件核对','Ctrl + Enter 作答 · 难题可选深入推理（较慢） · 关键结论请核对原页')
p.write_text(s,encoding='utf-8')
print('Reasoning mode added.')
