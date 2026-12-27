# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
from playwright.sync_api import sync_playwright
from app import app,make_server,read_table
import threading
import os
server=make_server('127.0.0.1',0,app)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(headless=True, executable_path=os.environ.get("CHROMIUM_PATH") or None, args=["--no-sandbox"] if os.environ.get("CHROMIUM_PATH") else [])
 page=b.new_page(viewport={'width':1360,'height':970})
 page.set_default_timeout(5000)
 errors=[]
 page.on('pageerror',lambda e: errors.append(e))
 page.goto('http://127.0.0.1:'+str(server.server_port))
 page.wait_for_selector('#metrics b')
 from pathlib import Path
 Path("docs").mkdir(exist_ok=True)
 page.wait_for_timeout(950)
 page.screenshot(path='docs/dashboard.png')
 page.click('#theme')
 assert page.locator('body.light').count()==1
 page.click('#pre')
 assert not page.locator('.track div').first.is_visible()
 page.click('#pre')
 page.set_viewport_size({'width':390, 'height':844})
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.set_viewport_size({'width':1360, 'height':970})
 page.click('#theme')
 for ext in ['csv','xlsx']:
  with page.expect_response('**/process') as res: page.set_input_files('#file','samples/orders.'+ext)
  assert res.value.ok
  page.click('#raw')
  assert page.locator('#table tr').count()==13
  page.click('#cleaned')
  assert page.locator('#table tr').count()==11
 page.select_option('#mode','fill')
 page.wait_for_selector('#metrics b:text-is("100")')
 for kind in ['pdf','csv','xlsx']:
  with page.expect_download() as dl: page.click('[data-kind='+kind+']')
  path=dl.value.path()
  if kind=='pdf': dl.value.save_as('sample-report.pdf')
  else:
   rows=read_table(path.read_bytes(),'data.'+kind)[1]
   assert len(rows)==10 and rows[2][2]=='Unknown'
 # Reuse the saved fill rule, undo it, and reject a mismatched schema.
 with page.expect_download() as dl: page.click('[data-kind=recipe]')
 recipe = dl.value.path().read_bytes()
 page.click('#reset')
 page.wait_for_selector('#metrics b:text-is("92")')
 page.set_input_files('#recipeFile', {'name':'recipe.json','mimeType':'application/json','buffer':recipe})
 page.wait_for_selector('#status:text("Recipe applied")')
 assert page.locator('#mode').input_value()=='fill'
 assert page.locator('#metrics b').first.inner_text()=='100'
 page.click('#undo')
 page.wait_for_selector('#metrics b:text-is("92")')
 page.set_input_files('#recipeFile', {'name':'broken.json','mimeType':'application/json','buffer':b'{}'})
 page.wait_for_selector('#status:text("Invalid cleaning recipe")')
 assert page.locator('#metrics b').first.inner_text()=='92'
 assert page.locator('[data-kind=csv]').is_enabled()
 page.select_option('#mode','drop')
 page.wait_for_selector('#metrics b:text-is("6")')
 page.click('#reset')
 page.wait_for_selector('#metrics b:text-is("92")')
 page.select_option('#measure','4')
 page.select_option('#mode','fill')
 page.wait_for_selector('#metrics b:text-is("98")')
 page.set_input_files('#file','samples/audit.csv')
 page.wait_for_selector('#summary:text("5 flags")')
 page.locator('#columns button').nth(2).click()
 page.select_option('#method','median')
 page.wait_for_selector('#findings:text("1 filled")')
 page.click('#undo')
 page.wait_for_selector('#findings:text("0 filled")')
 page.click('#redo')
 page.wait_for_selector('#findings:text("1 filled")')
 page.locator('#columns button').nth(5).click()
 page.select_option('#check','dmy')
 page.wait_for_selector('#summary:text("4 flags")')
 page.locator('#columns button').nth(1).click()
 page.select_option('#method','mode')
 page.wait_for_selector('#summary:text("3 custom rules")')
 page.locator('#columns button').nth(2).click()
 page.click('a[href="#audit"]')
 page.wait_for_timeout(550)
 page.locator('#audit').evaluate("el=>el.scrollIntoView({behavior:'instant'})")
 page.wait_for_timeout(800)
 page.screenshot(path='docs/column-studio.png')
 with page.expect_download() as dl: page.click('[data-kind=csv]')
 rows=read_table(dl.value.path().read_bytes(),'audit.csv')[1]
 assert rows[3][2]=='130' and rows[2][5]=='2026-01-15' and rows[2][1]=='Pune'
 with page.expect_download() as dl: page.click('[data-kind=pdf]')
 dl.value.save_as('sample-report.pdf')
 page.click('a[href="#insights"]')
 page.click('#mlDemo')
 page.wait_for_selector('#anomalies b:text-is("8400")')
 page.locator('#insights').evaluate("el=>el.scrollIntoView({behavior:'instant'})")
 page.wait_for_timeout(800)
 page.screenshot(path='docs/ml-insights.png')
 assert page.locator('#pairs .pair').count()==2
 page.click('#smart')
 page.wait_for_selector('#metrics b:text-is("100")')
 with page.expect_download() as dl: page.click('[data-kind=csv]')
 rows=read_table(dl.value.path().read_bytes(),'insights.csv')[1]
 assert rows[11][2] and rows[31][2]=='8400'
 with page.expect_download() as dl: page.click('[data-kind=pdf]')
 dl.value.save_as('sample-report.pdf')
 page.click('#undo')
 page.wait_for_selector('#smart:enabled')
 page.select_option('#focus','1')
 page.wait_for_selector('#samples:text("40 observed")')
 # Full dataset paging, Unicode search, missing/duplicate/format review.
 records=('ID,City,Amount\n'+''.join(f'{i:03},Pune,{i}\n' for i in range(1,111))+'111,Mumbai,\n112,पुणे,900\n113,Pune,oops\n').encode()
 page.set_input_files('#file',{'name':'monthly.csv','mimeType':'text/csv','buffer':records})
 page.wait_for_selector('#caption:text("113 total")')
 page.click('#nextPage')
 page.wait_for_selector('#pageLabel:text("Page 2 of 3")')
 assert page.locator('#table tr').nth(1).locator('td').first.inner_text()=='51'
 page.click('#nextPage')
 page.wait_for_selector('#pageLabel:text("Page 3 of 3")')
 page.fill('#rowQuery','पुणे')
 page.click('#applyPreview')
 page.wait_for_selector('#caption:text("1 matching rows")')
 assert page.locator('#table tr').nth(1).locator('td').first.inner_text()=='112'
 page.click('#clearPreview')
 page.select_option('#rowFilter','missing')
 page.click('#applyPreview')
 page.wait_for_selector('#caption:text("1 matching rows")')
 assert page.locator('#table tr').nth(1).locator('td').first.inner_text()=='111'
 page.locator('#columns button').nth(2).click()
 page.select_option('#check','number')
 page.wait_for_selector('#findings:text("1 format flag")')
 page.select_option('#rowFilter','invalid')
 page.click('#applyPreview')
 page.wait_for_selector('#caption:text("1 matching rows")')
 assert page.locator('#table tr').nth(1).locator('td').first.inner_text()=='113'
 with page.expect_download() as dl: page.click('[data-kind=csv]')
 assert len(read_table(dl.value.path().read_bytes(),'data.csv')[1])==113
 page.set_viewport_size({'width':390, 'height':844})
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert not errors, errors
 b.close()
