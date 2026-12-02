"""Native live API mixed rendering, copy/export and persisted history."""
import os,json,time
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import MainWindow,create_application,QApplication,render_answer
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('composite-desktop-'+str(time.time_ns()))
state=status();assert state and state['warmed'] and not state['busy']
window=MainWindow(Store(folder),auto_start=False);window.timer.stop();window.apply_status(state)
suite=json.loads((ROOT/'benchmarks/suites/course-transfer-v1.json').read_text(encoding='utf-8'))['cases']
calc=next(c['question'] for c in suite if c['id']=='ndvi-offset-values')
q='请分别回答三个独立小问：（1）什么是绿视率？（2）'+calc+'（3）火星未知矿物的确切组成是什么？'
window.mode.setCurrentText('资料要点');window.kinds.button(3).setChecked(True)
window.question.setPlainText(q);window.ask();deadline=time.monotonic()+100
while window.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
assert window.answer_job is None and window.last_result.get('composite'),window.warning.text()
parts=window.last_result['answer_parts'];assert [p['method'] for p in parts]==['verbatim','calculation','unanswered']
assert window.answer_title.text()=='逐问答案'
assert parts[0]['body'] in window.answer.toPlainText()
assert 'NDVI = 0.2' in window.answer.toPlainText() and '尚未' in window.answer.toPlainText()
text=window.answer_raw;window.copy_answer();assert QApplication.clipboard().text()==text
target=folder/'mixed.txt'
with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(target),'纯文本 (*.txt)')):window.export_answer()
assert target.read_text(encoding='utf-8')==text
window.new_question();window.refresh_history();window.history.selectRow(0);window.load_selected_history()
assert window.answer_raw==text and window.last_result['answer_parts']==parts
assert parts[0]['body'] in window.answer.toPlainText()
window.resize(1440,940);window.show();app.processEvents();window.grab().save(str(ROOT/'benchmarks/desktop-composite.png'))
# Raw Markdown-like source content is displayed literally even in a mixed answer.
literal='  **原文**\n[S1]   a_b  '
render_answer(window.answer,'',{'composite':True,'answer_parts':[{'header':'原文\n','body':literal,'method':'verbatim'}]})
assert literal in window.answer.toPlainText(),repr(window.answer.toPlainText())
# Completed parts remain saveable when a user stops before later parts.
window.pending={'question':q,'kind':'综合题','mode':'资料要点'}
window.answer_raw=parts[0]['header']+parts[0]['body'];partial={**window.last_result,'answer_parts':parts[:1],'partial':True,'type':'progress'}
window.answer_event({'type':'part_done','part':parts[0],'partial_result':partial})
window.answer_event({'type':'cancelled'})
assert window.last_result['partial'] and window.answer_title.text()=='逐问答案 · 未完成'
assert window.current_record is not None
window.store.save_settings(stop_on_close=False);window.close();deadline=time.monotonic()+5
while not window.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert window.final_close
report={'native_real_api':True,'literal_whitespace_markdown_preserved':True,'mixed_copy_export_history':True,'partial_history_on_cancel':True,'seconds':partial['total_seconds'],'store':str(folder)}
(ROOT/'benchmarks/composite-desktop-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
