"""Check current teacher/task changes through real native widgets without closing user windows."""
import os,json,time,hashlib
os.environ['QT_QPA_PLATFORM']='offscreen'
from core import ROOT
from desktop_app import create_application,MainWindow
from desktop_store import Store
from desktop_services import status
from fusion_api_eval import CASES

app=create_application();folder=ROOT/'temp'/('fusion-ui-'+str(time.time_ns()))
store=Store(folder);store.save_settings(stop_on_close=False)
state=status();assert state and state['warmed'] and not state['busy']
w=MainWindow(store,auto_start=False);w.timer.stop();w.apply_status(state)
w.mode.setCurrentText('资料要点');records=[]
for id,kind,question in CASES[:2]:
    w.kinds.button(2 if kind=='简答题' else 3).setChecked(True)
    w.question.setPlainText(question);w.ask();deadline=time.monotonic()+70
    while w.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    assert w.answer_job is None and w.last_result,w.warning.text()
    result=w.last_result;raw=w.answer_raw
    assert result['evidence_selection'] and not result['question_coverage_verified']
    assert result['teacher_version']=='2026.11.13-teacher-3.13'
    for fact in result['selected_facts']:
        assert fact['text'] in raw and hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
    assert '独立指不把该真值' in raw and '验证真值应与预测的目标日期' in raw
    if id=='change-heldout':assert '稳定区与突变区分别报告' in raw
    w.new_question();w.refresh_history();w.history.selectRow(0);w.load_selected_history()
    assert w.answer_raw==raw and w.last_result==result
    if id=='change-heldout':
        w.resize(1440,940);w.show();app.processEvents();w.grab().save(str(ROOT/'benchmarks/desktop-fusion-stage13.png'))
    records.append({'id':id,'seconds':result['total_seconds'],'selected_facts':len(result['selected_facts']),'answer':raw})
w.close();deadline=time.monotonic()+6
while not w.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
assert w.final_close and status()
out={'records':records,'native_display_and_history':True,'exact_teacher_fact_hashes':True,
     'existing_user_windows_preserved':True,'service_stop_disabled_for_test_store':True,
     'independent_exam_accuracy':None,'scope':'Targeted native-widget check, not a complete lifecycle or factual exam.'}
(ROOT/'benchmarks/fusion-native-stage13-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False))
