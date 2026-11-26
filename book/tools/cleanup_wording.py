#!/usr/bin/env python3
"""Remove personal / interview-prep wrapper wording from the book (idempotent; safe to re-run).

    python3 book/tools/cleanup_wording.py [--dry] [-v]

Applies to book/ch/*.html, book/tools/write/*/src.html, book/tools/write/*/figs.py and book/book.json:
  - drops the "Prepared for ..." meta line and the "Converted from X.pdf" source line in chapter headers;
  - renames the end-of-chapter question section to "Self-check questions" with "Core questions" and
    "Why and what if" subsections (section ids such as #ch-interview stay, so marks stay attached);
  - rewrites prose that framed the reader as preparing for a job interview.
Interviews stay where they are the subject (ASPICE assessment interviews, the career chapter's
behavioural-interview section, book titles in reading lists).
With -v it lists the rules that matched nothing (normal on a re-run: they are already applied).
"""
import re, sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent.parent

# (regex, replacement) — structural
RX = [
    (r'\n?[ \t]*<div class="meta">Prepared for [^<]*</div>', ''),
    (r'\n?<p class="g-source"[^>]*>Converted from [^<]*</p>', ''),
    (r'(<span class="num">Q\.1</span>)(?:Common interview questions|Questions you will be asked)', r'\1Core questions'),
    (r'<h3>Common interview questions</h3>', '<h3>Core questions</h3>'),
    (r'(<span class="num">Q\.2</span>)(?:Why and what if: checking understanding|Understanding checks: why and what if'
     r'|Understanding questions: why and what if)', r'\1Why and what if'),
    (r'Interview and understanding questions|Likely interview questions with model answers|Likely interview questions',
     'Self-check questions'),
]

