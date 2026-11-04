#!/usr/bin/env python3
"""Build script for Yu Feng's academic homepage.
Edit JSON files in data/ then run: python3 build.py
"""
import html as _html
import json
import os
import re
from collections import defaultdict
from datetime import date


def load_json(filename):
    with open(os.path.join('data', filename)) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Venues: short label + research area (used for the badge color and filters)
# ---------------------------------------------------------------------------
VENUE_SHORT = {
    'IEEE Security & Privacy (Oakland)': 'S&P',
    'USENIX Security': 'USENIX',
    'PVLDB': 'VLDB',
}
VENUE_AREA = {
    'PLDI': 'pl', 'POPL': 'pl', 'OOPSLA': 'pl', 'CAV': 'pl', 'APLAS': 'pl', 'ASPLOS': 'pl',
    'CCS': 'sec', 'IEEE Security & Privacy (Oakland)': 'sec', 'USENIX Security': 'sec',
    'NDSS': 'sec', 'SBC': 'sec',
    'ASE': 'se', 'FSE': 'se', 'ICSE': 'se', 'ISSTA': 'se',
}
AREA_LABEL = {'pl': 'PL & Verification', 'sec': 'Security', 'se': 'Software Eng.', 'other': 'Other'}

SELF_NAME = 'Yu Feng'


def has_url(item):
    return bool(item.get('url')) and item['url'] != '#'


def esc_attr(s):
    return _html.escape(s, quote=True)


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------
def build_education(education):
    return '\n'.join(f'''
            <li><span class="edu-degree">{ed["degree"]}</span><span class="edu-meta">{ed["institution"]} &middot; {ed["year"]}</span></li>'''
                     for ed in education)


def build_interests(interests):
    return '\n'.join(f'<li>{i}</li>' for i in interests)


def build_students(students):
    cards = []
    for s in students:
        initials = ''.join(w[0] for w in s['name'].split()[:2])
        if has_url(s):
            open_tag = f'<a class="student" href="{s["url"]}" target="_blank" rel="noopener">'
            close_tag = '<i class="fa-solid fa-arrow-up-right-from-square student-ext"></i></a>'
        else:
            open_tag, close_tag = '<div class="student">', '</div>'
        cards.append(f'''
        {open_tag}
          <span class="student-avatar">{initials}</span>
          <span class="student-text"><span class="student-name">{s["name"]}</span><span class="student-role">{s["role"]} student</span></span>
          {close_tag}''')
    return '\n'.join(cards)


def build_alumni(alumni):
    cards = []
    for s in alumni:
        initials = ''.join(w[0] for w in s['name'].split()[:2])
        name = f'<a href="{s["url"]}" target="_blank" rel="noopener">{s["name"]}</a>' if has_url(s) else s['name']
        place = s.get('placement', '')
        if place and s.get('placement_url'):
            place = f'<a href="{s["placement_url"]}" target="_blank" rel="noopener">{place}</a>'
        cards.append(f'''
        <div class="student alum">
          <span class="student-avatar">{initials}</span>
          <span class="student-text"><span class="student-name">{name}</span><span class="student-role">{s["role"]} &rarr; {place}</span></span>
        </div>''')
    return '\n'.join(cards)


def build_teaching(courses):
    cards = []
    for c in courses:
        cards.append(f'''
        <a class="course" href="{c["url"]}" target="_blank" rel="noopener">
          <div class="course-top"><span class="course-code">{c["code"]}</span><span class="course-level">{c["level"]}</span></div>
          <h3 class="course-title">{c["title"]}</h3>
          <p class="course-desc">{c["description"]}</p>
        </a>''')
    return '\n'.join(cards)


def format_authors(authors):
    names = [a.strip() for a in authors.split(',')]
    return ', '.join(f'<span class="me">{n}</span>' if n == SELF_NAME else n for n in names)


def build_pub_item(p):
    venue = p['venue']
    short = VENUE_SHORT.get(venue, venue)
    area = VENUE_AREA.get(venue, 'other')
    yy = str(p['year'])[-2:]

    title = p['title']
    if has_url(p):
        title_html = f'<a href="{p["url"]}" target="_blank" rel="noopener">{title}</a>'
        link_html = f'<a class="pub-link" href="{p["url"]}" target="_blank" rel="noopener"><i class="fa-regular fa-file-pdf"></i> Paper</a>'
    else:
        title_html = title
        link_html = ''

    award_html = ''
    if p.get('award'):
        award_html = f'<span class="pub-award"><i class="fa-solid fa-trophy"></i> {p["award"]}</span>'

    meta = f'<span class="pub-meta">{award_html}{link_html}</span>' if (award_html or link_html) else ''

    search_text = f'{title} {p["authors"]} {venue} {short} {p["year"]}'.lower()
    return f'''
          <li class="pub" data-area="{area}" data-award="{1 if p.get("award") else 0}" data-search="{esc_attr(search_text)}">
            <span class="venue venue-{area}" title="{esc_attr(venue)} {p["year"]}">{_html.escape(short)}&thinsp;&rsquo;{yy}</span>
            <div class="pub-body">
              <div class="pub-title">{title_html}</div>
              <div class="pub-authors">{format_authors(p["authors"])}{meta}</div>
            </div>
          </li>'''


