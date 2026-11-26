import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html, _ = cut(html, 's-0-1')
    html = html.replace('<h2><span class="num">0</span>How to use this guide</h2>', '<h2><span class="num">0</span>Overview</h2>')
    html = html.replace('This guide walks through each of those pieces', 'This chapter walks through each of those pieces')
    html = re.sub(r'<p>Each chapter starts with the problem the technology solves.*?</p>\s*'
                  r'<div class="box why"><span class="box-title">Why it exists</span><p>The engineering problem behind the concept\..*?</div>\s*'
                  r'<div class="box detail">.*?</div>\s*<div class="box pitfall">.*?</div>\s*<div class="box talk">.*?</div>\s*',
                  '<p>The sections follow the data: the ECU as a whole, AUTOSAR Classic and Adaptive, services and SOME/IP, how platform software is delivered as Conan packages, the Qualcomm and QNX platform, early boot and the early camera, calibration files, UDS diagnostics and DTCs, and the CANoe bench. Three end-to-end stories then tie the pieces together.</p>\n',
                  html, count=1, flags=re.S)
    html = html.replace('<h2><span class="num">14</span>Role cheat sheets and talking points</h2>',
                        '<h2><span class="num">14</span>Cheat sheet: roles, early questions and one-line summaries</h2>')
    html = re.sub(r'<p class="lead">Each role touches the same system from a different angle\..*?</p>',
                  '<p class="lead">Each role touches the same system from a different angle. These summaries list what to know, what to ask and where problems typically come from, followed by one sentence per topic.</p>', html, flags=re.S)
    html = html.replace('<span class="num">14.1</span>Questions worth asking the customer early</h3>', '<span class="num">14.1</span>Questions worth asking early in a project</h3>')
    html = html.replace('<span class="num">14.2</span>Talking points: one sentence per topic</h3>', '<span class="num">14.2</span>One sentence per topic</h3>')
    html = html.replace('<th>How to say it</th>', '<th>In one sentence</th>')
    html = html.replace('every topic in this guide', 'every topic in this chapter')
    html = html.replace('used throughout this guide', 'used throughout this chapter')
    html = html.replace('this guide', 'this chapter')
    return html
