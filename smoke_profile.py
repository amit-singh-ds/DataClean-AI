# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Optional end-to-end test: python -m pip install playwright; playwright install chromium."""
import os
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from app import app

server=make_server('127.0.0.1',0,app)
thread=threading.Thread(target=server.serve_forever,daemon=True)
thread.start()
try:
    with sync_playwright() as p:
        binary=os.environ.get('CHROMIUM_PATH')
        browser=p.chromium.launch(executable_path=binary or None,args=['--no-sandbox'] if binary else [])
        page=browser.new_page(viewport={'width':1360,'height':970})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}')
        page.wait_for_selector('#profileTable tbody tr')
        assert page.locator('#profileTable tbody tr').count()==5
        page.click('#profileRaw')
        assert page.locator('#profileRaw').get_attribute('aria-pressed')=='true'
        assert page.locator('#profileTable tbody tr').first.locator('td').nth(1).inner_text()=='12'
        page.click('#profileCleaned')
        assert page.locator('#profileTable tbody tr').first.locator('td').nth(1).inner_text()=='10'
        page.locator('#profileTable button').nth(2).click()
        assert page.locator('#profileField').inner_text()=='City'
        assert page.locator('#profileAdvice').get_by_text('Review missing values',exact=True).count()==1
        page.locator('#profileTable button').nth(4).click()
        assert page.locator('#profileAdvice').get_by_text('Review numeric gaps',exact=True).count()==1
        page.click('#profileAdvice button')
        assert page.locator('#field').inner_text()=='Amount'
        page.select_option('#method','median')
        page.wait_for_selector('#findings:text("1 filled")')
        assert page.locator('#profileTable tbody tr').nth(4).locator('td').nth(2).inner_text()=='0'
        page.click('#undo')
        page.wait_for_selector('#findings:text("0 filled")')
        assert page.locator('#profileTable tbody tr').nth(4).locator('td').nth(2).inner_text()=='1'
        page.locator('#profiling').evaluate("el=>el.scrollIntoView({behavior:'instant'})")
        page.screenshot(path='docs/data-profiling.png')
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.click('#profileRaw')
        assert page.locator('#profileRaw').get_attribute('aria-pressed')=='true'
        assert not errors, errors
        browser.close()
finally:
    server.shutdown()
    thread.join()
