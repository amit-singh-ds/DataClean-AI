# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Optional browser smoke test for retained-cell review and audit export."""
import csv
import os
import threading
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
        page.wait_for_selector('#reviewCount:text-is("4")')
        page.click('#mlDemo')
        page.wait_for_selector('#anomalies b:text-is("8400")')
        page.click('#smart')
        page.wait_for_selector('#metrics b:text-is("100")')
        assert page.locator('#reviewCount').inner_text()=='1'
        assert page.locator('#filledCount').inner_text()=='1'
        assert page.locator('#blankCount').inner_text()=='0'
        page.click('#reviewRows')
        page.wait_for_selector('#caption:text("1 matching rows")')
        assert page.locator('#table .filled-tag').count()==1
        assert page.locator('#table .filled-cell').inner_text().startswith('1069')
        assert page.locator('#table tr').nth(1).locator('td').nth(1).inner_text()=='12'
        with page.expect_download() as download:
            page.click('[data-kind=review]')
        with download.value.path().open(encoding='utf-8-sig',newline='') as handle:
            records=list(csv.reader(handle))
        assert records[1]==['12','12','3','Amount','filled_unverified','median','1069']
        page.locator('#preview').evaluate("el=>el.scrollIntoView({behavior:'instant'})")
        page.wait_for_timeout(400)
        page.mouse.move(10,10)
        page.select_option('#measure','2')
        page.wait_for_selector('#measureReport:not([hidden])')
        page.click('#reviewRows')
        page.wait_for_selector('#caption:text("1 matching rows")')
        prior=page.locator('#measureTotal').inner_text()
        page.once('dialog',lambda d:d.accept())
        page.click('#table .confirm-cell')
        page.wait_for_selector('#confirmedCount:text-is("1")')
        page.wait_for_selector('#caption:text("0 of 0 matching rows")')
        assert float(page.locator('#measureTotal').inner_text())==float(prior)+1069
        assert page.locator('#reviewCount').inner_text()=='0'
        with page.expect_download() as download:
            page.click('[data-kind=cleared]')
        with download.value.path().open(encoding='utf-8-sig',newline='') as handle:
            assert len(list(csv.reader(handle)))==41
        page.select_option('#rowFilter','filled')
        page.click('#applyPreview')
        page.wait_for_selector('#table .checked-tag')
        page.locator('#preview').evaluate("el=>el.scrollIntoView({behavior:'instant'})")
        page.wait_for_timeout(300)
        page.screenshot(path='docs/source-checks.png')
        page.click('#table .confirm-cell')
        page.wait_for_selector('#confirmedCount:text-is("0")')
        page.wait_for_selector('#table .filled-tag:text-is("Filled")')
        assert page.locator('#measureTotal').inner_text()==prior
        page.click('#reviewRows')
        page.wait_for_selector('#caption:text("1 matching rows")')
        page.click('#raw')
        page.wait_for_selector('#raw.active')
        assert page.locator('#table .filled-tag').count()==0
        assert page.locator('#table .empty').count()==1
        page.click('#undo')
        page.wait_for_selector('#measurePrompt:not([hidden])')
        page.click('#undo')
        page.wait_for_selector('#blankCount:text-is("1")')
        assert page.locator('#filledCount').inner_text()=='0'
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        browser.close()
finally:
    server.shutdown()
    thread.join()
