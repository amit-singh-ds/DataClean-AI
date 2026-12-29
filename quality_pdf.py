# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Multi-page PDF using standard PDF fonts and ASCII summary statistics."""
import io

REPORT_VERSION = "v0.17.1"


def report(before, after, changes, mode, trim, dedup, header, details, insights=None, review=None, verification=None, profiling=None, composite=None):
    commands = ['0.06 0.14 0.21 rg 0 675 595 167 re f']

    def line(x, y, text, size=13, font='F1', color='.08 .19 .26'):
        literal = str(text).encode('ascii', 'replace').hex()
        commands.append(f'{color} rg BT /{font} {size} Tf {x} {y} Td <{literal}> Tj ET')

    navy = '.06 .14 .21'
    green = '0 .42 .35'
    mint = '.4 .94 .78'

    def rect(x, y, width, height, color):
        commands.append(f'{color} rg {x} {y} {width} {height} re f')

    rect(0, 676, 595, 166, navy)
    rect(0, 674, 595, 4, mint)
    line(42, 793, 'DATACLEAN AI    /    LOCAL ANALYSIS', 11, 'F2', mint)
    line(42, 744, 'Data quality report', 27, 'F2', '1 1 1')
    line(42, 712, 'Before and after cleaning', 13, 'F1', '.7 .81 .88')
    score = after['score']
    line(428, 785, 'QUALITY  /  100', 11, 'F2', mint)
    line(428, 735, score if score is not None else 'N/A', 36, 'F2', '1 1 1')
    rect(428, 712, 122, 6, '.21 .34 .4')
    rect(428, 712, (score or 0)*1.22, 6, mint)
    rect(40, 597, 515, 36, '.88 .96 .94')
    for x, label in zip((53, 252, 365, 462), ('Metric', 'Before', 'After', 'Change')):
        line(x, 610, label, 11, 'F2', green)
    metrics = [('score','Quality / 100'), ('rows','Rows'),
               ('duplicates','Duplicate rows'), ('missing','Missing cells')]
    for i, (key, label) in enumerate(metrics):
        y = 565 - 42*i
        a, b = before[key], after[key]
        delta = 'N/A' if b is None else f'{round(b-a,1):+g}'
        if a == b:
            delta = '0'
        line(53, y, label, 12)
        line(252, y, a, 12)
        line(365, y, b if b is not None else 'N/A', 12, 'F2', green)
        line(462, y, delta, 12)
        rect(40, y-14, 515, 1, '.88 .91 .94')
    line(42, 382, 'Cleaning activity', 18, 'F2')
    options = ['Trim on' if trim else 'Trim off', 'Missing values: '+mode,
               'Remove duplicates' if dedup else 'Keep duplicates']
    line(42, 357, '    /    '.join(options), 11, 'F1', green)
    labels = {'trimmed':'Cells trimmed', 'filled':'Cells filled',
              'incomplete':'Incomplete rows removed', 'repeated':'Repeated rows removed'}
    for i, (key, label) in enumerate(labels.items()):
        x, y = 40+263*(i%2), 271-75*(i//2)
        rect(x, y, 252, 61, '.95 .97 .98')
        line(x+13, y+23, changes[key], 18, 'F2', green)
        line(x+83, y+24, label, 11)
    if review is not None:
        line(42, 177, f"Retained cells: {review['filled_cells']} filled, {review['missing_cells']} blank | {review['review_rows']} rows with fills or blanks", 11, 'F2', green)
        line(42, 158, f"Fill operations on removed rows: {review['excluded_fills']}. App does not independently verify sources.", 10)
    line(42, 138, 'How to read the score', 13, 'F2')
    line(42, 114, 'Score = 100 x fraction of populated cells x fraction of distinct rows.', 11)
    line(42, 94, 'Filled cells count as complete. Verify replacements before analysis.', 11)
    rect(42, 65, 511, 1, '.86 .9 .92')
    line(42, 42, f'DATACLEAN AI    /    {REPORT_VERSION}', 9, 'F2', green)
    pages = 1 + (len(header)+7)//8 + int(bool(insights)) + int(verification is not None) + ((len(header)+7)//8 if profiling is not None else 0) + int(bool(composite and composite['columns']))
    line(501, 42, f'01 / {pages:02}', 9)
    credit = 'Developed by Amit Kumar Singh    /    github.com/amit-singh-ds/DataClean-AI'
    line(42, 22, credit, 8, 'F1', green)
    streams = ['\n'.join(commands).encode('ascii')]
    for start in range(0, len(header), 8):
        commands = []
        rect(0, 735, 595, 107, navy)
        line(40, 798, 'DATACLEAN AI    /    COLUMN AUDIT', 11, 'F2', mint)
        line(40, 757, 'Column details', 24, 'F2', '1 1 1')
        line(40, 708, 'Checks use observed cells after initial trim and duplicate rules, before filling and dropping.', 10)
        line(40, 691, 'Flags are for review only. Missing counts compare the original and final tables.', 10)
        for j,d in enumerate(details[start:start+8]):
            i = j+start
            y = 642 - j*74
            rect(40,y-37,515,69,'.95 .97 .98')
            label = header[i][:28]
            line(50,y+13,f'{i+1}. {label}',11,'F2',green)
            line(302,y+13,f"Format: {d['kind']}    Rule: {d['method']}    Fills: {d['filled']}",10)
            line(50,y-6,f"Missing: {before['columns'][i]} to {after['columns'][i]}     Format flags: {d['invalid']}     Outliers: {d['outliers']}     Dates changed: {d['converted']}",10)
            stats = d['stats']
            info = '    '.join(f'{k.title()}: {v}' for k,v in stats.items())
            line(50,y-24, d['note'] or info or f"Observed: {d['observed']}",9)
        line(40,42,'Outliers use 1.5 x IQR with at least four observed values.',9,'F1',green)
        line(502,42,f'{len(streams)+1:02} / {pages:02}',9)
        line(42, 22, credit, 8, 'F1', green)
        streams.append('\n'.join(commands).encode('ascii'))
    if insights:
        d = insights
        commands = []
        rect(0,735,595,107,navy)
        line(40,797,'DATACLEAN AI    /    DISTRIBUTION',11,'F2',mint)
        line(40,757,'Numeric review',25,'F2','1 1 1')
        line(40,700,header[d['index']][:42],16,'F2',green)
        line(40,678,f"Observed: {d['count']}    Minimum: {d['low']:g}    Maximum: {d['high']:g}",11)
        width=508/len(d['counts'])
        for i,n in enumerate(d['counts']):
            height=104*n/max(d['counts'])
            rect(42+i*width,520,width-5,height,green)
            line(44+i*width,528+height,n,9)
        line(40,495,'Equal-width bins from minimum to maximum. Labels show counts.',10)
        line(40,450,'Isolation forest',16,'F2')
        status = f"{d['flagged']} flagged at score >= 0.65" if d['trained'] else 'Skipped. Need 8 or more observations with variation.'
        line(40,427,status,11,'F2',green)
        for i,item in enumerate(d['examples']):
            line(40,406-17*i,f"Row {item['row']}    Value {item['value']}    Score {item['score']}",10)
        line(40,307,'Pearson correlations',16,'F2')
        line(40,285,'Up to 7 comparisons. Each uses complete pairs. A dash means not estimable.',10)
        for i,pair in enumerate(d['pairs'][:7]):
            label=header[pair['index']][:32]
            line(40,261-19*i,label,10)
            line(302,261-19*i,'r = '+str(pair['r'] if pair['r'] is not None else '-'),10)
            line(432,261-19*i,f"n = {pair['n']}",10)
        line(40,97,'Analysis precedes filling and dropping. A high score is a review signal, not proof of an error.',10)
        line(40,76,'Row numbers start at 1 after the initial trim and duplicate rules.',10)
        line(501,42,f'{len(streams)+1:02} / {pages:02}',9)
        line(42, 22, credit, 8, 'F1', green)
        streams.append('\n'.join(commands).encode('ascii'))
    if verification is not None:
        commands = []
        rect(0,735,595,107,navy)
        line(40,797,'DATACLEAN AI    /    SOURCE CHECKS',11,'F2',mint)
        line(40,757,'Review reporting',25,'F2','1 1 1')
        line(40,705,'User attestations only; the application does not inspect source documents.',11)
        for i, (label, key) in enumerate([('User-checked replacement cells','confirmed'),
                                       ('Unconfirmed replacement cells','unconfirmed'),
                                       ('Rows with pending checks or blanks','pending_rows'),
                                       ('Rows with no pending checks or blanks','cleared_rows')]):
            y=655-i*42
            rect(40,y-13,515,34,'.95 .97 .98')
            line(50,y,label,12)
            line(455,y,verification[key],13,'F2',green)
        m=verification['measure']
        if m is not None:
            line(40,452,'Included measure total',18,'F2',green)
            line(40,423,header[m['column']][:42],12)
            line(40,391,m['total'],17,'F2')
            for i,(label,key) in enumerate([('Observed values included','observed'),('User-checked values included','confirmed'),
                                           ('Unchecked replacements excluded','unconfirmed'),('Blank values excluded','missing'),('Invalid numeric values excluded','invalid')]):
                line(50,352-i*28,label,11)
                line(455,352-i*28,m[key],11,'F2',green)
        else:
            line(40,452,'Select a numeric measure to include its total.',13,'F2')
        line(40,145,'Observed values are not independently verified. This total is not certified revenue.',10)
        line(40,124,'Regular CSV and Excel exports still include all cleaned rows.',10)
        line(40,103,'Review-cleared CSV excludes any row with a remaining blank or unchecked fill.',10)
        line(501,42,f'{len(streams)+1:02} / {pages:02}',9)
        line(42,22,credit,8,'F1',green)
        streams.append('\n'.join(commands).encode('ascii'))
    if profiling is not None:
        raw, cleaned, raw_checks, cleaned_checks = profiling
        for start in range(0, len(header), 8):
            commands = []
            rect(0,735,595,107,navy)
            line(40,797,'DATACLEAN AI    /    COLUMN PROFILING',11,'F2',mint)
            line(40,757,'Column quality and key checks',23,'F2','1 1 1')
            line(40,705,'Before to after | score = nonblank cells passing configured checks / all rows x 100.',10)
            line(40,688,'Each failing nonblank cell is counted once, even if multiple checks fail.',10)
            def pair(a, b):
                return f"{a if a is not None else 'N/A'} to {b if b is not None else 'N/A'}"
            for j in range(min(8, len(header)-start)):
                i, y = start+j, 642-j*74
                p, q, v, w = raw[i], cleaned[i], raw_checks[i], cleaned_checks[i]
                rect(40,y-37,515,69,'.95 .97 .98')
                line(50,y+16,f'{i+1}. {header[i][:28]}',11,'F2',green)
                line(330,y+16,f"Rule score: {pair(v['score'], w['score'])}",10,'F2',green)
                line(50,y+1,f"Nonblank: {pair(p['present'], q['present'])}     Distinct: {pair(p['distinct'], q['distinct'])}     Single-occurrence: {pair(p['unique'], q['unique'])}",9)
                line(50,y-13,f"Completeness (%): {pair(p['completeness'], q['completeness'])}     Invalid format: {pair(v['invalid'], w['invalid'])}",9)
                key = 'off' if not w['unique'] else pair(v['duplicate_members'], w['duplicate_members'])
                custom = pair(v.get('custom_invalid',0), w.get('custom_invalid',0)) if w.get('constraint') else 'off'
                line(50,y-27,f"Format: {w['check']}     Repeated key members: {key}     Custom failures: {custom}",9)
            line(40,61,'Text-only checks measure completeness. Rule scores do not establish factual accuracy.',9)
            line(40,42,'No raw frequency values are printed in this summary.',9,'F1',green)
            line(502,42,f'{len(streams)+1:02} / {pages:02}',9)
            line(42,22,credit,8,'F1',green)
            streams.append('\n'.join(commands).encode('ascii'))
    if composite and composite['columns']:
        commands = []
        rect(0,735,595,107,navy)
        line(40,797,'DATACLEAN AI    /    COMPOSITE KEY',11,'F2',mint)
        line(40,757,'Composite key validation',23,'F2','1 1 1')
        line(40,705,'All selected fields form one exact key. No records are removed by this check.',10)
        for j,i in enumerate(composite['columns']):
            line(50,670-j*22,f'{j+1}. {header[i][:55]}',11)
        line(40,535,'Metric',12,'F2',green)
        line(330,535,'Before',12,'F2',green)
        line(445,535,'After',12,'F2',green)
        for j,(label,k) in enumerate([('Complete key rows','complete'),('Incomplete key rows','incomplete'),
                ('Repeated key members','duplicate_members'),('Repeated key groups','duplicate_groups'),
                ('Passing key rows','passing'),('Key score / 100','score')]):
            y=495-j*43
            rect(40,y-13,515,34,'.95 .97 .98')
            line(50,y,label,12)
            for x, side in [(330,'raw'),(445,'cleaned')]:
                v=composite[side][k]
                line(x,y,v if v is not None else 'N/A',12,'F2',green)
        line(40,122,'Incomplete keys do not form duplicate groups.',10)
        line(40,103,'Key score is completeness and uniqueness, not factual accuracy.',10)
        line(502,42,f'{len(streams)+1:02} / {pages:02}',9)
        line(42,22,credit,8,'F1',green)
        streams.append('\n'.join(commands).encode('ascii'))
    kids = ' '.join(f'{5+2*i} 0 R' for i in range(pages))
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        f'<< /Type /Pages /Kids [{kids}] /Count {pages} >>'.encode(),
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>',
    ]
    for i, stream in enumerate(streams):
        objects.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] '
                       b'/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>'%(6+2*i))
        objects.append(b'<< /Length %d >>\nstream\n'%len(stream)+stream+b'\nendstream')
    out = io.BytesIO()
    out.write(b'%PDF-1.4\n')
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(out.tell())
        out.write(b'%d 0 obj\n'%i + obj + b'\nendobj\n')
    start = out.tell()
    count = len(objects)+1
    out.write(b'xref\n0 %d\n0000000000 65535 f \n'%count)
    for offset in offsets:
        out.write(b'%010d 00000 n \n'%offset)
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(count,start))
    out.seek(0)
    return out

