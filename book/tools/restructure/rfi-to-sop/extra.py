import re


def patch(html):
    html = html.replace('<span class="num">0</span>How to read this guide <span class="tag">Orientation</span></h2>', '<span class="num">0</span>Overview <span class="tag">Orientation</span></h2>')
    html = html.replace('This guide explains the logic behind these moments', 'This chapter explains the logic behind these moments')
    html = html.replace('and the guide ends with a glossary and a one-page summary.', 'and the chapter ends with a one-page summary, self-check questions and a glossary.')
    html = html.replace('<span class="num">0.2</span>The coloured boxes</h3>', '<span class="num">0.2</span>A note on numbers</h3>')
    html = re.sub(r'(<span class="num">0\.2</span>A note on numbers</h3>\s*)<div class="cards"><div class="card"><b>WHY IT EXISTS</b>.*?</div></div>\s*', r'\1', html, flags=re.S)
    html = html.replace('<p>Note on numbers: durations, percentages and prices in this guide', '<p>Durations, percentages and prices in this chapter')
    html = html.replace('Talking about it with customers and in presentations <span class="tag">', 'Explaining it in a sentence <span class="tag">')
    html = html.replace('<span class="num">Q.1</span>Customer situations — and good answers</h3>', '<span class="num">Q.1</span>Situations from practice</h3>')
    html = html.replace('<span class="level">Customer</span>', '<span class="level">Practice</span>')
    html = re.sub(r'\bthis guide\b', 'this chapter', html)
    html = re.sub(r'\bthe guide\b', 'the chapter', html)
    return html
