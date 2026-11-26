import re


def patch(html):
    for k in range(1, 8):
        html = re.sub(r'(<section id="s-16-%d">\s*<h3><span class="num">)16\.%d(</span>)' % (k, k), r'\g<1>Q.%d\2' % k, html)
    return html
