# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import json
import re
from decimal import Decimal
import threading
import webbrowser
from pathlib import Path
from itertools import chain

from flask import Flask, request, send_file
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from quality_pdf import report
from analysis_rules import analyze
from recipes import validate_recipe, parse_recipe, MAX_RECIPE_BYTES
from workflows import parse_workflow
from audit_reports import audit_rows, issue_rows, AUDIT_FIELDS, ISSUE_FIELDS
from table_preview import preview_page
from profiling import column_profiles, recommendations
from validation import validation_columns, composite_summary
from review import record_review, summarize_review, review_rows
from verification import parse_confirmations, decisions, pending, verification_summary
from werkzeug.serving import make_server
from werkzeug.exceptions import RequestEntityTooLarge

from engine import measures, clean, profile, read_table, workbook_sheets, combine_tables, MAX_BATCH_FILES, MAX_INPUT_BYTES

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 6 * 1024**2
app.config['MAX_FORM_PARTS'] = 32
MAX_CSV_EXPORT_BYTES = 64 * 1024**2


@app.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    return {'error': 'Request exceeds the upload or form limits. Choose a file up to 5 MiB.'}, 413


@app.after_request
def privacy(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    return response


@app.get('/')
def index():
    return app.send_static_file('index.html')


_PLAIN_DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)')
_EXCEL_DECIMAL = re.compile(r'[+-]?(?:(?:0|[1-9][0-9]*)(?:\.[0-9]*)?|\.[0-9]+)')
_FORMULA_PREFIX = re.compile(r'^[\s\ufeff]*[=+\-@＝＋－＠]')
_CONTROL_PREFIX = re.compile(r'^[ \ufeff]*[\t\r\n]')


def csv_literal(value):
    """Guard formula-like text while keeping plain signed decimals unchanged."""
    if (_CONTROL_PREFIX.match(value) or
            (_FORMULA_PREFIX.match(value) and not _PLAIN_DECIMAL.fullmatch(value.strip()))):
        return "'" + value
    return value


def excel_number(value):
    """Return a safe Excel number, or None to retain the original literal as text."""
    text = value.strip()
    if (len(text) > 32 or not _EXCEL_DECIMAL.fullmatch(text)
            or sum(c.isdigit() for c in text) > 15):
        return None
    number = float(text)
    # The strict, bounded decimal grammar excludes exponents, NaN and Infinity.
    # Do not silently round values when converting to the spreadsheet type.
    return number if Decimal(str(number)) == Decimal(text) else None


def export(header, rows, kind, measure=None):
    out = io.BytesIO()
    if kind == 'csv':
        # Write encoded rows directly into the byte buffer instead of retaining
        # a second full Unicode document before encoding.
        stream = io.TextIOWrapper(out, encoding='utf-8-sig', newline='')
        try:
            writer = csv.writer(stream)
            for row in chain([header], rows):
                writer.writerow([csv_literal(s) for s in row])
                if out.tell() > MAX_CSV_EXPORT_BYTES:
                    raise ValueError('CSV export exceeds 64 MiB. Split the file and try again.')
            stream.flush()
            if out.tell() > MAX_CSV_EXPORT_BYTES:
                raise ValueError('CSV export exceeds 64 MiB. Split the file and try again.')
        finally:
            stream.detach()
    else:
        book = Workbook(write_only=True)
        sheet = book.create_sheet('Cleaned')
        for pos, row in enumerate(chain([header], rows)):
            cells = []
            for i, value in enumerate(row):
                if pos and i == measure:
                    if not value.strip():
                        cells.append(None)
                        continue
                    number = excel_number(value)
                    if number is not None:
                        cells.append(number)
                        continue
                cell = WriteOnlyCell(sheet, value=value)
                cell.data_type = 's'
                cells.append(cell)
            sheet.append(cells)
        book.save(out)
    out.seek(0)
    return out


