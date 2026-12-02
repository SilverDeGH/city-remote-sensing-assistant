from pathlib import Path
import json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1024},permissions=['clipboard-read','clipboard-write'])
    page=context.new_page()
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765',wait_until='networkidle')
    page.locator('[data-kind="填空题"]').click()
    page.locator('#question').fill('某像元近红外反射率为0.6，红光反射率为0.2，其NDVI为多少？请写出计算式。')
    page.locator('#answerBtn').click()
    page.wait_for_function('!document.getElementById("answerBtn").disabled',timeout=120000)
    answer=page.locator('#answer').inner_text()
    assert '0.5' in answer,answer
    assert '秒' in page.locator('#stats').inner_text()
    page.locator('#copyBtn').click()
    page.wait_for_function('document.getElementById("copyBtn").textContent==="已复制"')
    clipboard=page.evaluate('navigator.clipboard.readText()')
    assert clipboard.replace('\r\n','\n').strip()==answer.replace('\r\n','\n').strip(),repr((clipboard,answer))
    page.screenshot(path=str(root/'benchmarks/final-answer-ui.png'),full_page=True)
    assert not errors,errors
    result={'answer':answer,'stats':page.locator('#stats').inner_text(),'copy_matches':True,'page_errors':errors}
    (root/'benchmarks/generation-ui-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
    browser.close()
