import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import find_elem

WHERE = '''<section id="s-0-where-this-guide-stops">
<h3>What is covered elsewhere in the book</h3>
<p>A few neighbouring subjects are only touched here. <b>Threads, atomics, <code>memory_order</code>, mutexes, thread pools and coroutines used for asynchronous I/O</b> are in <a href="concurrency.html">Concurrency, parallelism and async</a>; this chapter explains the coroutine <i>language mechanism</i> and the data-layout side of false sharing only. <b>Compiling, linking, ELF, static and shared libraries, compiler flags, LTO/PGO and sanitizers</b> are in <a href="build-containers.html">Build systems, toolchains and containers</a>; here the ABI is discussed at the language level (name mangling, vtable layout, ABI stability). <b>Rust and other languages</b> are compared in <a href="programming-languages.html">Programming languages and paradigms</a>, and <b>testing, static-analysis tooling and code review</b> are in <a href="software-quality.html">Software quality, engineering workflow and technical documentation</a>. NEON intrinsics and the Arm-versus-x86 discussion are in <a href="embedded-compute.html">Embedded compute for automotive vision</a>, and MISRA as a <i>process</i> topic is in <a href="aspice.html">Automotive SPICE: SWE.1 to SWE.6</a>; this chapter owns the <i>content</i> of the MISRA C++:2023 and AUTOSAR C++14 rules.</p>
</section>'''

CONV = '''<section id="s-0-reading-paths">
<h3>Conventions in the code examples</h3>
<p>Code examples target C++20 unless marked otherwise and were checked with GCC 13 and Clang on x86-64 Linux. Sizes such as <code>sizeof(std::string)</code> are given for libstdc++ on a 64-bit target; other standard libraries and 32-bit MCUs differ, which is itself a point worth making.</p>
</section>'''


def replace(html, eid, new):
    a, b = find_elem(html, eid)
    return html[:a] + new + html[b:]


def patch(html):
    html = html.replace('<span class="num">0</span>How to use this chapter</h2>', '<span class="num">0</span>Overview</h2>')
    a = html.find('<div class="two">', html.index('id="ch-0"'))
    if a != -1 and a < html.index('id="s-0-where-this-guide-stops"'):
        b = html.index('<section id="s-0-where-this-guide-stops"')
        html = html[:a] + html[b:]
    html = replace(html, 's-0-where-this-guide-stops', WHERE)
    html = replace(html, 's-0-reading-paths', CONV)
    html = html.replace('That is the approach here. Each chapter starts with', 'That is the approach here. Each section starts with')
    html = html.replace('The terms of the guide in one or two lines each', 'The terms of the chapter in one or two lines each')
    # number the topical question groups Q.1–Q.5
    groups = ['s-17-language-fundamentals', 's-17-memory-and-ownership', 's-17-polymorphism-and-generic-cod',
              's-17-modern-features-errors-and-t', 's-17-performance-and-embedded']
    for k, gid in enumerate(groups, 1):
        html = re.sub(r'(<section id="%s">\s*<h3>)(?:<span class="num">[^<]*</span>)?' % gid,
                      r'\1<span class="num">Q.%d</span>' % k, html)
    html = html.replace('<code>alignas(std::hardware_destructive_interference_size)</code>', '<code>alignas(std::hardware_<wbr>destructive_<wbr>interference_<wbr>size)</code>')
    return html