def build_publications(pubs):
    by_year = defaultdict(list)
    for p in pubs:
        by_year[p['year']].append(p)

    groups = []
    for year in sorted(by_year, reverse=True):
        items = ''.join(build_pub_item(p) for p in by_year[year])
        groups.append(f'''
        <div class="pub-year" data-year="{year}">
          <div class="pub-year-label">{year}</div>
          <ol class="pub-list">{items}
          </ol>
        </div>''')
    return '\n'.join(groups)


def build_pub_filters(pubs):
    counts = defaultdict(int)
    for p in pubs:
        counts[VENUE_AREA.get(p['venue'], 'other')] += 1
    n_award = sum(1 for p in pubs if p.get('award'))
    chips = [f'<button class="chip active" data-filter="all">All <span>{len(pubs)}</span></button>']
    for key in ('pl', 'sec', 'se'):
        chips.append(f'<button class="chip" data-filter="{key}"><i class="dot venue-{key}"></i>{AREA_LABEL[key]} <span>{counts[key]}</span></button>')
    chips.append(f'<button class="chip" data-filter="award"><i class="fa-solid fa-trophy"></i> Awards <span>{n_award}</span></button>')
    return '\n            '.join(chips)


def split_year(text):
    """'ACM SIGPLAN Distinguished Paper Award, PLDI 2022' -> (label, '2022')."""
    m = re.match(r'^(.*?),?\s*((?:\w+\s)?\d{4}(?:\s*-\s*\d{4})?)$', text)
    if not m:
        return text, ''
    label, tail = m.group(1), m.group(2)
    year = re.search(r'\d{4}(?:\s*-\s*\d{4})?', tail).group(0)
    prefix = tail[:tail.find(year)].strip()
    if prefix:
        label = f'{label}, {prefix}'
    return label, year.replace('-', '–')


def build_awards(awards):
    items = []
    for a in awards:
        label, year = split_year(a)
        is_paper = 'Paper Award' in a
        is_grant = any(k in a for k in ('DARPA', 'NSF', 'Google', 'Ethereum'))
        icon = 'fa-trophy' if is_paper else ('fa-flask' if is_grant else 'fa-award')
        items.append(f'<li><i class="fa-solid {icon}"></i><span class="award-label">{label}</span><span class="award-year">{year}</span></li>')
    return '\n          '.join(items)


def as_list(v):
    return [x.strip() for x in v.split(',')] if isinstance(v, str) else v


def build_service(service):
    def chips(items):
        return ''.join(f'<li>{_html.escape(x)}</li>' for x in items)
    return f'''
        <div class="service-row">
          <h3>Program Committee</h3>
          <ul class="tags">{chips(as_list(service["program_committee"]))}</ul>
        </div>'''


# ---------------------------------------------------------------------------
# Structured data (SEO)
# ---------------------------------------------------------------------------
def build_jsonld_person(profile):
    person = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": profile["name"],
        "alternateName": profile["name_cn"],
        "jobTitle": profile["title"],
        "url": "https://fredfeng.github.io/",
        "email": f'mailto:{profile["email"]}',
        "image": "https://fredfeng.github.io/img/me.jpg",
        "affiliation": {
            "@type": "Organization",
            "name": profile["university"],
            "department": {"@type": "Organization", "name": profile["department"]},
            "url": profile["university_url"]
        },
        "sameAs": [profile["scholar"], profile["github"], profile["twitter"]],
        "alumniOf": [
            {"@type": "CollegeOrUniversity", "name": "University of Texas at Austin"},
            {"@type": "CollegeOrUniversity", "name": "Beihang University"}
        ],
        "knowsAbout": profile["interests"],
        "description": f'{profile["name"]} is an {profile["title"].lower()} in {profile["department"]} at {profile["university"]}. Research focuses on programming languages, formal verification, security, program synthesis, zero-knowledge proofs, and AI agent safety.'
    }
    return json.dumps(person, indent=2, ensure_ascii=False)


