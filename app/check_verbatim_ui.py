from pathlib import Path
import json,requests
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent
expected=json.loads((root/'benchmarks/verbatim-check.json').read_text(encoding='utf-8'))['real_definition_matches'][0]['answer']
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1024},permissions=['clipboard-read','clipboard-write'])
    page=context.new_page()
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765',wait_until='networkidle')
    page.locator('[data-kind="名词解释"]').click()
    page.locator('#mode').select_option(label='深入推理')
    page.locator('#length').select_option(label='精简')
    page.locator('#question').fill('解释城市绿视率。')
    page.locator('#answerBtn').click()
    page.wait_for_function('!document.getElementById("answerBtn").disabled',timeout=30000)
    answer=page.locator('#answer').text_content()
    assert answer==expected,(answer,expected)
    assert page.locator('#answerTitle').inner_text()=='文档原文（未改写）'
    assert '原文直出' in page.locator('#stats').inner_text()
    assert page.locator('.source').count()==1
    assert '345' in page.locator('.source').inner_text()
    page.locator('#copyBtn').click()
    page.wait_for_function('document.getElementById("copyBtn").textContent==="已复制"')
    copied=page.evaluate('navigator.clipboard.readText()')
    assert copied.replace('\r\n','\n')==expected
    page.screenshot(path=str(root/'benchmarks/verbatim-ui.png'),full_page=True)
    page.locator('[data-preview]').first.click()
    page.wait_for_function('document.getElementById("previewImage").complete && document.getElementById("previewImage").naturalWidth > 0')
    page.locator('#closePreview').click()
    page.locator('#clearBtn').click()
    assert page.locator('#answerTitle').inner_text()=='参考答案'
    assert not errors,errors
    result={'verbatim_text_unchanged':True,'copy_unchanged':True,'source_page':345,'preview_loaded':True,'deep_and_concise_do_not_rewrite':True,'page_errors':errors}
    (root/'benchmarks/verbatim-ui-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
    browser.close()

s=requests.Session();s.trust_env=False
text='';done=None
with s.post('http://127.0.0.1:8765/api/answer',json={'question':'比较绿视率与绿地覆盖率的差异。','kind':'简答题','length':'精简'},stream=True,timeout=120) as response:
    response.raise_for_status()
    for line in response.iter_lines():
        if not line:continue
        e=json.loads(line)
        if e['type']=='token':text+=e['text']
        elif e['type']=='done':done=e
        elif e['type']=='error':raise RuntimeError(e)
assert done and not done.get('verbatim') and text and done['tokens']>0,(done,text)
print(json.dumps({'fallback_generation_works':True,'done':done},ensure_ascii=False))