# (old, new) — plain text; any run of whitespace in `old` matches any whitespace
TX = [
    # section leads
    ('Short model answers: say this first, then go deeper with the chapter material if the interviewer follows up.',
     'Core questions with short model answers; the chapter sections hold the depth.'),
    ('These are the questions that come up in interviews for senior engineers and engineering managers working with '
     'LLM-based systems. The answers are deliberately short: say this first, then go deeper with the chapter material '
     'if the interviewer follows up.',
     'Questions that check the core ideas of the chapter. The answers are deliberately short; the chapter sections hold the depth.'),
    ('Questions that come up for senior C++ and embedded vision roles and for engineering managers who lead them, each '
     'with a concise model answer and the chapter that explains it in depth.',
     'Questions that check the core mechanisms of the chapter, each with a concise model answer and the section that explains it in depth.'),
    ('Short spoken answers for reviews, customer meetings and interviews.', 'Short spoken answers for reviews and customer meetings.'),
    ('collected as practice questions in the interview section below.', 'collected as practice questions in the self-check section below.'),
    ('Questions you will be asked — and solid answers', 'Common questions and solid answers'),
    ('Answers to questions you will be asked', 'Answers to common questions'),
    ('Questions you will be asked', 'Common questions'),
    ('Adjacent processes you will be asked about', 'Adjacent processes assessors ask about'),
    ('Realistic interview questions with answers', 'Realistic assessor questions with answers'),
    ('Interview tip: when you show', 'Assessment tip: when you show'),
    # algorithms
    ('and a method for coding interviews with worked C++ solutions', 'and a step-by-step method for unfamiliar problems with worked C++ solutions'),
    ('in code reviews, in system designs and in interviews, which is why coding rounds still ask about them even for senior roles.',
     'in code reviews, in system designs and in the profiles of slow programs.'),
    ('The last column is the most useful thing in this section for an interview.',
     'The last column is the most useful thing in this section when a problem states its input size.'),
    ('is what interviewers listen for.', 'is what makes the choice reviewable.'),
    ('The two-pointer techniques that interviewers love on linked lists', 'The two-pointer techniques used on linked lists'),
    ('The most common use in interviews and in practice is', 'The most common use in practice is'),
    ('and of the "number of islands" and "accounts merge" interview problems,', 'and of the classic "number of islands" and "accounts merge" problems,'),
    ('a surprising number of interview problems are graph problems in disguise', 'a surprising number of problems are graph problems in disguise'),
    ('For interview problems on grids, you usually', 'For problems on grids, you usually'),
    ('interviewers like to hear that you would use an explicit stack in production.', 'production code uses an explicit stack instead.'),
    ('is a common interview slip:', 'is a common slip:'),
    ('Most algorithmic problems, in interviews and in production code, are', 'Most algorithmic problems in production code are'),
    ('shows the classic interview version, the longest', 'shows the classic textbook version, the longest'),
    ('Embedded and systems engineers use them daily; interviews use them to test whether you can reason at that level.',
     'Embedded and systems engineers use them daily, because they are how software reasons at the level of the hardware.'),
    ('The interview version asks for', 'The textbook version asks for'),
    ('Solving coding interview problems', 'Solving an unfamiliar coding problem'),
    ('A coding round tests whether you can turn a vague problem into a correct, efficient program while explaining your '
     'reasoning. A repeatable method matters more than the number of problems memorised, because it keeps you moving when '
     'the problem is new and it shows the interviewer how you think.',
     'The hard part of a new problem is turning a vague statement into a correct, efficient program. A repeatable method '
     'matters more than the number of problems memorised, because it keeps you moving when the problem is new and it makes '
     'your reasoning visible to whoever reviews the code.'),
    ('The seven steps with a rough budget for a 45-minute round. The optimise step is where the interview is usually won;',
     'The seven steps with a rough time budget for a 45-minute problem. The optimise step is where most of the value is;'),
    ('Interviewers in senior rounds listen especially for the trade-offs:', 'The trade-offs are what a reviewer asks about next:'),
    ('The second is silence: an interviewer can only give credit and hints for reasoning they hear.',
     'The second is silence: a reviewer or pair partner can only help with reasoning they hear.'),
    ('The seven steps of a coding interview answer with a rough time budget for a 45-minute round',
     'The seven steps of solving a coding problem with a rough time budget for 45 minutes'),
    ('Speak at every step: the interviewer grades the reasoning, not only the final code',
     'Think aloud at every step: the reasoning matters as much as the final code'),
    ('It is the most frequently asked design question at the boundary', 'It is the classic design exercise at the boundary'),
    ('The follow-up questions are where a senior candidate distinguishes themselves.', 'The production questions come next.'),
    ('What a senior C++ or embedded candidate is expected to add', 'What production C++ and embedded code adds'),
    ('For experienced candidates, the algorithm is the entry ticket; the discussion around it is what is assessed. Expect questions about',
     'In production code the algorithm is only the entry ticket; the real questions are about'),
    ('signals experience as clearly as the algorithm does.', 'matters as much as the algorithm.'),
    # backend-system-design
    ('How large backend systems are built and operated, and how to design one in an interview.',
     'How large backend systems are built and operated, and how to design one step by step.'),
    ('The same method works in a real design review and in the system design round of an interview, where you have about '
     '45 minutes and the interviewer cares more about your reasoning than about the final picture.',
     'The same method works in a long design review and in a 45-minute whiteboard discussion, where the reasoning matters '
     'more than the final picture.'),
    ('a typical time budget for a 45-minute interview', 'a typical time budget for a 45-minute discussion'),
    ('are where the interview is decided:', 'are where the design is decided:'),
    ('Interviewers read it as pattern-matching without understanding, and in a real project',
     'Reviewers read it as pattern-matching without understanding, and in a real project'),
    ('In an interview, write the estimate on the board', 'In a design discussion, write the estimate on the board'),
    ('The classic interview problems are small enough to discuss in 45 minutes',
     'The classic design exercises are small enough to discuss in 45 minutes'),
    ('for a quick review before a design discussion or an interview.', 'for a quick review before a design discussion.'),
    ('worked interview designs including rate limiter', 'worked designs including rate limiter'),
    # book.json subtitles
    ('bit manipulation and a method for coding interviews', 'bit manipulation and a method for unfamiliar problems'),
    ('and the classic interview designs', 'and the classic design exercises'),
    # other chapters
    ('it remains a classic interview question and a classic SOTIF triggering condition',
     'it remains a classic question and a classic SOTIF triggering condition'),
    ('which is worth saying in an interview.', 'which is worth saying explicitly.'),
    ('is the most common misconception in interviews and in management slides.', 'is the most common misconception in discussions and in management slides.'),
    (', and why interviewers for perception roles ask about it.', ', and why every perception engineer is expected to understand it.'),
    ('because they are what interviewers ask about, then the evaluation craft', 'because they are the shared vocabulary of the field, then the evaluation craft'),
    ('but interviewers ask about them because they test understanding of geometry and probability.',
     'but they are worth knowing because they test understanding of geometry and probability.'),
    ('Interviewers often ask "which model would you use and why?".', 'The everyday question is "which model would you use and why?".'),
    ('a short talk track you can reuse in a design review, a customer meeting or an interview.',
     'a short talk track you can reuse in a design review or a customer meeting.'),
    ('in one or two sentences to a colleague, customer or interviewer.', 'in one or two sentences to a colleague or customer.'),
    ('which is itself a point worth making in an interview.', 'which is itself a point worth making.'),
    ('a design you can draw on a whiteboard in an interview or design review.', 'a design you can draw on a whiteboard in a design review.'),
    ('the page to reread before a design review or an interview.', 'the page to reread before a design review.'),
    ('the difference between them is a favourite interview question.', 'the difference between them is a frequent question.'),
    ('because interviewers and customers often anchor on an older picture.', 'because colleagues and customers often anchor on an older picture.'),
    ('ready for a meeting, a customer call or an interview.', 'ready for a meeting or a customer call.'),
    ('Two points come up in customer and interview discussions.', 'Two points come up in customer discussions.'),
    ('for a quick review before a discussion or an interview.', 'for a quick review before a discussion.'),
    ('and questions an interviewer might ask.', 'and questions that check understanding.'),
    ('In design reviews, interviews and customer discussions, people refer', 'In design reviews and customer discussions, people refer'),
    ('For a paper you will be asked about in an interview, be able to say', 'For a paper your work depends on, be able to say'),
    ('is the detail most interviews ask about.', 'is the detail people most often ask about.'),
    ('to refresh the chapter before an interview or a design review;', 'to refresh the chapter before a design review;'),
    ('and they are also the subjects of most embedded interview questions, because they separate',
     'and they are also what separates'),
    ('and more often asked in interviews.', 'and more often misunderstood.'),
    ('In an interview the expected answer is that you can work at both levels', 'The professional expectation is that you can work at both levels'),
    ('Interviewers use "what happens when you type a URL into a browser" precisely because',
     'The question "what happens when you type a URL into a browser" is a classic precisely because'),
    ('Interview questions about security are rarely about cipher details.', 'Practical security questions are rarely about cipher details.'),
    ('needed to answer an interview question about batch normalisation as to explain', 'needed to explain batch normalisation to a colleague as to explain'),
    ('are a frequent interview topic and a practical problem', 'are a frequent topic and a practical problem'),
    ('and the subject of many interview questions of the form', 'and the subject of many questions of the form'),
    ('These techniques are now standard interview material, and their mechanics', 'These techniques are now standard knowledge, and their mechanics'),
    ('the situations that matter in a project and in an interview:', 'the situations that matter in a project:'),
    ('Interviewers for lead roles probe exactly that switch:', 'Lead roles are defined by exactly that switch:'),
    ('is a half-truth that interviewers love to probe.', 'is a half-truth worth taking apart.'),
    ('worth carrying into a design review or an interview.', 'worth carrying into a design review.'),
    ('as a method you can use in a design review or a system design interview.', 'as a method you can use in a design review or a system design discussion.'),
    ('and interviewers for senior roles often mix both worlds.', 'and senior engineers are expected to move between both worlds.'),
    ('and in any system design interview, is not', 'and in any system design exercise, is not'),
    ('Interviews for senior C++ roles in automotive almost always ask about the five patterns in this section:',
     'Senior C++ discussions in automotive almost always come back to the five patterns in this section:'),
    ('The interviewer is rarely interested in the textbook diagram.', 'The textbook diagram is the least interesting part.'),
    ('in a design review, in a customer workshop or in a system design interview,', 'in a design review, in a customer workshop or in a whiteboard discussion,'),
    ('whether they last forty-five minutes in an interview or six weeks in a project.', 'whether they last forty-five minutes at a whiteboard or six weeks in a project.'),
    ('In a 45-minute interview, a reasonable split is', 'In a 45-minute discussion, a reasonable split is'),
    ('Interviewers for staff and principal roles listen mostly for the drivers,', 'Experienced reviewers listen mostly for the drivers,'),
    ('in an interview or a budget discussion invites', 'in a review or a budget discussion invites'),
    ('when a video question comes up in a design review or an interview.', 'when a video question comes up in a design review.'),
    ('Talk track (in an interview, changing industry)', 'Talk track (changing industry)'),
]


