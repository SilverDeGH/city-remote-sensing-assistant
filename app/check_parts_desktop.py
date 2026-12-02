"""Native multi-question view and history using real API, isolated from user drafts."""
import os,json,time
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import MainWindow,create_application,QApplication,result_title
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('parts-desktop-'+str(time.time_ns()))
state=status();assert state and state['warmed'] and not state['busy']
window=MainWindow(Store(folder),auto_start=False);window.timer.stop();window.apply_status(state)
window.mode.setCurrentText('资料要点');window.kinds.button(3).setChecked(True)
suite=json.loads((ROOT/'benchmarks/suites/course-concepts-v1.json').read_text(encoding='utf-8'))
q=next(c['question'] for c in suite['cases'] if c['id']=='four-topic-short-questions')
questions=[q,'请分别回答两个独立小问：（1）解释NDBI的通常定义。（2）火星未知矿物的确切组成是什么？']
records=[]
for i,question in enumerate(questions):
    window.question.setPlainText(question);window.ask();deadline=time.monotonic()+60
    while window.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    assert window.answer_job is None and window.last_result.get('evidence_parts'),window.warning.text()
    assert window.answer_title.text()=='教师资料要点 · 逐问整理'
    assert bool(window.last_result['parts_have_selected_facts'])==(i==0)
    if i==0:
        assert len(window.last_result['teacher_cards'])==4
        for phrase in ['不能直接计算','非零偏移','DSM−DTM','空气温度']:assert phrase in window.answer_raw
        window.resize(1440,940);window.show();app.processEvents();window.grab().save(str(ROOT/'benchmarks/desktop-question-parts.png'))
    else:assert '有小问未找到' in window.warning.text() and '尚未完成作答' in window.answer_raw
    text=window.answer_raw;parts=window.last_result['evidence_parts']
    window.copy_answer();assert QApplication.clipboard().text()==text
    target=folder/f'parts-{i}.txt'
    with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(target),'纯文本 (*.txt)')):window.export_answer()
    assert target.read_text(encoding='utf-8')==text
    window.new_question();window.refresh_history();window.history.selectRow(0);window.load_selected_history()
    assert window.answer_raw==text and window.last_result['evidence_parts']==parts
    assert window.answer_title.text()=='教师资料要点 · 逐问整理'
    assert window.teacher_view.toPlainText()
    records.append({'parts':len(parts),'seconds':window.last_result['total_seconds'],'all_have_facts':window.last_result['parts_have_selected_facts'],'copy_export_history':True})
assert result_title({'verbatim':True})=='文档原文 · 未改写'
assert result_title({'calculation_checked':True})=='程序核算结果'
assert result_title({'evidence_selection':True})=='教师资料要点'
window.store.save_settings(stop_on_close=False);window.close();deadline=time.monotonic()+5
while not window.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert window.final_close
report={'native_real_api':True,'question_sections_visible':True,'unanswered_warning_visible':True,'per_part_metadata_restored':True,'records':records,'store':str(folder)}
(ROOT/'benchmarks/question-parts-desktop-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
