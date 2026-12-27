# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Optional browser smoke test for the static sample demo."""
import io
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright
from engine import read_table

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(Path('docs').resolve())))
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        args = ['--no-sandbox'] if os.environ.get('CHROMIUM_PATH') else []
        browser = p.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH') or None, args=args)
        page = browser.new_page(viewport={'width':1440,'height':1000})
        errors, requests = [], []
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('request', lambda r: requests.append(r.url))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.wait_for_selector('#score:text-is("92")')
        page.select_option('#mode','fill')
        assert page.locator('#score').inner_text()=='100'
        page.click('#before')
        assert page.locator('#table tr').count()==13
        page.click('#after')
        assert page.locator('#table tr').count()==11
        with page.expect_download() as download:
            page.click('#csv')
        header, rows = read_table(download.value.path().read_bytes(),'sample.csv')
        assert len(rows)==10 and rows[2][2]=='Unknown'
        page.select_option('#dataset','insights')
        page.select_option('#amountMethod','median')
        assert page.locator('#score').inner_text()=='100'
        assert '1069' in page.locator('#medianNote').inner_text()
        page.select_option('#dataset','orders')
        page.screenshot(path='docs/demo-screen.png',animations='disabled')
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        assert all(url.startswith(f'http://127.0.0.1:{server.server_port}/') for url in requests), requests
        browser.close()
finally:
    server.shutdown()