def rule_re(old):
    return re.compile(r'\s+'.join(re.escape(w) for w in old.split()))


def main():
    dry = '--dry' in sys.argv
    files = sorted((BOOK / 'ch').glob('*.html')) + sorted((BOOK / 'tools' / 'write').glob('*/src.html')) \
        + sorted((BOOK / 'tools' / 'write').glob('*/figs.py')) + [BOOK / 'book.json']
    hits = {i: 0 for i in range(len(RX) + len(TX))}
    rules = [(re.compile(p), r) for p, r in RX] + [(rule_re(o), n.replace('\\', '\\\\')) for o, n in TX]
    changed = 0
    for f in files:
        s = f.read_text(encoding='utf-8')
        new = s
        for i, (rx, rep) in enumerate(rules):
            new, n = rx.subn(rep, new)
            hits[i] += n
        if new != s:
            changed += 1
            print('  changed', f.relative_to(BOOK))
            if not dry:
                f.write_text(new, encoding='utf-8')
    print(f'{changed} files changed' + (' (dry run)' if dry else ''))
    unused = [(RX + TX)[i][0] for i, n in hits.items() if n == 0]
    print(f'{len(rules) - len(unused)} of {len(rules)} rules matched' + (' (the rest are already applied; -v lists them)' if unused else ''))
    if '-v' in sys.argv:
        for u in unused:
            print('  no match:', u[:90])


if __name__ == '__main__':
    main()
