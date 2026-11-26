import re


def patch(html):
    html = html.replace('<h2><span class="num">0</span>How to use this guide</h2>', '<h2><span class="num">0</span>Overview</h2>')
    html = re.sub(r'<p>This document is written for an embedded/software engineer who already understands C/C\+\+ and image processing but wants a clear mental model of GPU rendering and of the complete automotive surround-view path\. It intentionally starts with first principles and then moves to implementation details\.</p>',
                  '<p>This chapter builds a GPU surround view on an embedded SoC from first principles: how the GPU renders, how camera buffers reach it without copies, how four views are remapped and stitched, and how the result reaches the display at a steady frame rate.</p>', html)
    html = html.replace('this guide therefore has two layers', 'this chapter therefore has two layers')
    html = html.replace('<span class="num">0.1</span>Suggested learning order</h3>', '<span class="num">0.1</span>A practical build-up sequence</h3>')
    html = html.replace('<span class="num">34</span>A 10-week hands-on learning plan</h2>', '<span class="num">34</span>A ten-step hands-on project</h2>')
    html = html.replace('<span class="num">A</span>Quick formulas</h2>', '<span class="num">A</span>Cheat sheet: quick formulas</h2>')
    html = html.replace('<section class="chapter" id="ch-R">\n<h2><span class="num">R</span>References</h2>',
                        '<section class="chapter" id="ch-reading">\n<h2><span class="num">R</span>Further reading</h2>')
    html = re.sub(r'<p>The source guide has no question section\..*?</p>',
                  '<p class="lead">Short model answers first, then questions that check understanding with why and what if.</p>', html, flags=re.S)
    # a companion note before the first paragraph: the paragraph after it becomes the lead
    html = re.sub(r'(<section class="chapter" id="ch-\d+">\s*<h2>.*?</h2>\s*<p class="see">.*?</p>\s*)<p>', r'\1<p class="lead">', html)
    html = re.sub(r'(<span class="num">34\.\d+</span>)Week (\d+):', r'\1Step \2:', html)
    # 2026-11-13: pointer from "What to learn after OpenGL ES" to the Vulkan chapter
    if 'id="see-33-vulkan"' not in html:
        i = html.find('<section class="chapter" id="ch-33">')
        j = html.find('</section>', i)
        if i >= 0:
            html = html[:j] + '<p class="see" id="see-33-vulkan">Chapter 35 is that next step: Vulkan for the OpenGL ES programmer, with one frame compared call by call, explicit synchronisation, zero-copy camera import and Vulkan SC.</p>\n' + html[j:]
    return html
