from pathlib import Path
import json,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1024},device_scale_factor=1)
    page.on('pageerror',lambda e:errors.append(str(e)))
    response=page.goto('http://127.0.0.1:8765',wait_until='networkidle')
    assert response.status==200
    page.locator('[data-kind="名词解释"]').click()
    page.locator('#question').fill('什么是城市绿视率？')
    page.locator('#searchBtn').click()
    page.locator('.source').first.wait_for(timeout=30000)
    assert page.locator('.source').count()==4
    page.locator('[data-preview]').first.click()
    page.wait_for_function('document.getElementById("previewImage").complete && document.getElementById("previewImage").naturalWidth > 0')
    page.screenshot(path=str(ROOT/'benchmarks/page-preview.png'))
    page.locator('#closePreview').click()
    page.screenshot(path=str(ROOT/'benchmarks/assistant-ui.png'),full_page=True)
    assert not errors,errors
    result={'http_status':response.status,'search_sources':page.locator('.source').count(),'preview_loaded':True,'page_errors':errors}
    (ROOT/'benchmarks/ui-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
    browser.close()
