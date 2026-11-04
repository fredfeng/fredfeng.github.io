#!/usr/bin/env python3
"""Build a one-page CV (cv.pdf) from the same data/ files as the homepage.

Run: python3 build_cv.py
Needs Google Chrome, used headless to print the PDF.
"""
import html
import os
import re
import subprocess
import sys
import tempfile
from datetime import date

from build import SELF_NAME, as_list, load_json, split_year

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
OUT_PDF = 'cv.pdf'

# Venue names as they should read on a CV.
CV_VENUE = {
    'IEEE Security & Privacy (Oakland)': 'IEEE S&P',
    'USENIX Security': 'USENIX Security',
    'PVLDB': 'VLDB',
}

# Selected publications: everything from the last few years, plus award papers.
RECENT_YEARS = 3


def esc(s):
    return html.escape(s, quote=False)


def keep(s):
    """Escape and stop the text from breaking across lines (names, course codes)."""
    return esc(s).replace(' ', '&nbsp;')


def authors_html(authors, students):
    out = []
    for name in (a.strip() for a in authors.split(',')):
        if name == SELF_NAME:
            out.append(f'<b>{keep(name)}</b>')
        elif name in students:
            out.append(f'<u>{keep(name)}</u>')
        else:
            out.append(keep(name))
    return ', '.join(out)


def select_pubs(pubs):
    cutoff = date.today().year - RECENT_YEARS + 1
    return [p for p in pubs if p['year'] >= cutoff or p.get('award')]


def build_html(scale):
    profile = load_json('profile.json')
    students = load_json('students.json')
    pubs = load_json('publications.json')
    awards = load_json('awards.json')['awards']
    service = load_json('service.json')
    teaching = load_json('teaching.json')

    student_names = {s['name'] for s in students}
    selected = select_pubs(pubs)

    pub_items = []
    for p in selected:
        venue = CV_VENUE.get(p['venue'], p['venue'])
        award = f' <span class="award">{esc(p["award"])}</span>' if p.get('award') else ''
        pub_items.append(
            f'<li><span class="pt">{esc(p["title"])}.</span> '
            f'{authors_html(p["authors"], student_names)}. '
            f'<i>{esc(venue)} {p["year"]}</i>.{award}</li>')

    # Merge repeats of the same award, e.g. three Ethereum Academic Awards -> one line.
    merged = {}
    for a in awards:
        label, year = split_year(a)
        merged.setdefault(label, []).append(year)
    award_items = []
    for label, years in merged.items():
        year = ', '.join(sorted(years))
        award_items.append(f'<li><span>{esc(label)}</span><span class="yr">{esc(year)}</span></li>')

    edu_items = ''.join(
        f'<li><span><b>{esc(e["degree"])}</b>, {esc(e["institution"])}</span><span class="yr">{esc(e["year"])}</span></li>'
        for e in profile['education'])

    current = [s['name'] for s in students if not s.get('alumni')]
    alumni = [f'{s["name"]} ({s["placement"]})' for s in students if s.get('alumni')]

    courses = '; '.join(
        f'<b>{keep(c["code"])}</b> {esc(c["title"])}{" (grad)" if c.get("level") == "Graduate" else ""}'
        for c in teaching)

    pc = ', '.join(esc(x) for x in as_list(service['program_committee']))
    homepage = 'fredfeng.github.io'
    scholar = profile['scholar']
    github = profile['github'].rstrip('/').rsplit('/', 1)[-1]

    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{esc(profile["name"])} - CV</title>
