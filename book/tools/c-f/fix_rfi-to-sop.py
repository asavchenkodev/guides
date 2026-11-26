#!/usr/bin/env python3
"""Hand fixes for rfi-to-sop.html (run after fix_common.py)."""
import json, re, sys
from fix_lib import *

path = sys.argv[1]
s = open(path).read()
PDF = json.load(open(sys.path[0] + '/cfg.json'))['src']['pdf']

# chapter numbers the converter could not read (wrapped chapter titles)
NUM = {'X6': '5', '5': '6', 'X14': '13', 'X18': '17'}
def renum(m):
    return m.group(1) + NUM[m.group(2)] + m.group(3)
s = re.sub(r'(id="ch-)(X6|5|X14|X18)(")', renum, s)
s = re.sub(r'(<h2><span class="num">)(X6|5|X14|X18)(</span>)', renum, s)
s = re.sub(r'(id="s-)(X6|5|X14|X18)(-\d+")', renum, s)
s = re.sub(r'(<span class="num">)(X6|5|X14|X18)(\.\d+</span>)', renum, s)

# phase kickers (ORIENTATION, QUOTE, ...) printed above each chapter title -> tag in the heading
def kicker(m):
    k = m.group(1).replace('&amp;', '&')
    k = (k[0] + k[1:].lower()).replace('&', '&amp;')
    return m.group(2) + m.group(3) + ' <span class="tag">' + k + '</span></h2>'
s = re.sub(r'<p><strong>([A-Z](?:[A-Z ;-]|&amp;){2,40})</strong></p>\s*((?:</section>\s*)*<section class="chapter" id="ch-[^"]+">\s*<h2>)(.*?)</h2>', kicker, s, flags=re.S)
s = re.sub(r'<p><strong>SUMMARY</strong></p>\s*', '', s)

# figure 9 and figure 18: labels lifted out of the drawings
s = recrop(s, path, PDF, 18, (45, 180, 550, 362), 'f-9')
s = sub_block(s, r'<p><strong>Series revenue per year \(M€\).*?</strong></p>\s*<p><strong>51.9</strong></p>\s*<div class="cards">.*?</div></div>\s*(?=<figure id="f-9")', '')
s = recrop(s, path, PDF, 30, (50, 196, 545, 392), 'f-18')
s = sub_block(s, r'<div class="box note"><p><strong>Safety</strong></p>.*?<p><strong>camera</strong></p>\s*(?=<figure id="f-18")', '')

# 6.1: two side-by-side lists were read as one table with wrapped rows
TECH = ['<strong>Solution concept</strong>: system architecture, HW/SW split, image sensor, optics, SoC, perception approach',
        '<strong>Compliance matrix</strong> with comments, deviations and alternatives',
        '<strong>Development plan</strong>: milestones, sample phases, software release plan',
        '<strong>Validation strategy</strong>: data collection, simulation, test drives, KPIs',
        '<strong>Safety &amp; security concept</strong>: ASIL decomposition, cybersecurity approach',
        '<strong>Organisation</strong>: team, locations, responsibilities, references',
        '<strong>Risks and mitigations</strong>']
COMM = ['<strong>Piece price</strong> per unit, often per variant and per volume band',
        '<strong>NRE / development cost</strong> (one-time engineering), split by milestones',
        '<strong>Tooling and test equipment</strong> (e.g. end-of-line calibration stations)',
        '<strong>Prototype sample prices</strong> for A/B/C samples',
        '<strong>Software licences</strong>, royalties, maintenance and update fees',
        '<strong>Price-down schedule</strong>, validity of the offer, payment terms, currency or raw-material clauses',
        '<strong>Cost breakdown</strong> in the customer’s template (see Chapter 7)']
s = sub_block(s, r'<table><thead><tr><th>Technical offer — “can they do it\?”</th>.*?</table>',
              lambda m: '<div class="cards"><div class="card"><b>Technical offer — “can they do it?”</b><ul>' + ''.join('<li>%s</li>' % x for x in TECH)
                        + '</ul></div><div class="card"><b>Commercial quotation — “what does it cost?”</b><ul>' + ''.join('<li>%s</li>' % x for x in COMM) + '</ul></div></div>')

