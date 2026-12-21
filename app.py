# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import threading
import webbrowser
from pathlib import Path

from flask import Flask, request, send_file
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from quality_pdf import report
from analysis_rules import analyze
from werkzeug.serving import make_server

from engine import measures, clean, profile, read_table

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 6 * 1024**2


@app.after_request
def privacy(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    return response


@app.get('/')
def index():
    return app.send_static_file('index.html')


def export(header, rows, kind, measure=None):
    out = io.BytesIO()
    if kind == 'csv':
        stream = io.StringIO(newline='')
        writer = csv.writer(stream)
        for row in [header, *rows]:
            writer.writerow(["'" + s if s.lstrip().startswith(('=', '+', '-', '@')) and not numeric(s) else s for s in row])
        out.write(stream.getvalue().encode('utf-8-sig'))
    else:
        book = Workbook(write_only=True)
        sheet = book.create_sheet('Cleaned')
        for pos, row in enumerate([header, *rows]):
            cells = []
            for i, value in enumerate(row):
                if pos and i == measure and (not value.strip() or numeric(value)):
                    cells.append(float(value) if value.strip() else None)
                    continue
                cell = WriteOnlyCell(sheet, value=value)
                cell.data_type = 's'
                cells.append(cell)
            sheet.append(cells)
        book.save(out)
    out.seek(0)
    return out


def numeric(value):
    try:
        float(value)
        return True
    except ValueError:
        return False


@app.post('/process')
def process():
    if request.headers.get('X-Local') != '1' or request.host.split(':')[0] not in ('127.0.0.1', 'localhost'):
        return {'error': 'Use the local dashboard.'}, 403
    f = request.files.get('file')
    opts = request.form
    try:
        if f:
            data, name = f.read(), f.filename
        elif opts.get('sample') == 'insights':
            data, name = (Path(app.root_path)/'samples/insights.csv').read_bytes(), 'insights.csv'
        else:
            data, name = (Path(app.root_path)/'samples/orders.csv').read_bytes(), 'orders.csv'
        if len(data) > 5 * 1024**2:
            raise ValueError('Choose a file up to 5 MiB.')
        header, rows = read_table(data, name)
        trim, dedup = opts.get('trim') == '1', opts.get('dedup') == '1'
        mode = opts.get('mode', 'keep')
        candidates = measures(header, rows)
        selected = opts.get('measure', '')
        measure = int(selected) if selected else None
        if measure is not None and measure not in candidates:
            raise ValueError('Select a valid numeric column.')
        result, changes, details, insights = analyze(header, rows, candidates, trim, dedup, mode,
                                           opts.get('fill', 'Unknown'), measure, opts.get('rules', '{}'), int(opts.get('focus') or -1))
        before, after = [profile(table, len(header)) for table in (rows, result)]
        kind = opts.get('kind')
        if kind == 'pdf':
            return send_file(report(before, after, changes, mode, trim, dedup, header, details, insights), download_name='quality.pdf', as_attachment=True)
        if kind in ('csv', 'xlsx'):
            if not result:
                raise ValueError('No rows left. Change the rules.')
            if kind == 'xlsx' and any(len(s)>32767 for r in [header,*result] for s in r):
                raise ValueError('Long cell. Export CSV instead.')
            return send_file(export(header, result, kind, measure), download_name='cleaned.'+kind, as_attachment=True)
        return dict(insights=insights, details=details, candidates=candidates, header=header, before=before, after=after, changes=changes,
                    raw=rows[:50], cleaned=result[:50])
    except (UnicodeError, csv.Error):
        return {'error': 'Use a valid comma-separated UTF-8 CSV.'}, 400
    except ValueError as exc:
        return {'error': str(exc)}, 400
    except Exception:
        return {'error': 'Cannot process this file. Check workbook format and cell contents.'}, 400


if __name__ == '__main__':
    server = make_server('127.0.0.1', 0, app)
    url = f'http://127.0.0.1:{server.server_port}'
    print('Open', url, ' | Ctrl+C to stop', flush=True)
    threading.Timer(.6, webbrowser.open, args=(url,)).start()
    server.serve_forever()