<style>
  @page {{ size: Letter; margin: 0.45in 0.55in; }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  :root {{ --fs: {scale}pt; --ink: #0b1220; --text: #1f2937; --muted: #5b6474; --rule: #d6d4ce; --accent: #1d4ed8; }}
  body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; font-size: var(--fs); line-height: 1.32; color: var(--text);
         -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  a {{ color: inherit; text-decoration: none; }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 6pt; border-bottom: 1.4pt solid var(--ink); }}
  h1 {{ font-size: calc(var(--fs) * 2.25); font-weight: 700; letter-spacing: -0.03em; color: var(--ink); line-height: 1.05; }}
  h1 .cn {{ font-weight: 400; color: var(--muted); font-size: 0.6em; margin-left: 5pt; letter-spacing: 0; }}
  .role {{ margin-top: 3pt; color: var(--text); font-size: calc(var(--fs) * 1.08); }}
  .contact {{ text-align: right; color: var(--muted); line-height: 1.45; }}
  .contact b {{ color: var(--ink); font-weight: 500; }}
  section {{ margin-top: calc(var(--fs) * 0.95); }}
  h2 {{ font-size: calc(var(--fs) * 0.82); font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; color: var(--accent);
        border-bottom: 0.6pt solid var(--rule); padding-bottom: 1.5pt; margin-bottom: 3.5pt; }}
  ul {{ list-style: none; }}
  .rows li {{ display: flex; justify-content: space-between; gap: 10pt; }}
  .yr {{ color: var(--muted); white-space: nowrap; font-variant-numeric: tabular-nums; }}
  .cols {{ columns: 2; column-gap: 22pt; }}
  .cols li {{ break-inside: avoid; }}
  .pubs {{ counter-reset: pub; }}
  .pubs li {{ position: relative; padding-left: 19pt; margin-bottom: 2.6pt; counter-increment: pub; }}
  .pubs li::before {{ content: "[" counter(pub) "]"; position: absolute; left: 0; color: var(--muted); font-variant-numeric: tabular-nums; }}
  .pt {{ font-weight: 600; color: var(--ink); }}
  .pubs u {{ text-decoration: underline; text-decoration-color: #9aa3b2; text-underline-offset: 1.5pt; }}
  .award {{ font-weight: 600; color: #a16207; }}
  .note {{ color: var(--muted); font-weight: 400; text-transform: none; letter-spacing: 0; font-size: calc(var(--fs) * 0.95); float: right; }}
  .kv {{ display: grid; grid-template-columns: 74pt 1fr; gap: 2pt 8pt; }}
  .kv dt {{ font-weight: 600; color: var(--ink); }}
  p {{ text-align: left; }}
</style></head>
<body>
<header>
  <div>
    <h1>{esc(profile["name"])}<span class="cn">{esc(profile["name_cn"])}</span></h1>
    <div class="role">{esc(profile["title"])} of {esc(profile["department"])}</div>
    <div class="role">University of California, Santa Barbara</div>
  </div>
  <div class="contact">
    <b><a href="mailto:{profile["email"]}">{esc(profile["email"])}</a></b><br>
    <a href="https://{homepage}">{homepage}</a> &middot; <a href="{profile["github"]}">github.com/{esc(github)}</a> &middot; <a href="{scholar}">Google Scholar</a><br>
    {esc(profile["office"])}
  </div>
</header>

<section>
  <h2>Research</h2>
  <p>Automated reasoning tools at the intersection of programming languages, formal verification, and security.
  Interests: {esc(" · ".join(profile["interests"]))}.</p>
</section>

<section>
  <h2>Education</h2>
  <ul class="rows">{edu_items}</ul>
</section>

<section>
  <h2>Awards &amp; Grants</h2>
  <ul class="rows cols">{"".join(award_items)}</ul>
</section>

<section>
  <h2>Selected Publications <span class="note">{len(selected)} of {len(pubs)} peer-reviewed papers &middot; <u>underline</u> = advised student &middot; full list on Google Scholar</span></h2>
  <ul class="pubs">{"".join(pub_items)}</ul>
</section>

<section>
  <h2>Advising, Teaching &amp; Service</h2>
  <dl class="kv">
    <dt>PhD students</dt><dd>{esc(", ".join(current))}</dd>
    <dt>PhD alumni</dt><dd>{esc("; ".join(alumni))}</dd>
    <dt>Teaching</dt><dd>{courses}</dd>
    <dt>PC member</dt><dd>{pc}</dd>
  </dl>
</section>
</body></html>
'''


def render(html_text, pdf_path):
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False) as f:
        f.write(html_text)
        html_path = f.name
    try:
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                        '--virtual-time-budget=8000', f'--print-to-pdf={os.path.abspath(pdf_path)}',
                        f'file://{html_path}'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        os.unlink(html_path)
    return count_pages(pdf_path)


def count_pages(pdf_path):
    with open(pdf_path, 'rb') as f:
        return len(re.findall(rb'/Type\s*/Page(?!s)', f.read()))


def build():
    # Find the largest base font size (in 0.1pt steps) that still fits on one page.
    lo, hi = 75, 110
    if render(build_html(lo / 10), OUT_PDF) > 1:
        sys.exit(f'{OUT_PDF} runs past one page even at {lo / 10}pt; trim content in build_cv.py.')
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if render(build_html(mid / 10), OUT_PDF) == 1:
            lo = mid
        else:
            hi = mid - 1
    render(build_html(lo / 10), OUT_PDF)
    print(f'Built {OUT_PDF} (1 page, {lo / 10}pt base font).')


if __name__ == '__main__':
    build()