# 9.1 and 15.1: tables without row rules came out line by line; re-read them from the PDF by row gaps
def lead_split(cell, names):
    for n in names:
        if cell.startswith(n):
            sub = cell[len(n):].strip()
            return '<strong>%s</strong>' % n + ('<br><small>%s</small>' % sub if sub else '')
    return '<strong>%s</strong>' % cell
def rebuild(sec_id, head, rows, names):
    m = section(s, sec_id)
    t = re.search(r'<table>.*?</table>', m.group(0), re.S).group(0)
    esc = lambda x: x.replace('&', '&amp;').replace('field- failure', 'field-failure')
    new = ('<table><thead><tr>' + ''.join('<th>%s</th>' % h for h in head) + '</tr></thead><tbody>'
           + ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (lead_split(esc(a), names), esc(b), esc(c)) for a, b, c in rows) + '</tbody></table>')
    return s.replace(m.group(0), m.group(0).replace(t, new, 1), 1)
AGR = ['NDA', 'Framework / master agreement', 'Development agreement', 'SOW', 'DIA', 'CIA', 'IP, licence &amp; data agreements',
       'Quality assurance agreement', 'Supply &amp; logistics agreement', 'Warranty agreement']
rows = pdf_table_by_gaps(PDF, 22, 470, 760, [160, 362]) + pdf_table_by_gaps(PDF, 23, 72, 320, [160, 362])
s = rebuild('s-9-1', ['Agreement', 'What it settles', 'Why a CV team should care'], rows, AGR)
rows = pdf_table_by_gaps(PDF, 34, 215, 565, [168, 395])
s = rebuild('s-15-1', ['Supplier role', 'What they own in the sourcing process', 'Typical customer counterpart'], rows, [r[0].replace('&', '&amp;') for r in rows])

# 17.2 customer situations -> interview chapter
m = section(s, 's-17-2')
pairs = re.findall(r'<div class="box detail"><span class="box-title">(The customer[^<]*|In a steering committee)</span><p>(.*?)</p></div>\s*<p><strong>YOU ANSWER</strong></p>\s*<p>(.*?)</p>', m.group(0), re.S)
qs = [(who + ': ' + q, '<p>' + a + '</p>', 'Customer') for who, q, a in pairs]
pointer = ('<p>Five situations that come up in almost every programme, with answers that keep the relationship good and the '
           'scope under control, are collected as practice questions in <a href="#s-q-1">Q.1</a>.</p>')
s = s.replace(m.group(0), re.sub(r'(<h3>.*?</h3>).*(</section>)', lambda x: x.group(1) + '\n' + pointer + '\n' + x.group(2), m.group(0), flags=re.S), 1)
s = add_interview(s, [('Customer situations — and good answers', qs)], before=r'<section class="chapter" id="ch-glossary"')

# cheat sheet: rebuild the garbled step table from the PDF; six rules -> cheatsheet grid
ROWS = json.load(open(sys.path[0] + '/data/rfi_cheat.json'))
tbl = ('<table><thead><tr><th>#</th><th>Step</th><th>What happens</th><th>How binding?</th><th>Your job (CV team)</th></tr></thead><tbody>'
       + ''.join('<tr><td>%s</td><td><strong>%s</strong></td><td>%s</td><td>%s</td><td>%s</td></tr>' % tuple(r) for r in ROWS) + '</tbody></table>')
s = sub_block(s, r'(<section class="chapter" id="ch-C">\s*<h2>.*?</h2>\s*)<table>.*?</table>', lambda m: m.group(1) + tbl)
rules = re.findall(r'<div class="box note"><p><strong>([^<]*)</strong> (.*?)</p></div>', s[s.index('id="ch-C"'):], re.S)
s = sub_block(s, r'(?:<div class="box note"><p><strong>[^<]*</strong> .*?</p></div>\s*){6}(?=</section>)',
              '<div class="cheatsheet">' + ''.join('<div><h4>%s</h4><p>%s</p></div>' % r for r in rules) + '</div>\n')
s = s.replace('<section class="chapter" id="ch-C">', '<section class="chapter" id="ch-cheat">', 1)

open(path, 'w').write(s)
print('fixed', path)
