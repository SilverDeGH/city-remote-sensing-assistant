"""Record reproducible evidence, observed gains and open coverage limits for release 1.2."""
import json,statistics,hashlib,time
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/'benchmarks'/name).read_text(encoding='utf-8'))

def main():
    full=read('course-suite-teacher3-evidence.json')
    patch=read('course-suite-teacher31-support.json')
    runs=[full,patch];audited=0
    for run in runs:
        for row in run['results']:
            done=row['done']
            if not done.get('evidence_selection'):continue
            version=ROOT/'teacher/versions'/(done['teacher_bank_sha256']+'.json')
            raw=version.read_bytes();assert hashlib.sha256(raw).hexdigest()==done['teacher_bank_sha256']
            cards={c['id']:c for c in json.loads(raw)['cards']}
            public_cards=done['teacher_cards']
            for fact in done['selected_facts']:
                assert fact['text'] in cards[fact['card_id']]['lesson']
                assert fact['sha256']==hashlib.sha256(fact['text'].encode()).hexdigest()
                assert public_cards[int(fact['label'][1:])-1]['id']==fact['card_id']
                assert fact['text'] in row['answer']
                audited+=1
    latest={r['id']:r for r in full['results']}
    for row in patch['results']:latest[row['id']]=row
    speed=round(statistics.median(r['wall_seconds'] for r in full['results']),2)
    api=read('evidence-mode-check.json');desktop=read('evidence-desktop-check.json');cold=read('desktop-check.json');math=read('evidence-text-check.json')
    result={'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'goal_status':'active','token_budget':None,'version':'desktop-1.2','teacher':summary(),'current_default':'urban-rs-fast:latest','weight_finetuning':False,'all_accuracy_requirements_passed':False,'evidence_mode':{'full_development_cases':len(full['results']),'median_seconds':speed,'latest_targeted_cases':len(patch['results']),'audited_fact_occurrences':audited,'fact_text_hash_and_teacher_label_integrity':True,'coverage_verified':False,'source_factual_correctness_independently_graded':False,'api':api,'native_ui':desktop},'latest_cold_start_and_shutdown':cold,'formula_context_check':math,'production_changes':['明确ST产品才给缩放程序提示','模型上下文不展示明显损坏的数学字形公式，源文件和原文直出不变','新增资料要点可选方式，生成只选择编号，正文来自已有教师语句','补回选中事实的必要对象说明和部分独立验证要点；不声称完整覆盖所有小问'],'candidate_9b_q3ks':{'all_gpu':True,'generation_tokens_per_second':37,'not_selected':True,'reason':'速度改善，事实与引用仍未充分改善','provenance':'downloads/qwen35-9b-q3ks-provenance.json'},'open_items':['标准生成仍会给出错误原理、条件和引用','资料要点仍可能漏选或选择不够切题的语句','教师资料需要扩大章节覆盖和逐条独立核查','最终冻结题集和课程口径的独立验收尚未完成'],'temporary_files':'Verified download chunks preserved: automatic approval policy rejected recursive deletion.'}
    (ROOT/'teacher/第三阶段验收记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    dashboard=ROOT/'teacher/验收看板.json'
    old=json.loads(dashboard.read_text(encoding='utf-8'))
    old.update({'updated':result['updated'],'teacher':result['teacher'],'stage3':'第三阶段验收记录.json','desktop_version':'1.2','evidence_mode_median_seconds':speed,'evidence_fact_occurrences_audited':audited,'evidence_question_coverage_verified':False,'all_accuracy_requirements_passed':False,'release_blockers':result['open_items'],'candidate_9b_q3ks':result['candidate_9b_q3ks']})
    dashboard.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf-8')
    text=f'''# 桌面版1.2：资料要点与证据处理

系统仍在长期目标中，尚未通过最终准确性验收。默认仍为原Qwen3-4B-Instruct模型，未将候选或提示强化冒充权重训练。

## 已交付的变化

在作答方式选择“资料要点”，模型只选择已有教师事实编号，由程序展示原语句及[T编号]，不让模型另写事实或引用编号。对部分指代语句补回对象定义，对涉及方法/精度的题目补回已有独立验证语句。正文、语句哈希、教师库版本及来源随历史保存。教师整理不是课件原文，也不是官方标准答案；此模式可能漏选或选到不够切题的要点，不等于完整题目已正确作答。

完整课程答案和定义命中仍优先原文直出，数值计算在其适用范围内仍用程序核算；不因新增模式改写原文。没有匹配教师主题时提示查课件或使用标准参考，不捏造事实。原生界面、复制导出、历史及教师来源恢复已经过真实接口与桌面检查。已打开的旧窗口需正常关闭后重新打开，才会显示新增选项。

修复教师上下文的产品适用范围问题：只有明确Landsat C2 L2 ST_B10才提供具体DN温度算术提示；仅讨论是否能套公式、未知或否定产品时不给本题数值。普通公式抽取会尽量保留完整句子；明显丢失结构的数学字形公式不送模型猜补，提示核对PDF原页。课程库、右侧完整抽取原文和直接引用保持不变。

## 实测与边界

- 14道章节开发题在资料要点方式下全部接口完成，时间中位数{speed}秒。这是完成时间，不是考试正确率。它们已用于开发，不能再称独立盲测。
- 对完整运行和3道定向复测，共核验{audited}个事实出现位置：文字是对应版本教师讲解中的原语句，哈希一致，T编号正确对应教师卡。这不证明教师语句已由独立专家确认，也不证明覆盖全部小问。
- 最新原生桌面检查资料要点约{desktop['answer_seconds']}秒；原文直出检查约{api['verbatim_seconds']}秒。
- 完整冷启动、模型预热、原文复制导出、PDF原页345、历史收藏和关闭释放服务均通过；普通生成比较题约{cold['generation_seconds']}秒，停止深入推理约{cold['cancellation_seconds']}秒。启动测试后已恢复默认后台。
- 更小的Qwen3.5-9B Q3_K_S已校验SHA256并能全部放入6GB显卡，约37 tokens/s，几道题预热后约10–15秒；仍出现事实、反演条件和引用错误，未选为默认。
- 精简提示与同模型二次校订未显示稳定准确性收益，未接入默认作答流程。

## 仍需改进

标准生成仍有错误；资料要点虽限制了新增事实，仍可能漏选、误选或缺少针对题设的明确结论。分类题和作物题曾漏掉独立验证，已补充选题和现有验证要点，保留修复前后记录。未知温度产品题的要点仍不足以完整列出全部所需元数据。不能用接口全部返回、原句核验或一个修复样例证明研究生结课题全面通过。

当前26个教师主题、26道异题示例、41处课程页关联、5项已获取并核查的外部资料。未执行权重微调。后续仍须扩大课程覆盖、独立核查教师数据、修正生成错误和完成冻结题验收。

## 复现

运行环境统一使用 `E:\\城市遥感助手\\runtime\\venv\\Scripts\\python.exe`。检查脚本位于app目录：`check_evidence_mode.py`、`check_evidence_desktop.py`、`check_evidence_text.py`、`check_teacher.py`、`check_teacher2.py`、`check_teacher_api.py`。完整冷启动与退出检查为`check_desktop.py`，它会停止并重启本项目后台，运行前应确认没有用户正在作答。

原始输出在benchmarks目录；`course-suite-teacher3-evidence.json`为14题完整记录，`course-suite-teacher31-support.json`为3题定向复测。审查不覆盖原始回答。模型文件来源与SHA256在downloads中的provenance文件，比较结论在teacher中的模型比较记录。

自动审批因策略拦截阻止删除已校验的下载分块，临时文件保留，不影响运行。
'''
    (ROOT/'teacher/第三阶段使用与实测.md').write_text(text,encoding='utf-8')
    print(json.dumps({'goal_status':'active','development_cases':len(full['results']),'median_seconds':speed,'fact_occurrences_audited':audited,'all_accuracy_requirements_passed':False},ensure_ascii=False))

if __name__=='__main__':main()
