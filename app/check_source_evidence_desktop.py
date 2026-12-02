"""Native view, copy, export and history for raw course evidence and mixed routing."""
import os,json,time
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import MainWindow,create_application,QApplication,render_answer
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('source-desktop-'+str(time.time_ns()))
state=status();assert state and state['warmed'] and not state['busy']
w=MainWindow(Store(folder),auto_start=False);w.timer.stop();w.apply_status(state);w.mode.setCurrentText('资料要点')
q='解释图像配准的基本概念。'
records=[]
for mixed in [False,True]:
    question='请分别回答两个独立小问：（1）什么是绿视率？（2）'+q if mixed else q
    w.question.setPlainText(question);w.ask();deadline=time.monotonic()+80
    while w.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    assert w.answer_job is None and w.last_result,w.warning.text()
    result=w.last_result;source_result=result['answer_parts'][1]['local_result'] if mixed else result
    assert source_result['source_evidence'] and source_result['selected_facts']
    assert w.answer_title.text()==('逐问答案' if mixed else '课程原文摘录 · 未改写')
    for fact in source_result['selected_facts']:assert fact['text'] in w.answer_raw and fact['text'] in w.answer.toPlainText()
    raw=w.answer_raw;w.copy_answer();assert QApplication.clipboard().text()==raw
    target=folder/('mixed.txt' if mixed else 'source.txt')
    with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(target),'纯文本 (*.txt)')):w.export_answer()
    assert target.read_text(encoding='utf-8')==raw
    w.new_question();w.refresh_history();w.history.selectRow(0);w.load_selected_history()
    assert w.answer_raw==raw and w.last_result==result
    for fact in source_result['selected_facts']:assert fact['text'] in w.answer.toPlainText()
    records.append({'mixed':mixed,'seconds':result['total_seconds'],'selected_facts':len(source_result['selected_facts'])})
    if not mixed:
        w.resize(1440,940);w.show();app.processEvents();w.answer.verticalScrollBar().setValue(0);w.grab().save(str(ROOT/'benchmarks/desktop-source-evidence.png'))
literal='**原文**\n  [S7] 不解析为格式。'
render_answer(w.answer,literal,{'source_evidence':True});assert w.answer.toPlainText()==literal
w.store.save_settings(stop_on_close=False);w.close();deadline=time.monotonic()+5
while not w.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert w.final_close
report={'native_real_api':True,'original_text_visible_without_markdown':True,'mixed_labels_and_provenance':True,'copy_export_history':True,'records':records,'isolated_store':str(folder)}
(ROOT/'benchmarks/source-evidence-desktop-v2-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