@app.post('/process')
def process():
    if request.headers.get('X-Local') != '1' or request.host.split(':')[0] not in ('127.0.0.1', 'localhost'):
        return {'error': 'Use the local dashboard.'}, 403
    files = request.files.getlist('file')
    f = files[0] if files else None
    opts = request.form
    try:
        manifest = []
        multi = len(files) > 1
        if multi:
            if len(files) > MAX_BATCH_FILES:
                raise ValueError('Import at most 5 files at a time.')
            if opts.get('sheet') is not None or opts.get('kind') == 'sheets':
                raise ValueError('Select worksheets individually when importing a single XLSX file. Batch import uses the first worksheet of each workbook.')
            if any(not file.filename for file in files):
                raise ValueError('Every selected file must have a filename.')
            header, rows, manifest, data = combine_tables(
                (file.read(MAX_INPUT_BYTES + 1), file.filename) for file in files)
            name, sheet = 'consolidated.batch', None
        elif f:
            data, name = f.read(), f.filename
        elif opts.get('sample') == 'insights':
            data, name = (Path(app.root_path)/'samples/insights.csv').read_bytes(), 'insights.csv'
        else:
            data, name = (Path(app.root_path)/'samples/orders.csv').read_bytes(), 'orders.csv'
        if not multi:
            if len(data) > 5 * 1024**2:
                raise ValueError('Choose a file up to 5 MiB.')
            if opts.get('kind') == 'sheets':
                if not f or not name.lower().endswith('.xlsx'):
                    raise ValueError('Choose an XLSX workbook to list worksheets.')
                return dict(sheets=workbook_sheets(data))
            sheet = opts.get('sheet')
            if sheet is not None:
                if not re.fullmatch(r'[0-9]{1,6}', sheet):
                    raise ValueError('Choose an existing worksheet.')
                sheet = int(sheet)
            # Use the same canonical identity for implicit and explicit first-sheet imports.
            if name.lower().endswith('.xlsx') and sheet is None:
                sheet = 0
            header, rows = read_table(data, name, sheet)
        if opts.get('kind') == 'sources':
            if not manifest:
                raise ValueError('Import multiple files to export a source manifest.')
            labels = ['File number', 'File name', 'Worksheet', 'Imported records', 'First imported record', 'Last imported record']
            fields = ['file', 'name', 'worksheet', 'rows', 'first', 'last']
            return send_file(export(labels, ([str(entry[key]) for key in fields] for entry in manifest), 'csv'),
                             download_name='source-manifest.csv', as_attachment=True)
        candidates = measures(header, rows)
        if opts.get('kind') == 'workflow':
            return parse_workflow(opts.get('workflow', ''), header, candidates)
        recipe = opts.get('recipe')
        if recipe is not None:
            settings = parse_recipe(recipe, header, candidates)
        else:
            settings = dict(trim=opts.get('trim') == '1', dedup=opts.get('dedup') == '1',
                            mode=opts.get('mode', 'keep'), fill=opts.get('fill', 'Unknown'),
                            measure=opts.get('measure', ''), rules=json.loads(opts.get('rules', '{}')))
            if opts.get('composite_key') is not None:
                settings['composite_key'] = json.loads(opts['composite_key'])
            validate_recipe(dict(version=1, header=header, settings=settings), header, candidates)
        key = settings.get('composite_key', [])
        kind = opts.get('kind')
        if kind not in (None, '', 'preview', 'recipe', 'pdf', 'csv', 'xlsx', 'review', 'cleared', 'audit', 'issues'):
            raise ValueError('Choose a valid action.')
        confirmed = parse_confirmations(opts.get('confirmations', '[]'))
        view = opts.get('view', 'cleaned')
        if kind == 'preview':
            if view not in ('raw', 'cleaned'):
                raise ValueError('Choose Before or After.')
            if view == 'raw':
                return preview_page(header, rows, candidates, settings['rules'], opts, composite_key=key)
        trim, dedup, mode = settings['trim'], settings['dedup'], settings['mode']
        measure = int(settings['measure']) if settings['measure'] else None
        removed = {} if kind == 'audit' else None
        result, changes, details, insights, source = analyze(header, rows, candidates, trim, dedup, mode,
                                           settings['fill'], measure, json.dumps(settings['rules']), int(opts.get('focus') or -1), include_insights=kind in (None, '', 'pdf'), include_source=True, removed=removed)
        if kind == 'audit':
            return send_file(export(AUDIT_FIELDS, audit_rows(header, rows, result, source, removed, trim), 'csv'),
                             download_name='cleaning-audit.csv', as_attachment=True)
        if kind == 'issues':
            rule_map = settings['rules']
            issues = chain(issue_rows(header, rows, range(1, len(rows)+1), 'before', candidates, rule_map, key),
                           issue_rows(header, result, source, 'after', candidates, rule_map, key))
            return send_file(export(ISSUE_FIELDS, issues, 'csv'), download_name='quality-issues.csv', as_attachment=True)
        records = record_review(rows, result, source) if kind in (None, '', 'pdf', 'preview', 'review', 'cleared') else None
        attestations = decisions(data, name, result, records, details, confirmed, sheet_index=sheet) if records is not None else None
        if kind == 'preview':
            return preview_page(header, result, candidates, settings['rules'], opts, records, attestations, composite_key=key)
        if kind == 'cleared':
            cleared = [row for row, record, cell in zip(result, records, attestations) if not pending(record, cell)]
            return send_file(export(header, cleared, 'csv'), download_name='review-cleared.csv', as_attachment=True)
        if kind == 'review':
            fields = ['Cleaned record', 'Imported record', 'Column number', 'Column', 'Status', 'Missing-value rule', 'Replacement']
            return send_file(export(fields, review_rows(header, result, details, records, attestations), 'csv'),
                             download_name='review-audit.csv', as_attachment=True)
        if kind == 'recipe':
            payload = json.dumps(dict(version=1, header=header, settings=settings), ensure_ascii=False, indent=2).encode('utf-8')
            if len(payload) > MAX_RECIPE_BYTES:
                raise ValueError('Recipe exceeds 64 KiB.')
            return send_file(io.BytesIO(payload), mimetype='application/json', download_name='cleaning-recipe.json', as_attachment=True)
        if kind in ('csv', 'xlsx'):
            if not result:
                raise ValueError('No rows left. Change the rules.')
            if kind == 'xlsx' and any(len(s)>32767 for r in chain([header], result) for s in r):
                raise ValueError('Long cell. Export CSV instead.')
            return send_file(export(header, result, kind, measure), download_name='cleaned.'+kind, as_attachment=True)
        before, after = [profile(table, len(header)) for table in (rows, result)]
        raw_validation = validation_columns(header, rows, candidates, settings['rules'])
        cleaned_validation = validation_columns(header, result, candidates, settings['rules'])
        composite = dict(columns=key, raw=composite_summary(rows,key), cleaned=composite_summary(result,key))
        raw_profile = column_profiles(rows, len(header), include_frequent=kind != 'pdf')
        cleaned_profile = column_profiles(result, len(header), include_frequent=kind != 'pdf')
        if kind == 'pdf':
            summary = summarize_review(records, len(header), changes['filled'])
            return send_file(report(before, after, changes, mode, trim, dedup, header, details, insights, summary, verification_summary(result, records, attestations, measure),
                                    profiling=(raw_profile, cleaned_profile, raw_validation, cleaned_validation), composite=composite), download_name='quality.pdf', as_attachment=True)
        return dict(review=dict(summary=summarize_review(records, len(header), changes['filled']), cleaned=records[:50], attestations=attestations[:50], verification=verification_summary(result, records, attestations, measure)),
                    profiling=dict(raw=raw_profile, cleaned=cleaned_profile,
                                   recommendations=recommendations(cleaned_profile, candidates, header, cleaned_validation)),
                    validation=dict(raw=raw_validation, cleaned=cleaned_validation, composite=composite),
                    insights=insights, details=details, candidates=candidates, header=header, before=before, after=after, changes=changes,
                    raw=rows[:50], cleaned=result[:50], settings=settings, sources=manifest)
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