def build_jsonld_publications(pubs):
    articles = []
    for p in pubs[:10]:
        article = {
            "@context": "https://schema.org",
            "@type": "ScholarlyArticle",
            "name": p["title"],
            "author": [{"@type": "Person", "name": a.strip()} for a in p["authors"].split(",")],
            "datePublished": str(p["year"]),
            "isPartOf": {"@type": "PublicationEvent", "name": p["venue"]}
        }
        if has_url(p):
            url = p["url"]
            if url.startswith("/"):
                url = "https://fredfeng.github.io" + url
            article["url"] = url
        if p.get("award"):
            article["award"] = p["award"]
        articles.append(article)
    return json.dumps(articles, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Styles and scripts (plain strings, so no brace escaping is needed)
# ---------------------------------------------------------------------------
CSS = r'''
    :root {
      --bg: #fafaf9;
      --surface: #ffffff;
      --surface-2: #f4f4f2;
      --ink: #0b1220;
      --text: #1f2937;
      --muted: #5b6474;
      --faint: #8b93a1;
      --line: #e7e6e2;
      --line-strong: #d6d4ce;
      --accent: #1d4ed8;
      --accent-soft: rgba(29, 78, 216, 0.08);
      --gold: #b7791f;
      --gold-soft: rgba(217, 160, 40, 0.12);
      --pl: #2563eb;   --pl-bg: rgba(37, 99, 235, 0.09);
      --sec: #dc2626;  --sec-bg: rgba(220, 38, 38, 0.08);
      --se: #059669;   --se-bg: rgba(5, 150, 105, 0.09);
      --other: #7c3aed; --other-bg: rgba(124, 58, 237, 0.09);
      --hero-grid: rgba(15, 23, 42, 0.05);
      --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      --mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
      --max: 980px;
      --nav-h: 56px;
      --radius: 10px;
    }
    :root[data-theme="dark"] {
      --bg: #0b0d12;
      --surface: #12151c;
      --surface-2: #171b23;
      --ink: #f3f4f6;
      --text: #d6dae1;
      --muted: #9aa3b2;
      --faint: #6b7383;
      --line: #222733;
      --line-strong: #2e3442;
      --accent: #7aa2ff;
      --accent-soft: rgba(122, 162, 255, 0.12);
      --gold: #f0b84a;
      --gold-soft: rgba(240, 184, 74, 0.12);
      --pl: #7aa2ff;   --pl-bg: rgba(122, 162, 255, 0.13);
      --sec: #ff7b7b;  --sec-bg: rgba(255, 123, 123, 0.12);
      --se: #4fd1a5;   --se-bg: rgba(79, 209, 165, 0.12);
      --other: #b79bff; --other-bg: rgba(183, 155, 255, 0.13);
      --hero-grid: rgba(255, 255, 255, 0.04);
    }
    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) {
        --bg: #0b0d12;
        --surface: #12151c;
        --surface-2: #171b23;
        --ink: #f3f4f6;
        --text: #d6dae1;
        --muted: #9aa3b2;
        --faint: #6b7383;
        --line: #222733;
        --line-strong: #2e3442;
        --accent: #7aa2ff;
        --accent-soft: rgba(122, 162, 255, 0.12);
        --gold: #f0b84a;
        --gold-soft: rgba(240, 184, 74, 0.12);
        --pl: #7aa2ff;   --pl-bg: rgba(122, 162, 255, 0.13);
        --sec: #ff7b7b;  --sec-bg: rgba(255, 123, 123, 0.12);
        --se: #4fd1a5;   --se-bg: rgba(79, 209, 165, 0.12);
        --other: #b79bff; --other-bg: rgba(183, 155, 255, 0.13);
        --hero-grid: rgba(255, 255, 255, 0.04);
      }
    }

    *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }
    html { scroll-behavior: smooth; scroll-padding-top: calc(var(--nav-h) + 12px); }
    body {
      font-family: var(--font);
      font-size: 15.5px;
      line-height: 1.6;
      color: var(--text);
      background: var(--bg);
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
      font-feature-settings: "cv11", "ss01";
    }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; text-underline-offset: 3px; }
    .container { max-width: var(--max); margin: 0 auto; padding: 0 24px; }

    /* ---- Nav ---- */
    .nav {
      position: sticky; top: 0; z-index: 100;
      height: var(--nav-h);
      background: color-mix(in srgb, var(--bg) 82%, transparent);
      backdrop-filter: saturate(180%) blur(14px);
      -webkit-backdrop-filter: saturate(180%) blur(14px);
      border-bottom: 1px solid var(--line);
    }
    .nav-inner { height: 100%; display: flex; align-items: center; justify-content: space-between; gap: 16px; }
    .brand { color: var(--ink); font-weight: 650; letter-spacing: -0.01em; font-size: 15px; display: flex; align-items: center; gap: 10px; }
    .brand:hover { text-decoration: none; }
    .brand-mark {
      width: 26px; height: 26px; border-radius: 7px;
      background: var(--ink); color: var(--bg);
      display: grid; place-items: center;
      font-family: var(--mono); font-size: 12px; font-weight: 700;
    }
    .nav-links { display: flex; align-items: center; gap: 2px; list-style: none; }
    .nav-links a {
      display: block; padding: 6px 10px; border-radius: 7px;
      color: var(--muted); font-size: 13.5px; font-weight: 500;
    }
    .nav-links a:hover, .nav-links a.active { color: var(--ink); background: var(--surface-2); text-decoration: none; }
    .icon-btn {
      width: 34px; height: 34px; border-radius: 8px;
      border: 1px solid var(--line); background: var(--surface);
      color: var(--muted); cursor: pointer; display: grid; place-items: center; font-size: 14px;
    }
    .icon-btn:hover { color: var(--ink); border-color: var(--line-strong); }
    .nav-right { display: flex; align-items: center; gap: 8px; }
    .menu-btn { display: none; }

    /* ---- Hero ---- */
    .hero {
      position: relative;
      padding: 56px 0 44px;
      border-bottom: 1px solid var(--line);
      background-image:
        linear-gradient(var(--hero-grid) 1px, transparent 1px),
        linear-gradient(90deg, var(--hero-grid) 1px, transparent 1px);
      background-size: 28px 28px;
      background-position: -1px -1px;
    }
    .hero::after {
      content: ""; position: absolute; inset: 0; pointer-events: none;
      background: radial-gradient(ellipse at 20% 0%, transparent 40%, var(--bg) 85%);
    }
    .hero .container { position: relative; z-index: 1; }
    .hero-head { display: grid; grid-template-columns: 148px 1fr; gap: 32px; align-items: center; }
    .hero-photo {
      width: 148px; height: 148px; border-radius: 18px; object-fit: cover;
      border: 1px solid var(--line-strong);
      box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 12px 32px -12px rgba(15,23,42,.35);
    }
    .eyebrow {
      font-family: var(--mono); font-size: 12px; color: var(--muted);
      letter-spacing: 0.02em; margin-bottom: 6px;
    }
    .eyebrow .pulse {
      display: inline-block; width: 7px; height: 7px; border-radius: 50%;
      background: var(--se); margin-right: 8px; vertical-align: 1px;
      box-shadow: 0 0 0 0 var(--se); animation: pulse 2.4s infinite;
    }
    @keyframes pulse {
      0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--se) 55%, transparent); }
      70% { box-shadow: 0 0 0 8px transparent; }
      100% { box-shadow: 0 0 0 0 transparent; }
    }
    .hero-name { font-size: 40px; line-height: 1.1; font-weight: 750; letter-spacing: -0.035em; color: var(--ink); }
    .hero-name .cn { font-weight: 400; color: var(--faint); font-size: 26px; letter-spacing: 0; margin-left: 10px; }
    .hero-role { margin-top: 8px; color: var(--muted); font-size: 16px; }
    .hero-role a { color: var(--text); font-weight: 500; }
    .hero-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
    .btn {
      display: inline-flex; align-items: center; gap: 7px;
      height: 32px; padding: 0 12px; border-radius: 8px;
      border: 1px solid var(--line-strong); background: var(--surface);
      color: var(--text); font-size: 13px; font-weight: 500;
      transition: border-color .15s, transform .15s, background .15s;
    }
    .btn:hover { text-decoration: none; border-color: var(--ink); transform: translateY(-1px); }
    .btn i { font-size: 13px; color: var(--muted); }
    .btn-primary { background: var(--ink); color: var(--bg); border-color: var(--ink); }
    .btn-primary i { color: var(--bg); opacity: .8; }

    .hero-body { display: grid; grid-template-columns: 1fr 268px; gap: 40px; margin-top: 32px; }
    .bio p { margin-bottom: 12px; color: var(--text); }
    .bio p:last-child { margin-bottom: 0; }
    .bio b { color: var(--ink); font-weight: 600; }
    .side-card {
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 16px 18px;
    }
    .side-card + .side-card { margin-top: 12px; }
    .side-card h3, .label {
      font-family: var(--mono); font-size: 11px; font-weight: 500; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--faint); margin-bottom: 10px;
    }
    .interest-list { list-style: none; display: flex; flex-wrap: wrap; gap: 6px; }
    .interest-list li {
      font-size: 12.5px; padding: 3px 9px; border-radius: 999px;
      background: var(--surface-2); border: 1px solid var(--line); color: var(--text);
    }
    .edu-list { list-style: none; }
    .edu-list li { display: flex; flex-direction: column; padding: 4px 0; }
    .edu-list li + li { border-top: 1px dashed var(--line); margin-top: 4px; padding-top: 8px; }
    .edu-degree { font-size: 13.5px; font-weight: 600; color: var(--ink); }
    .edu-meta { font-size: 12.5px; color: var(--muted); }


    /* ---- Sections ---- */
    .section { padding: 48px 0; border-bottom: 1px solid var(--line); }
    .section-head { display: flex; align-items: baseline; justify-content: space-between; gap: 16px; margin-bottom: 20px; flex-wrap: wrap; }
    .section-title { font-size: 22px; font-weight: 700; letter-spacing: -0.025em; color: var(--ink); display: flex; align-items: baseline; gap: 10px; }
    .section-title .num { font-family: var(--mono); font-size: 12px; color: var(--faint); font-weight: 500; letter-spacing: 0; }
    .section-sub { font-size: 13.5px; color: var(--muted); }

    /* ---- Students ---- */
    .students { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 10px; }
    .student {
      display: flex; align-items: center; gap: 12px;
      padding: 10px 12px; border-radius: var(--radius);
      background: var(--surface); border: 1px solid var(--line); color: var(--text);
      transition: border-color .15s, transform .15s;
    }
    a.student:hover { text-decoration: none; border-color: var(--line-strong); transform: translateY(-1px); }
    .student-avatar {
      width: 34px; height: 34px; border-radius: 9px; flex-shrink: 0;
      display: grid; place-items: center;
      font-family: var(--mono); font-size: 12px; font-weight: 600;
      background: var(--accent-soft); color: var(--accent);
    }
    .student-text { display: flex; flex-direction: column; line-height: 1.3; min-width: 0; }
    .student-name { font-weight: 600; font-size: 14px; color: var(--ink); }
    .student-role { font-size: 12px; color: var(--muted); }
    .group-sub {
      font-family: var(--mono); font-size: 11px; font-weight: 500; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--faint); margin: 0 0 8px;
    }
    .students + .group-sub { margin-top: 18px; }
    .students.alumni { grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
    .alum .student-avatar { background: var(--se-bg); color: var(--se); }
    .alum .student-name a { color: var(--ink); }
    .alum .student-role a { color: var(--accent); }
    .student-ext { margin-left: auto; font-size: 11px; color: var(--faint); }

    /* ---- Teaching ---- */
    .courses { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
    .course {
      display: block; padding: 16px 18px; border-radius: var(--radius);
      background: var(--surface); border: 1px solid var(--line); color: var(--text);
      transition: border-color .15s, transform .15s;
    }
    .course:hover { text-decoration: none; border-color: var(--line-strong); transform: translateY(-1px); }
    .course-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    .course-code { font-family: var(--mono); font-size: 12px; font-weight: 600; color: var(--accent); }
    .course-level { font-size: 11.5px; color: var(--faint); }
    .course-title { font-size: 15px; font-weight: 650; color: var(--ink); line-height: 1.35; margin-bottom: 6px; letter-spacing: -0.01em; }
    .course-desc { font-size: 13px; color: var(--muted); line-height: 1.55; }

    /* ---- Publications ---- */
    .pub-tools { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin-bottom: 18px; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip {
      display: inline-flex; align-items: center; gap: 6px;
      height: 30px; padding: 0 11px; border-radius: 999px;
      border: 1px solid var(--line); background: var(--surface);
      font: inherit; font-size: 12.5px; font-weight: 500; color: var(--muted); cursor: pointer;
    }
    .chip span { font-family: var(--mono); font-size: 11px; color: var(--faint); }
    .chip:hover { border-color: var(--line-strong); color: var(--ink); }
    .chip.active { background: var(--ink); border-color: var(--ink); color: var(--bg); }
    .chip.active span { color: var(--bg); opacity: .65; }
    .chip .fa-trophy { color: var(--gold); font-size: 11px; }
    .chip.active .fa-trophy { color: var(--bg); }
    .dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; background: currentColor; }
    .dot.venue-pl { color: var(--pl); } .dot.venue-sec { color: var(--sec); } .dot.venue-se { color: var(--se); }
    .search {
      position: relative; flex: 0 1 240px;
    }
    .search i { position: absolute; left: 11px; top: 50%; transform: translateY(-50%); font-size: 12px; color: var(--faint); }
    .search input {
      width: 100%; height: 32px; padding: 0 12px 0 31px; border-radius: 8px;
      border: 1px solid var(--line); background: var(--surface); color: var(--text);
      font: inherit; font-size: 13px; outline: none;
    }
    .search input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }

    .pub-year { display: grid; grid-template-columns: 64px 1fr; gap: 0 16px; border-top: 1px solid var(--line); }
    .pub-year:first-of-type { border-top: none; }
    .pub-year-label {
      font-family: var(--mono); font-size: 13px; font-weight: 600; color: var(--faint);
      padding-top: 13px; position: sticky; top: calc(var(--nav-h) + 8px); align-self: start;
    }
    .pub-list { list-style: none; }
    .pub {
      display: grid; grid-template-columns: 88px 1fr; gap: 14px;
      padding: 11px 10px; margin: 0 -10px; border-radius: 8px;
      transition: background .12s;
    }
    .pub:hover { background: var(--surface); box-shadow: inset 0 0 0 1px var(--line); }
    .pub + .pub { margin-top: 1px; }
    .venue {
      align-self: start; margin-top: 2px;
      font-family: var(--mono); font-size: 11px; font-weight: 600; line-height: 1;
      padding: 5px 0; border-radius: 5px; text-align: center; white-space: nowrap;
      letter-spacing: -0.01em;
    }
    .venue-pl { color: var(--pl); background: var(--pl-bg); }
    .venue-sec { color: var(--sec); background: var(--sec-bg); }
    .venue-se { color: var(--se); background: var(--se-bg); }
    .venue-other { color: var(--other); background: var(--other-bg); }
    .pub-title { font-weight: 600; font-size: 14.5px; line-height: 1.4; color: var(--ink); letter-spacing: -0.005em; }
    .pub-title a { color: inherit; }
    .pub-title a:hover { color: var(--accent); }
    .pub-authors { font-size: 13px; color: var(--muted); margin-top: 2px; line-height: 1.5; }
    .pub-authors .me { color: var(--ink); font-weight: 600; }
    .pub-meta { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; margin-left: 10px; vertical-align: 1px; }
    .pub-award {
      display: inline-flex; align-items: center; gap: 5px;
      font-size: 11px; font-weight: 600; color: var(--gold); line-height: 1.5;
      background: var(--gold-soft); padding: 0 7px; border-radius: 5px;
    }
    .pub-award i { font-size: 10px; }
    .pub-link { font-size: 12px; font-weight: 500; color: var(--muted); display: inline-flex; align-items: center; gap: 5px; }
    .pub-link:hover { color: var(--accent); }
    .pub-empty { display: none; padding: 24px 0; color: var(--muted); font-size: 14px; text-align: center; }
    .pub.hide, .pub-year.hide { display: none; }

    /* ---- Awards ---- */
    .awards { list-style: none; display: grid; grid-template-columns: 1fr 1fr; gap: 0 32px; }
    .awards li {
      display: grid; grid-template-columns: 18px 1fr auto; gap: 10px; align-items: baseline;
      padding: 9px 0; border-bottom: 1px solid var(--line); font-size: 14px;
    }
    .awards i { font-size: 12px; color: var(--faint); text-align: center; }
    .awards .fa-trophy { color: var(--gold); }
    .award-label { color: var(--text); }
    .award-year { font-family: var(--mono); font-size: 12px; color: var(--faint); white-space: nowrap; }

    /* ---- Service ---- */
    .service-row { display: grid; grid-template-columns: 160px 1fr; gap: 16px; padding: 12px 0; }
    .service-row + .service-row { border-top: 1px solid var(--line); }
    .service-row h3 { font-size: 14px; font-weight: 600; color: var(--ink); padding-top: 3px; }
    .tags { list-style: none; display: flex; flex-wrap: wrap; gap: 6px; }
    .tags li {
      font-family: var(--mono); font-size: 11.5px; color: var(--text);
      padding: 3px 8px; border-radius: 5px; background: var(--surface); border: 1px solid var(--line);
    }

    /* ---- Footer / contact ---- */
    .footer { padding: 40px 0 32px; }
    .contact { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
    .contact-item {
      display: flex; flex-direction: column; gap: 2px; padding: 12px 14px;
      border-radius: var(--radius); background: var(--surface); border: 1px solid var(--line);
      color: var(--text); min-width: 0;
    }
    a.contact-item:hover { text-decoration: none; border-color: var(--line-strong); }
    .contact-item .label { margin-bottom: 2px; }
    .contact-item .value { font-size: 13.5px; font-weight: 500; color: var(--ink); overflow-wrap: anywhere; }
    .copyright { margin-top: 28px; font-size: 12.5px; color: var(--faint); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }

    /* ---- Responsive ---- */
    @media (max-width: 860px) {
      .hero-body { grid-template-columns: 1fr; gap: 20px; }
      .side { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
      .side-card + .side-card { margin-top: 0; }
      .courses { grid-template-columns: 1fr; }
      .contact { grid-template-columns: 1fr 1fr; }
    }
    @media (max-width: 720px) {
      .menu-btn { display: grid; }
      .nav-links {
        position: absolute; top: var(--nav-h); left: 0; right: 0;
        flex-direction: column; align-items: stretch; gap: 0; padding: 8px 16px 12px;
        background: var(--bg); border-bottom: 1px solid var(--line);
        display: none;
      }
      .nav-links.open { display: flex; }
      .nav-links a { padding: 10px 8px; font-size: 15px; }
      .hero { padding: 36px 0 32px; }
      .hero-head { grid-template-columns: 1fr; gap: 18px; }
      .hero-photo { width: 104px; height: 104px; border-radius: 14px; }
      .hero-name { font-size: 32px; }
      .hero-name .cn { font-size: 20px; }
      .side { grid-template-columns: 1fr; }
      .section { padding: 36px 0; }
      .pub-year { grid-template-columns: 1fr; }
      .pub-year-label { position: static; padding: 14px 0 2px; }
      .pub { grid-template-columns: 1fr; gap: 6px; }
      .venue { justify-self: start; padding: 4px 7px; }
      .search { flex: 1 1 100%; }
      .awards { grid-template-columns: 1fr; }
      .service-row { grid-template-columns: 1fr; gap: 8px; }
      .contact { grid-template-columns: 1fr; }
    }
    @media (prefers-reduced-motion: reduce) {
      * { transition: none !important; animation: none !important; }
      html { scroll-behavior: auto; }
    }
'''

JS = r'''
    (function () {
      // Theme toggle (remembered per browser)
      var root = document.documentElement;
      var btn = document.getElementById('themeBtn');
      function isDark() {
        var t = root.getAttribute('data-theme');
        if (t) return t === 'dark';
        return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
      }
      function syncIcon() { btn.innerHTML = isDark() ? '<i class="fa-solid fa-sun"></i>' : '<i class="fa-solid fa-moon"></i>'; }
      syncIcon();
      btn.addEventListener('click', function () {
        var next = isDark() ? 'light' : 'dark';
        root.setAttribute('data-theme', next);
        try { localStorage.setItem('theme', next); } catch (e) {}
        syncIcon();
      });

      // Mobile menu
      var menuBtn = document.getElementById('menuBtn');
      var links = document.getElementById('navLinks');
      menuBtn.addEventListener('click', function () { links.classList.toggle('open'); });
      links.querySelectorAll('a').forEach(function (a) {
        a.addEventListener('click', function () { links.classList.remove('open'); });
      });

      // Highlight current section in nav
      var navAs = Array.prototype.slice.call(links.querySelectorAll('a'));
      var sections = navAs.map(function (a) { return document.querySelector(a.getAttribute('href')); });
      if ('IntersectionObserver' in window) {
        var io = new IntersectionObserver(function (entries) {
          entries.forEach(function (e) {
            if (e.isIntersecting) {
              navAs.forEach(function (a) { a.classList.toggle('active', a.getAttribute('href') === '#' + e.target.id); });
            }
          });
        }, { rootMargin: '-45% 0px -50% 0px' });
        sections.forEach(function (s) { if (s) io.observe(s); });
      }

      // Publication filters + search
      var filter = 'all', query = '';
      var chips = document.querySelectorAll('.chip');
      var input = document.getElementById('pubSearch');
      var pubs = document.querySelectorAll('.pub');
      var years = document.querySelectorAll('.pub-year');
      var empty = document.getElementById('pubEmpty');
      function apply() {
        var shown = 0;
        pubs.forEach(function (p) {
          var okF = filter === 'all' || (filter === 'award' ? p.dataset.award === '1' : p.dataset.area === filter);
          var okQ = !query || p.dataset.search.indexOf(query) !== -1;
          var ok = okF && okQ;
          p.classList.toggle('hide', !ok);
          if (ok) shown++;
        });
        years.forEach(function (y) { y.classList.toggle('hide', !y.querySelector('.pub:not(.hide)')); });
        empty.style.display = shown ? 'none' : 'block';
      }
      chips.forEach(function (c) {
        c.addEventListener('click', function () {
          chips.forEach(function (x) { x.classList.remove('active'); });
          c.classList.add('active');
          filter = c.dataset.filter;
          apply();
        });
      });
      input.addEventListener('input', function () { query = input.value.trim().toLowerCase(); apply(); });
    })();
'''

# Applied before first paint so the saved theme never flashes.
THEME_BOOT = '''(function(){try{var t=localStorage.getItem('theme');if(t)document.documentElement.setAttribute('data-theme',t);}catch(e){}})();'''


def build():
    profile = load_json('profile.json')
    students = load_json('students.json')
    pubs = load_json('publications.json')
    awards = load_json('awards.json')
    service = load_json('service.json')
    teaching = load_json('teaching.json')

    education_html = build_education(profile['education'])
    interests_html = build_interests(profile['interests'])
    current = [x for x in students if not x.get('alumni')]
    alumni = [x for x in students if x.get('alumni')]
    students_html = build_students(current)
    alumni_html = build_alumni(alumni)
    alumni_block = f'''
      <div class="group-sub">Alumni</div>
      <div class="students alumni">{alumni_html}
      </div>''' if alumni else ''
    teaching_html = build_teaching(teaching)
    pubs_html = build_publications(pubs)
    filters_html = build_pub_filters(pubs)
    awards_html = build_awards(awards['awards'])
    service_html = build_service(service)
    jsonld_person = build_jsonld_person(profile)
    jsonld_pubs = build_jsonld_publications(pubs)

    first_year = min(p['year'] for p in pubs)
    this_year = date.today().year

    keywords = ", ".join(profile["interests"]) + ", formal verification, smart contracts, DeFi security, zero-knowledge proofs, compiler, UC Santa Barbara, UCSB, computer science"
    twitter_handle = profile["twitter"].rstrip('/').rsplit('/', 1)[-1]
    github_handle = profile["github"].rstrip('/').rsplit('/', 1)[-1]
    recruiting = f'<p>{profile["recruiting"]}</p>' if profile.get("recruiting") else ''

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{profile["name"]} ({profile["name_cn"]}) - {profile["title"]} of {profile["department"]} at {profile["university"]}. Research in programming languages, formal verification, security, program synthesis, zero-knowledge proofs, and AI agent safety.">
  <meta name="author" content="{profile["name"]}">
  <meta name="keywords" content="{keywords}">
  <meta name="robots" content="index, follow">
  <meta name="color-scheme" content="light dark">
  <link rel="canonical" href="https://fredfeng.github.io/">

  <meta property="og:site_name" content="{profile["name"]} ({profile["name_cn"]})">
  <meta property="og:url" content="https://fredfeng.github.io/">
  <meta property="og:title" content="{profile["name"]} ({profile["name_cn"]})">
  <meta property="og:description" content="{profile["title"]} of {profile["department"]} at {profile["university"]}. Research in programming languages, formal verification, security, and AI agent safety.">
  <meta property="og:locale" content="en-us">
  <meta property="og:type" content="website">
  <meta property="og:image" content="https://fredfeng.github.io/img/me.jpg">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@{twitter_handle}">
  <meta name="twitter:creator" content="@{twitter_handle}">
  <meta name="twitter:title" content="{profile["name"]} ({profile["name_cn"]}) - {profile["title"]}, {profile["university"]}">
  <meta name="twitter:description" content="{profile["title"]} of {profile["department"]} at {profile["university"]}. Research in programming languages, formal verification, security, and AI agent safety.">
  <meta name="twitter:image" content="https://fredfeng.github.io/img/me.jpg">

  <script type="application/ld+json">
{jsonld_person}
  </script>
  <script type="application/ld+json">
{jsonld_pubs}
  </script>

  <title>{profile["name"]} ({profile["name_cn"]})</title>
  <script>{THEME_BOOT}</script>

  <link rel="icon" type="image/png" href="/img/icon.png">
  <link rel="apple-touch-icon" type="image/png" href="/img/icon.png">

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;650;700;750&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css" integrity="sha512-DTOQO9RWCH3ppGqcWaEA1BIZOC6xxalwEsw9c2QQeAIftl+Vegovlnee1c9QX4TctnWMn13TZye+giMm8e2LwA==" crossorigin="anonymous" referrerpolicy="no-referrer">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/academicons/1.9.4/css/academicons.min.css" integrity="sha512-IW0nhlW5MgNydsXJO40En2EoCkTTjZhI3yuODrZIc8cQ4h1XcF53PsqDHa09NqnkXuIe0Oiyyj171BqZFwISBw==" crossorigin="anonymous" referrerpolicy="no-referrer">

  <style>{CSS}  </style>
</head>
<body>

  <nav class="nav" aria-label="Main navigation">
    <div class="container nav-inner">
      <a href="#about" class="brand"><span class="brand-mark">YF</span>{profile["name"]}</a>
      <div class="nav-right">
        <ul class="nav-links" id="navLinks">
          <li><a href="#about">About</a></li>
          <li><a href="#students">Group</a></li>
          <li><a href="#teaching">Teaching</a></li>
          <li><a href="#publications">Publications</a></li>
          <li><a href="#awards">Awards</a></li>
          <li><a href="#service">Service</a></li>
          <li><a href="#contact">Contact</a></li>
        </ul>
        <button class="icon-btn" id="themeBtn" aria-label="Toggle dark mode"><i class="fa-solid fa-moon"></i></button>
        <button class="icon-btn menu-btn" id="menuBtn" aria-label="Toggle navigation"><i class="fa-solid fa-bars"></i></button>
      </div>
    </div>
  </nav>

  <main>
  <header class="hero" id="about" aria-label="About {profile["name"]}">
    <div class="container">
      <div class="hero-head">
        <img src="{profile["photo"]}" alt="Portrait of {profile["name"]}" class="hero-photo" width="148" height="148">
        <div>
          <div class="eyebrow"><span class="pulse"></span>PL &middot; Formal Methods &middot; Security</div>
          <h1 class="hero-name">{profile["name"]}<span class="cn" lang="zh">{profile["name_cn"]}</span></h1>
          <p class="hero-role">{profile["title"]} of {profile["department"]}, <a href="{profile["university_url"]}" target="_blank" rel="noopener">{profile["university"]}</a></p>
          <div class="hero-actions">
            <a class="btn btn-primary" href="mailto:{profile["email"]}"><i class="fa-solid fa-envelope"></i> Email</a>
            <a class="btn" href="/cv.pdf" target="_blank" rel="noopener"><i class="fa-regular fa-file-lines"></i> CV</a>
            <a class="btn" href="{profile["scholar"]}" target="_blank" rel="noopener"><i class="ai ai-google-scholar"></i> Scholar</a>
            <a class="btn" href="{profile["github"]}" target="_blank" rel="noopener"><i class="fa-brands fa-github"></i> GitHub</a>
            <a class="btn" href="{profile["twitter"]}" target="_blank" rel="noopener"><i class="fa-brands fa-x-twitter"></i> {twitter_handle}</a>
          </div>
        </div>
      </div>

      <div class="hero-body">
        <div class="bio">
          <p>{profile["bio"]}</p>
          <p>{profile["research"]}</p>
          {recruiting}
        </div>
        <aside class="side">
          <div class="side-card">
            <h3>Research Interests</h3>
            <ul class="interest-list">
              {interests_html}
            </ul>
          </div>
          <div class="side-card">
            <h3>Education</h3>
            <ul class="edu-list">{education_html}
            </ul>
          </div>
        </aside>
      </div>
    </div>
  </header>

  <section class="section" id="students" aria-label="Students">
    <div class="container">
      <div class="section-head">
        <h2 class="section-title">Group <span class="num">{len(students):02d}</span></h2>
        <span class="section-sub">PhD students and alumni</span>
      </div>
      <div class="group-sub">Current</div>
      <div class="students">{students_html}
      </div>{alumni_block}
    </div>
  </section>

  <section class="section" id="teaching" aria-label="Teaching">
    <div class="container">
      <div class="section-head">
        <h2 class="section-title">Teaching <span class="num">{len(teaching):02d}</span></h2>
        <span class="section-sub">Course materials on GitHub</span>
      </div>
      <div class="courses">{teaching_html}
      </div>
    </div>
  </section>

  <section class="section" id="publications" aria-label="Publications">
    <div class="container">
      <div class="section-head">
        <h2 class="section-title">Publications <span class="num">{len(pubs):02d}</span></h2>
        <span class="section-sub">{first_year}&ndash;{max(p["year"] for p in pubs)} &middot; full list on <a href="{profile["scholar"]}" target="_blank" rel="noopener">Google Scholar</a></span>
      </div>
      <div class="pub-tools">
        <div class="chips" role="group" aria-label="Filter publications">
            {filters_html}
        </div>
        <label class="search"><i class="fa-solid fa-magnifying-glass"></i><input id="pubSearch" type="search" placeholder="Search title, author, venue" aria-label="Search publications"></label>
      </div>
      <div class="pubs">{pubs_html}
        <div class="pub-empty" id="pubEmpty">No publications match.</div>
      </div>
    </div>
  </section>

  <section class="section" id="awards" aria-label="Awards and Grants">
    <div class="container">
      <div class="section-head">
        <h2 class="section-title">Awards &amp; Grants</h2>
      </div>
      <ul class="awards">
          {awards_html}
      </ul>
    </div>
  </section>

  <section class="section" id="service" aria-label="Professional Service">
    <div class="container">
      <div class="section-head">
        <h2 class="section-title">Service</h2>
      </div>{service_html}
    </div>
  </section>
  </main>

  <footer class="footer" id="contact" aria-label="Contact">
    <div class="container">
      <div class="section-head">
        <h2 class="section-title">Contact</h2>
      </div>
      <div class="contact">
        <a class="contact-item" href="mailto:{profile["email"]}"><span class="label">Email</span><span class="value">{profile["email"]}</span></a>
        <div class="contact-item"><span class="label">Office</span><span class="value">{profile["office"]}</span></div>
        <a class="contact-item" href="{profile["github"]}" target="_blank" rel="noopener"><span class="label">GitHub</span><span class="value">{github_handle}</span></a>
        <a class="contact-item" href="{profile["twitter"]}" target="_blank" rel="noopener"><span class="label">X / Twitter</span><span class="value">@{twitter_handle}</span></a>
      </div>
      <div class="copyright">
        <span>&copy; {this_year} {profile["name"]} &middot; {profile["university"]}</span>
        <span>Updated {date.today().strftime("%B %Y")}</span>
      </div>
    </div>
  </footer>

  <script>{JS}  </script>
</body>
</html>
'''

    with open('index.html', 'w') as f:
        f.write(html)

    print(f'Built index.html successfully ({len(pubs)} publications, {len(students)} students, {len(teaching)} courses).')


if __name__ == '__main__':
    build()
