# -*- coding: utf-8 -*-
"""검색(SEO) · AI 답변(AEO/GEO) 강화 일괄 빌드.

    python3 tools/seo_geo.py

순서
  1) 페이지 손질: CSS 버전, 하단 '자료' 메뉴, 사업영역 '한눈에 보기'·문답, 홈 문답·최신 글
  2) 인사이트 글·목록 생성 (make_insights.py)
  3) 허브 페이지 생성: 자주 묻는 질문 모음, 용어사전, 서비스 지역
  4) 메타·구조화 데이터 (seo.py)
  5) 공유 미리보기 태그, 공유용 JPG, sitemap.xml, rss.xml, llms.txt, llms-full.txt, robots.txt, IndexNow 키
  6) 주소 정리 (clean_urls.py)
여러 번 돌려도 결과가 같도록(멱등) 만들었다.
"""
import os, re, sys, json, glob, html, subprocess, datetime
from email.utils import format_datetime

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
os.chdir(ROOT)

from hub_content import (BIZ, BIZ_HUB, HOME_FAQ, HOME_POSTS, HUB_EXTRA, FAQ_GROUPS,
                         GLOSSARY, AREAS, AREA_FAQ)

SITE = 'https://guspace.kr'
TODAY = '2026-11-27'
CSS_V = '3'
ORG_ID = SITE + '/#organization'

NAMES = {
    'index.html': '홈', 'about.html': '회사소개', 'business.html': '사업영역', 'process.html': '진행절차 · 상품',
    'clients.html': '고객별 솔루션', 'contact.html': '상담문의', 'insights.html': '인사이트',
    'faq.html': '자주 묻는 질문', 'glossary.html': '용어사전', 'areas.html': '서비스 지역',
    'business/fm.html': '시설관리 FM', 'business/pm.html': '자산관리 PM',
    'business/leasing.html': '공실관리 · 임차사관리', 'business/value-up.html': '공실개발 · 자산가치 증대',
    'business/interior-pm.html': '인테리어 · 디자인 PM', 'business/space-operation.html': '공간운영 · 수익화',
    'business/green.html': '노후건물 개선 · 그린 밸류업',
}
HUBS = ('faq.html', 'glossary.html', 'areas.html')


def read(f):
    return open(f, encoding='utf-8').read()


def save(f, s):
    os.makedirs(os.path.dirname(f) or '.', exist_ok=True)
    open(f, 'w', encoding='utf-8').write(s)


def strip(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


def public_pages():
    out = []
    for f in sorted(glob.glob('**/*.html', recursive=True)):
        if f.startswith(('admin/', 'tools/', 'functions/', 'node_modules/', '.')) or os.path.basename(f).startswith('naver'):
            continue
        out.append(f)
    return out


def pre_of(f):
    return '../' * f.count('/')


def relink(h, pre):
    """사이트 최상위 기준 상대 경로를 페이지 깊이에 맞춘다."""
    if not pre:
        return h
    return re.sub(r'href="(?!https?:|#|mailto:|tel:|\.\./|/)([^"]+)"', lambda m: f'href="{pre}{m.group(1)}"', h)


def ld_tag(o):
    return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False, separators=(',', ':')) + '</script>'


def details(q, a, extra=''):
    return f'<details><summary>{q}</summary><div class="a">{a}{extra}</div></details>'


def run(script):
    subprocess.run([sys.executable, os.path.join(TOOLS, script)], check=True)


# =====================================================================
# 1) 페이지 손질
# =====================================================================
FOOT_RES = '''<div class="foot-res"><h4>자료</h4><ul>
        <li><a href="{p}insights.html">인사이트 전체</a></li>
        <li><a href="{p}faq.html">자주 묻는 질문</a></li>
        <li><a href="{p}glossary.html">건물관리 용어사전</a></li>
        <li><a href="{p}areas.html">서비스 지역</a></li>
        <li><a href="{p}insights/legal-inspection-calendar.html">법정점검 일정표</a></li>
      </ul></div>
      '''


def touch_common(f, s):
    s = re.sub(r'site\.css\?v=\d+', f'site.css?v={CSS_V}', s)
    s = re.sub(r'<div class="foot-res">.*?</ul></div>\s*', '', s, flags=re.S)
    if '<div><h4>연계법인</h4>' in s:
        s = s.replace('<div><h4>연계법인</h4>', FOOT_RES.format(p=pre_of(f)) + '<div><h4>연계법인</h4>', 1)
    return s


def answer_box(d, pre):
    facts = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in d['facts'])
    more = ''
    if d.get('more'):
        more = '<p class="answer-more"><span>함께 보기</span>' + ''.join(
            f'<a class="text-link" href="{h}">{t}</a>' for h, t in d['more']) + '</p>'
    box = f'''<!-- seo:answer --><section class="answer-sec">
  <div class="wrap">
    <div class="answer">
      <div class="answer-main"><h2>{d['q']}</h2><p>{d['a']}</p>{more}</div>
      <dl class="answer-facts">{facts}</dl>
    </div>
  </div>
</section><!-- /seo:answer -->'''
    return relink(box, pre)


def faq_section(title, qa, pre, alt, note=True):
    items = ''.join(details(q, a) for q, a in qa)
    tail = ''
    if note:
        tail = '<p class="note mt-3">다른 질문은 <a class="text-link" href="faq.html">자주 묻는 질문 모음</a>에 분야별로 모아 두었습니다. 궁금한 용어는 <a class="text-link" href="glossary.html">용어사전</a>에서 찾아보실 수 있습니다.</p>'
    sec = f'''<!-- seo:faq --><section class="section{alt}" id="faq">
  <div class="wrap">
    <div class="section-head"><h2>{title}</h2></div>
    <div class="faq">{items}</div>
    {tail}
  </div>
</section><!-- /seo:faq -->'''
    return relink(sec, pre)


def clear_markers(s):
    s = re.sub(r'<!-- seo:answer -->.*?<!-- /seo:answer -->', '', s, flags=re.S)
    s = re.sub(r'<!-- seo:faq -->.*?<!-- /seo:faq -->', '', s, flags=re.S)
    return s


def after_hero(s, block):
    i = s.index('<main id="main">')
    j = s.index('</section>', i) + len('</section>')
    return s[:j] + block + s[j:]


def step1():
    from content import POSTS as B
    from content_more import MORE_POSTS
    posts = {p['slug']: p for p in B + MORE_POSTS}
    n = 0
    for f in public_pages():
        if f in HUBS or f.startswith('insights'):
            continue
        s0 = read(f)
        s = clear_markers(touch_common(f, s0))
        pre = pre_of(f)
        if f in BIZ:
            d = BIZ[f]
            s = after_hero(s, answer_box(d, pre))
            k = s.index('<div class="next">')
            st = s.rfind('<section', 0, k)
            prev = s.rfind('<section', 0, st)
            alt = '' if 'alt' in s[prev:s.index('>', prev)] else ' alt'
            s = s[:st] + faq_section(f'{NAMES[f]}에 대해 자주 묻는 질문', d['faq'], pre, alt) + s[st:]
        elif f == 'business.html':
            s = after_hero(s, answer_box(BIZ_HUB, pre))
        elif f == 'index.html':
            # 최신 글 3편
            def li(p):
                desc = p['desc'] if len(p['desc']) <= 90 else p['desc'][:88].rstrip(' ,·—') + '…'
                return f'''<li><a href="insights/{p['slug']}.html">
      <span class="cat">{p['cat']}</span>
      <span><h3>{p['h1']}</h3><p>{desc}</p></span>
    </a></li>'''
            sec_i = s.index('id="insights"')
            ul0 = s.index('<ul class="post-list">', sec_i)
            ul1 = s.index('</ul>', ul0) + len('</ul>')
            s = s[:ul0] + '<ul class="post-list">' + ''.join(li(posts[x]) for x in HOME_POSTS) + '</ul>' + s[ul1:]
            s = re.sub(r'(id="insights">.*?<p class="lede">).*?(</p>)',
                       r'\1관리 현장과 공실 상담에서 반복해서 나오는 질문을 글로 정리했습니다. 법정점검 일정, 시설관리와 자산관리의 차이, 임차인을 빨리 구하는 법, 관리비를 줄이는 순서 — 실무에서 쓰는 기준 그대로 적었습니다.\2',
                       s, count=1, flags=re.S)
            s = re.sub(r'<p class="note mt-3"><a class="text-link" href="insights">인사이트 전체 보기</a>(?:.*?)</p>',
                       '<p class="note mt-3"><a class="text-link" href="insights">인사이트 전체 보기</a> · <a class="text-link" href="faq">자주 묻는 질문</a> · <a class="text-link" href="glossary">용어사전</a></p>',
                       s, count=1, flags=re.S)
            k = s.rfind('<section class="cta">')
            s = s[:k] + faq_section('자주 묻는 질문', HOME_FAQ, pre, '') + s[k:]
        if s != s0:
            save(f, s)
            n += 1
    print(f'1) 페이지 손질: {n}개')


# =====================================================================
# 3) 허브 페이지
# =====================================================================
FILTER_JS = '''<script>
(function(){
  var box=document.querySelector('[data-filter]'); if(!box) return;
  var input=box.querySelector('input'), out=box.querySelector('[data-count]');
  var items=[].slice.call(document.querySelectorAll(box.getAttribute('data-filter')));
  var groups=[].slice.call(document.querySelectorAll('[data-group]'));
  function norm(t){return (t||'').replace(/\\s+/g,'').toLowerCase();}
  input.addEventListener('input',function(){
    var q=norm(input.value), shown=0;
    items.forEach(function(el){var ok=!q||norm(el.textContent).indexOf(q)>-1; el.hidden=!ok; if(ok) shown++; if(q&&ok&&el.tagName==='DETAILS') el.open=true; if(!q&&el.tagName==='DETAILS') el.open=false;});
    groups.forEach(function(g){g.hidden=!g.querySelector('[data-item]:not([hidden])');});
    out.textContent=q?(shown?shown+'개를 찾았습니다.':'맞는 항목이 없습니다. 다른 낱말로 찾아보시거나 상담문의로 물어봐 주세요.'):'';
  });
})();
</script>'''


def filter_box(target, placeholder, label):
    return f'''<div class="filter" data-filter="{target}">
      <label class="sr-only" for="filter-q">{label}</label>
      <input id="filter-q" type="search" placeholder="{placeholder}" autocomplete="off">
      <p class="filter-count" data-count aria-live="polite"></p>
    </div>'''


def crumb_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + '/' + u} for i, (n, u) in enumerate(items)]}


def webpage_ld(path, name, desc, typ='WebPage'):
    return {"@context": "https://schema.org", "@type": typ, "@id": f"{SITE}/{path}#webpage",
            "url": f"{SITE}/{path}", "name": name, "description": desc, "inLanguage": "ko-KR",
            "dateModified": TODAY, "isPartOf": {"@id": SITE + "/#website"},
            "about": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}}


def build_faq_hub(write, posts, ifaq):
    proc = read('process.html')
    proc_qa = [(strip(m.group(1)), m.group(2).strip()) for m in re.finditer(
        r'<details><summary>(.*?)</summary><div class="a">(.*?)</div></details>', proc, re.S)]
    skip = {'진단은 무료인가요?', '지유코퍼레이션과 지유공간개발은 같은 회사인가요?', '서울이 아니어도 상담이 되나요?'}
    G = {k: [] for k, _, _ in FAQ_GROUPS}
    G['company'] += [(q, a, 'index.html#faq') for q, a in HOME_FAQ]
    G['company'] += [(q, a, 'process.html#faq') for q, a in proc_qa if q not in skip]
    G['company'] += [(q, a, s) for q, a, s in HUB_EXTRA['company']]
    plan = {
        'fm': (['business/fm.html'], ['legal-inspection-calendar', 'fm-quote-reading', 'staffing-hours', 'choose-management-company', 'small-building-management']),
        'pm': (['business/pm.html'], ['maintenance-fee', 'cut-operating-cost', 'fm-pm-am']),
        'lease': (['business/leasing.html'], ['vacancy-causes', 'tenant-attraction', 'lease-renewal']),
        'dev': (['business/value-up.html', 'business/interior-pm.html', 'business/space-operation.html', 'business/green.html'],
                ['change-of-use', 'old-building-priority']),
    }
    for g, (bizs, slugs) in plan.items():
        for b in bizs:
            G[g] += [(q, a, b + '#faq') for q, a in BIZ[b]['faq']]
        for sl in slugs:
            G[g] += [(q, a, f'insights/{sl}.html#faq') for q, a in ifaq.get(sl, [])]

    def src_name(src):
        p = src.split('#')[0]
        if p.startswith('insights/'):
            return posts[p[9:-5]]['h1']
        return NAMES.get(p, p)

    total = sum(len(v) for v in G.values())
    chips = ''.join(f'<a href="#{k}">{name} <span>{len(G[k])}</span></a>' for k, name, _ in FAQ_GROUPS)
    secs = ''
    for i, (k, name, desc) in enumerate(FAQ_GROUPS):
        items = ''
        for q, a, src in G[k]:
            extra = f'<p class="src-link">자세히 보기 <a class="text-link" href="{src}">{src_name(src)}</a></p>' if src else ''
            items += details(q, a, extra).replace('<details>', '<details data-item>', 1)
        secs += f'''
<section class="section{' alt' if i % 2 else ''}" id="{k}" data-group>
  <div class="wrap">
    <div class="section-head"><h2>{name}</h2><p class="lede">{desc}</p></div>
    <div class="faq">{items}</div>
  </div>
</section>'''
    desc = f'건물관리 회사 선택과 위탁 비용, 법정점검과 선임, 관리비와 운영비 절감, 공실 해결과 임차인 유치, 상가 임대차 갱신, 용도변경과 인테리어 PM, 공간운영까지 — 지유공간개발이 자주 받는 질문 {total}개에 답했습니다.'
    main = f'''<section class="page-hero">
  <div class="wrap">
    <div class="crumb"><a href="index.html">홈</a> › <span>자주 묻는 질문</span></div>
    <h1>자주 묻는 질문</h1>
    <p class="lede">상담과 관리 현장에서 실제로 받는 질문을 분야별로 모았습니다. 질문을 누르면 답이 열리고, 더 자세한 설명이 있는 페이지로 이어집니다. 찾는 내용이 없으면 <a class="text-link" href="contact.html">상담문의</a>로 물어봐 주세요.</p>
    <nav class="chip-nav" aria-label="분야별로 보기">{chips}</nav>
    {filter_box('[data-item]', '궁금한 내용을 입력해 보세요 (예: 관리비, 렌트프리, 소방점검)', '질문 검색')}
  </div>
</section>{secs}
<section class="section tight">
  <div class="wrap">
    <div class="res-links">
      <a href="glossary.html"><small>모르는 말이 나오면</small><strong>건물관리 용어사전</strong><span>FM·PM·NOI·렌트프리·시설군처럼 자주 나오는 말을 짧게 풀었습니다.</span></a>
      <a href="insights.html"><small>더 길게 읽고 싶다면</small><strong>인사이트</strong><span>견적서, 법정점검, 관리비, 공실, 임대차, 용도변경을 글로 정리했습니다.</span></a>
      <a href="contact.html"><small>우리 건물 이야기라면</small><strong>상담문의</strong><span>주소와 층별 현황만 알려주셔도 첫 상담이 가능합니다.</span></a>
    </div>
  </div>
</section>
{FILTER_JS}'''
    allqa = [(q, a) for k, _, _ in FAQ_GROUPS for q, a, _ in G[k]]
    ld = [webpage_ld('faq.html', '자주 묻는 질문 | 지유공간개발', desc),
          crumb_ld([('홈', ''), ('자주 묻는 질문', 'faq.html')]),
          {"@context": "https://schema.org", "@type": "FAQPage", "@id": f"{SITE}/faq.html#faq",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in allqa]}]
    write('faq.html', '자주 묻는 질문 — 건물관리·법정점검·관리비·공실·임대차 | 지유공간개발', desc, main, 0, 'guc-pm-meeting', ld,
          '건물관리 FAQ, 건물관리 비용, 시설관리 위탁, 소방점검 주기, 관리비 산정, 공실 해결, 렌트프리, 상가 임대차 갱신, 용도변경, 인테리어 PM')
    print(f'   faq.html  질문 {total}개')
    return G


def build_glossary(write):
    names = dict(NAMES)
    from content import POSTS as B
    from content_more import MORE_POSTS
    for p in B + MORE_POSTS:
        names[f"insights/{p['slug']}.html"] = p['h1']
    count = sum(len(t) for _, _, t in GLOSSARY)
    chips = ''.join(f'<a href="#{cid}">{cname} <span>{len(items)}</span></a>' for cid, cname, items in GLOSSARY)
    secs = ''
    terms_ld = []
    for i, (cid, cname, items) in enumerate(GLOSSARY):
        rows = ''
        for a, t, en, d, link in sorted(items, key=lambda x: x[1]):
            en_html = f'<span class="en">{en}</span>' if en else ''
            rel = f'<a class="text-link" href="{link}">{names.get(link, link)}</a>' if link else ''
            rows += f'<div class="term" id="{a}" data-item><dt>{t}{en_html}</dt><dd><p>{d}</p>{rel}</dd></div>'
            o = {"@type": "DefinedTerm", "@id": f"{SITE}/glossary.html#{a}", "name": t, "description": d,
                 "url": f"{SITE}/glossary.html#{a}", "inDefinedTermSet": f"{SITE}/glossary.html#set"}
            if en:
                o["alternateName"] = [x.strip() for x in re.split(r'[,·]', en) if x.strip()]
            terms_ld.append(o)
        secs += f'''
<section class="section{' alt' if i % 2 else ''}" id="{cid}" data-group>
  <div class="wrap">
    <div class="section-head"><h2>{cname}</h2></div>
    <dl class="glossary">{rows}</dl>
  </div>
</section>'''
    desc = f'시설관리(FM)·자산관리(PM)·순영업수익(NOI)·렌트프리·계약갱신요구권·환산보증금·용도변경·시설군·근린생활시설까지, 건물관리와 상업용 부동산에서 자주 쓰는 용어 {count}개를 짧고 정확하게 풀었습니다.'
    main = f'''<section class="page-hero">
  <div class="wrap">
    <div class="crumb"><a href="index.html">홈</a> › <a href="insights.html">인사이트</a> › <span>용어사전</span></div>
    <h1>건물관리 · 부동산 용어사전</h1>
    <p class="lede">견적서와 계약서, 관리 보고서에 자주 나오는 말을 모았습니다. 한두 문장으로 뜻을 적고, 더 자세한 설명이 있는 글이나 서비스 페이지로 이어 두었습니다. 법령에 근거한 용어는 2026년 11월 기준입니다.</p>
    <nav class="chip-nav" aria-label="분류별로 보기">{chips}</nav>
    {filter_box('[data-item]', '용어를 입력해 보세요 (예: NOI, 렌트프리, 역률)', '용어 검색')}
  </div>
</section>{secs}
<section class="section tight">
  <div class="wrap">
    <p class="note">빠진 용어나 고칠 내용이 있으면 <a class="text-link" href="contact.html">상담문의</a>로 알려 주십시오. 분야별 질문과 답은 <a class="text-link" href="faq.html">자주 묻는 질문</a>에 있습니다.</p>
  </div>
</section>
{FILTER_JS}'''
    ld = [webpage_ld('glossary.html', '건물관리 · 부동산 용어사전 | 지유공간개발', desc),
          crumb_ld([('홈', ''), ('인사이트', 'insights.html'), ('용어사전', 'glossary.html')]),
          {"@context": "https://schema.org", "@type": "DefinedTermSet", "@id": f"{SITE}/glossary.html#set",
           "name": "건물관리 · 부동산 용어사전", "description": desc, "inLanguage": "ko-KR",
           "url": f"{SITE}/glossary.html", "publisher": {"@id": ORG_ID}, "hasDefinedTerm": terms_ld}]
    write('glossary.html', '건물관리 · 부동산 용어사전 — FM·PM·NOI·렌트프리·용도변경 | 지유공간개발', desc, main, 0, 'guc-exterior-inspection', ld,
          '건물관리 용어, 부동산 용어, FM 뜻, PM 뜻, NOI 뜻, 렌트프리 뜻, 환산보증금, 계약갱신요구권, 용도변경, 시설군, 근린생활시설')
    print(f'   glossary.html  용어 {count}개')


def build_areas(write):
    rows = ''.join(
        f"<tr><th>{a['name']}</th><td>{' · '.join(n for n, _ in a['places'])}</td><td>{v}</td><td>{m}</td></tr>"
        for a, v, m in zip(AREAS,
                           ['본점에서 당일 방문', '연계법인 서울 사무소(영등포) 기준 방문', '일정을 잡아 방문'],
                           ['상주 · 순회 · 원격 모두 가능', '상주 관리, FM·PM 통합 관리', '순회 · 원격 관리를 먼저 제안']))
    secs = ''
    for i, a in enumerate(AREAS):
        cols = ''.join(f'<div class="col"><h3>{n} 건물관리</h3><p>{t}</p></div>' for n, t in a['places'])
        secs += f'''
<section class="section{' alt' if i % 2 == 0 else ''}" id="{a['id']}">
  <div class="wrap">
    <div class="section-head"><h2>{a['name']}</h2><p class="lede">{a['lede']}</p></div>
    <div class="cols-{min(len(a['places']), 3) if len(a['places']) != 4 else 2} area-cols">{cols}</div>
  </div>
</section>'''
    faq = ''.join(details(q, a) for q, a in AREA_FAQ)
    desc = '화성·동탄·병점·수원·용인·오산·평택 등 경기 남부는 본점에서 당일 현장 방문, 서울은 연계법인 영등포 사무소 기준, 인천·경기 북부는 순회·원격 관리까지 — 지유공간개발의 건물관리·공실 상담 지역과 대응 방식을 안내합니다.'
    main = f'''<section class="page-hero">
  <div class="wrap">
    <div class="crumb"><a href="index.html">홈</a> › <span>서비스 지역</span></div>
    <h1>서비스 지역 — 서울 · 경기 · 인천 건물관리</h1>
    <p class="lede">본점은 경기도 화성 병점에 있고, 연계법인 ㈜지유코퍼레이션의 사무소는 서울 영등포에 있습니다. 두 거점을 기준으로 서울과 경기 전역에서 시설관리·자산관리와 공실 상담을 받고, 현장 상담과 진단은 건물이 있는 곳에서 진행합니다.</p>
  </div>
</section>
<section class="section tight">
  <div class="wrap">
    <div class="section-head" style="margin-bottom:24px"><h2 style="font-size:clamp(22px,2.6vw,28px)">권역별 대응 방식</h2></div>
    <div class="tbl-wrap wide"><table class="tbl">
      <thead><tr><th>권역</th><th>주요 지역</th><th>현장 방문</th><th>권하는 관리 방식</th></tr></thead>
      <tbody>{rows}</tbody>
    </table></div>
    <p class="tbl-hint">표가 잘리면 옆으로 밀어서 보실 수 있습니다.</p>
  </div>
</section>{secs}
<section class="section">
  <div class="wrap">
    <div class="section-head"><h2>지역과 관계없이 같은 기준으로 하는 일</h2><p class="lede">건물이 어디에 있든 관리의 기준은 같습니다. 멀리 있는 건물일수록 기록과 보고를 더 촘촘하게 남깁니다.</p></div>
    <div class="cols-2 area-std">
      <div class="col"><h3>현장 실사</h3><p>관리 계약을 위한 현장 실사는 비용이 없습니다. 건물 상태와 설비, 법정점검 이력, 임대 현황을 보고 맞는 관리 방식을 정리해 드립니다.</p></div>
      <div class="col"><h3>법정 일정 관리</h3><p>소방·승강기·전기·저수조 같은 법정점검 일정을 건물별 캘린더로 관리하고 결과를 보고서에 담습니다.</p></div>
      <div class="col"><h3>긴급 대응</h3><p>이상 알림 → 긴급출동 → 협력업체 배정 → 작업 완료 확인 순서로 처리하고, 연계법인 지유코퍼레이션의 기술·FM 네트워크와 연계합니다.</p></div>
      <div class="col"><h3>월간 보고</h3><p>점검·수선·민원, 에너지 사용, 공실과 임대 현황, 다음 달 계획을 매달 한 번에 보고합니다.</p></div>
    </div>
  </div>
</section>
<section class="section alt" id="faq">
  <div class="wrap">
    <div class="section-head"><h2>지역에 대해 자주 묻는 질문</h2></div>
    <div class="faq">{faq}</div>
    <p class="note mt-3">본점 주소와 오시는 길은 <a class="text-link" href="contact.html#area">상담문의 · 오시는 길</a>에 있습니다.</p>
  </div>
</section>'''
    cities = ['화성시', '수원시', '용인시', '오산시', '평택시', '안성시', '고양시', '파주시', '김포시', '부천시', '남양주시', '구리시']
    ld = [webpage_ld('areas.html', '서비스 지역 | 지유공간개발', desc),
          crumb_ld([('홈', ''), ('서비스 지역', 'areas.html')]),
          {"@context": "https://schema.org", "@type": "Service", "@id": f"{SITE}/areas.html#service",
           "name": "건물관리 · 공실 솔루션 (서울 · 경기 · 인천)", "serviceType": "건물 종합시설관리 · 자산관리 · 공실관리",
           "provider": {"@id": ORG_ID}, "url": f"{SITE}/areas.html",
           "areaServed": [{"@type": "AdministrativeArea", "name": n} for n in ('서울특별시', '경기도', '인천광역시')]
                         + [{"@type": "City", "name": c} for c in cities]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in AREA_FAQ]}]
    write('areas.html', '서비스 지역 — 화성·수원·용인·서울 건물관리 | 지유공간개발', desc, main, 0, 'dev-city-collage', ld,
          '화성 건물관리, 동탄 건물관리, 병점 건물관리, 수원 건물관리, 용인 건물관리, 오산 건물관리, 평택 건물관리, 서울 건물관리, 경기 건물관리, 인천 건물관리')
    print('   areas.html')


def step3():
    import importlib
    import build_insights
    importlib.reload(build_insights)  # 손질한 템플릿(하단 메뉴·CSS 버전)을 다시 읽는다
    from build_insights import write
    from content import POSTS as B
    from content_more import MORE_POSTS, MORE_FAQ
    from faq import FAQ as BF
    posts = {p['slug']: p for p in B + MORE_POSTS}
    ifaq = dict(BF); ifaq.update(MORE_FAQ)
    print('3) 허브 페이지')
    build_faq_hub(write, posts, ifaq)
    build_glossary(write)
    build_areas(write)


# =====================================================================
# 5) 공유 태그 · 사이트맵 · RSS · llms · robots · IndexNow
# =====================================================================
def og_jpg(webp_url):
    """1600×900 webp → 1200×630 jpg (카카오톡·페이스북·X 미리보기 호환)."""
    m = re.search(r'/assets/img/([\w-]+)\.webp$', webp_url)
    if not m:
        return webp_url
    name = m.group(1)
    out = f'assets/og/{name}.jpg'
    if not os.path.exists(out):
        from PIL import Image
        im = Image.open(f'assets/img/{name}.webp').convert('RGB')
        w, h = im.size
        th = round(w * 630 / 1200)
        top = max(0, (h - th) // 2)
        im = im.crop((0, top, w, top + th)).resize((1200, 630), Image.LANCZOS)
        os.makedirs('assets/og', exist_ok=True)
        im.save(out, 'JPEG', quality=82, optimize=True, progressive=True)
    return f'{SITE}/{out}'


def meta(s, prop, attr='property'):
    m = re.search(rf'<meta {attr}="{re.escape(prop)}" content="([^"]*)"', s)
    return m.group(1) if m else ''


def head_block(f, s):
    s = re.sub(r'<!-- seo:head -->.*?<!-- /seo:head -->\n?', '', s, flags=re.S)
    if not re.search(r'<link rel="canonical" href="[^"]*">', s):
        return s
    title, desc, img, typ = meta(s, 'og:title'), meta(s, 'og:description'), meta(s, 'og:image'), meta(s, 'og:type')
    lines = []
    if img:
        jpg = og_jpg(img) if img.endswith('.webp') else img
        s = s.replace(f'<meta property="og:image" content="{img}">', f'<meta property="og:image" content="{jpg}">', 1)
        img = jpg
        if img.endswith('.jpg'):
            lines += ['<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">']
        alt = re.sub(r'\s*\|\s*지유공간개발$', '', title)
        lines.append(f'<meta property="og:image:alt" content="{alt}">')
    lines.append('<meta name="twitter:card" content="summary_large_image">')
    if title:
        lines.append(f'<meta name="twitter:title" content="{title}">')
    if desc:
        lines.append(f'<meta name="twitter:description" content="{desc}">')
    if img:
        lines.append(f'<meta name="twitter:image" content="{img}">')
    if typ == 'article':
        pub = re.search(r'"datePublished":"([\d-]+)"', s)
        mod = re.search(r'"dateModified":"([\d-]+)"', s)
        sec = re.search(r'"articleSection":"([^"]+)"', s)
        if pub:
            lines.append(f'<meta property="article:published_time" content="{pub.group(1)}T09:00:00+09:00">')
        if mod:
            lines.append(f'<meta property="article:modified_time" content="{mod.group(1)}T09:00:00+09:00">')
        if sec:
            lines.append(f'<meta property="article:section" content="{sec.group(1)}">')
    lines.append(f'<link rel="alternate" type="application/rss+xml" title="지유공간개발 인사이트" href="{SITE}/rss.xml">')
    block = '\n<!-- seo:head -->\n' + '\n'.join(lines) + '\n<!-- /seo:head -->'
    canon = re.search(r'<link rel="canonical" href="[^"]*">', s)  # 위에서 og:image 를 바꿨으므로 위치를 다시 찾는다
    return s[:canon.end()] + block + s[canon.end():]


def clean(path):
    if path == 'index.html':
        return SITE + '/'
    if path.endswith('/index.html'):
        return f'{SITE}/{path[:-10]}'
    return f'{SITE}/{path[:-5]}'


def indexable(f):
    s = read(f)
    return 'noindex' not in (re.search(r'<meta name="robots" content="([^"]*)"', s) or [None, ''])[1] \
        and not f.startswith('member/') and f != '404.html'


def all_posts():
    from content import POSTS as B
    from content_more import MORE_POSTS, MODIFIED
    ps = sorted(B + MORE_POSTS, key=lambda p: p['date'], reverse=True)
    for p in ps:
        p['modified'] = MODIFIED.get(p['slug'], p['date'])
    return ps


def sitemap():
    pages = [f for f in public_pages() if indexable(f)]
    pri = lambda f: ('1.0' if f == 'index.html' else '0.9' if f.startswith('business') else
                     '0.8' if f in HUBS + ('insights.html', 'about.html', 'process.html', 'contact.html', 'clients.html') else
                     '0.7' if f.startswith('insights/') else '0.3' if f == 'privacy.html' else '0.6')
    freq = lambda f: ('weekly' if f in ('index.html', 'insights.html') else 'yearly' if f == 'privacy.html' else 'monthly')
    order = sorted(pages, key=lambda f: (-float(pri(f)), f))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for f in order:
        s = read(f)
        img = re.search(r'"image":(?:\{"@type":"ImageObject","url":)?"(https://guspace\.kr/assets/img/[\w-]+\.webp)"', s)
        if not img:
            og = meta(s, 'og:image')
            m = re.search(r'/assets/og/([\w-]+)\.jpg', og)
            img_url = f'{SITE}/assets/img/{m.group(1)}.webp' if m else ''
        else:
            img_url = img.group(1)
        out.append('  <url>')
        out.append(f'    <loc>{clean(f)}</loc>')
        out.append(f'    <lastmod>{TODAY}</lastmod>')
        out.append(f'    <changefreq>{freq(f)}</changefreq>')
        out.append(f'    <priority>{pri(f)}</priority>')
        if img_url:
            out.append(f'    <image:image><image:loc>{img_url}</image:loc></image:image>')
        out.append('  </url>')
    out.append('</urlset>')
    save('sitemap.xml', '\n'.join(out) + '\n')
    print(f'   sitemap.xml  주소 {len(order)}개')
    return order


def rss():
    from content_more import SUMMARY
    ps = all_posts()
    def rfc(d):
        dt = datetime.datetime.fromisoformat(d + 'T09:00:00+09:00')
        return format_datetime(dt)
    items = []
    for p in ps:
        url = f"{SITE}/insights/{p['slug']}"
        summ = SUMMARY.get(p['slug'], [])
        body = f"<p>{p['lede']}</p>" + ('<ul>' + ''.join(f'<li>{x}</li>' for x in summ) + '</ul>' if summ else '') \
               + f'<p><a href="{url}">전체 글 읽기</a></p>'
        items.append(f'''  <item>
    <title>{html.escape(p['title'])}</title>
    <link>{url}</link>
    <guid isPermaLink="true">{url}</guid>
    <pubDate>{rfc(p['date'])}</pubDate>
    <category>{html.escape(p['cat'])}</category>
    <description>{html.escape(p['desc'])}</description>
    <content:encoded><![CDATA[{body}]]></content:encoded>
  </item>''')
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
  <title>지유공간개발 인사이트</title>
  <link>{SITE}/insights</link>
  <atom:link href="{SITE}/rss.xml" rel="self" type="application/rss+xml"/>
  <description>건물관리·법정점검·관리비·공실·임대차·용도변경 — 지유공간개발이 실무에서 쓰는 기준을 정리한 글입니다.</description>
  <language>ko</language>
  <copyright>© 2026 GU SPACE DEVELOPMENT CO., LTD.</copyright>
  <lastBuildDate>{rfc(max(p['modified'] for p in ps))}</lastBuildDate>
  <image><url>{SITE}/assets/og/dev-design-meeting.jpg</url><title>지유공간개발 인사이트</title><link>{SITE}/insights</link></image>
{chr(10).join(items)}
</channel>
</rss>
'''
    save('rss.xml', xml)
    print(f'   rss.xml  글 {len(ps)}편')


def html_to_md(h):
    h = re.sub(r'<(script|style|svg|figure|nav|form|button)\b.*?</\1>', '', h, flags=re.S)
    h = re.sub(r'<img[^>]*>', '', h)
    h = re.sub(r'<div class="crumb">.*?</div>', '', h, flags=re.S)
    h = re.sub(r'<div class="(?:filter|post-meta|ask)"[^>]*>.*?</div>', '', h, flags=re.S)

    def table(m):
        rows = re.findall(r'<tr>(.*?)</tr>', m.group(0), re.S)
        out = []
        for i, r in enumerate(rows):
            cells = [strip(c).replace('|', '/') for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S)]
            out.append('| ' + ' | '.join(cells) + ' |')
            if i == 0:
                out.append('|' + '---|' * len(cells))
        return '\n\n' + '\n'.join(out) + '\n\n'
    h = re.sub(r'<table\b.*?</table>', table, h, flags=re.S)
    h = re.sub(r'<summary>(.*?)</summary>', lambda m: '\n\n**Q. ' + strip(m.group(1)) + '**\n', h, flags=re.S)
    for n in (1, 2, 3, 4):
        h = re.sub(rf'<h{n}\b[^>]*>(.*?)</h{n}>', lambda m, n=n: '\n\n' + '#' * (n + 1) + ' ' + strip(m.group(1)) + '\n\n', h, flags=re.S)
    h = re.sub(r'<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>', lambda m: '\n- **' + strip(m.group(1)) + '**: ' + strip(m.group(2)), h, flags=re.S)
    h = re.sub(r'<li\b[^>]*>(.*?)</li>', lambda m: '\n- ' + strip(m.group(1)), h, flags=re.S)
    h = re.sub(r'<(p|div|section|ul|ol|dl|details|article|aside)\b[^>]*>', '\n\n', h)
    h = re.sub(r'<br\s*/?>', '\n', h)
    h = re.sub(r'<[^>]+>', '', h)
    h = html.unescape(h)
    lines = [re.sub(r'[ \t]+', ' ', l).strip() for l in h.split('\n')]
    txt = '\n'.join(lines)
    txt = re.sub(r'\n{3,}', '\n\n', txt).strip()
    return txt


def llms_files(pages):
    ps = all_posts()
    svc = {f: BIZ[f]['a'] for f in BIZ}
    L = ['# 주식회사 지유공간개발 (GU SPACE DEVELOPMENT)', '',
         '> 경기도 화성에 본점을 둔 건물관리·공실 솔루션 회사입니다. 시설관리(FM)와 자산관리(PM)를 주업으로 하고, '
         '공실관리·임차사관리, 공실개발·자산가치 증대, 인테리어·디자인 PM, 공간운영·수익화, 노후건물 개선까지 이어서 맡습니다. '
         '서울·경기·인천의 중소형 상업용 건물과 근린생활시설, 오피스, 법인 사옥이 주요 대상입니다.', '',
         '기본 정보',
         '- 회사명: 주식회사 지유공간개발 (영문 GU SPACE DEVELOPMENT CO., LTD.)',
         '- 대표이사: 최시준 · 설립일: 2026년 9월 2일',
         '- 본점: 경기도 화성시 병점구 경기대로 1014, 6층 603·605호 (병점동, 병점프라자)',
         '- 사업자등록번호: 757-86-04159 · 법인등록번호: 130111-0133105',
         '- 업태·종목: 건물종합관리·시설유지관리 / 사업시설 유지·관리 서비스업',
         '- 서비스 지역: 서울·경기 전역 (경기 남부는 본점에서 당일 현장 방문), 인천·경기 북부는 순회·원격 관리 병행',
         '- 연계법인: ㈜지유코퍼레이션 (건물 PM·FM·D.D 전문, 서울 영등포). 법적으로 별도 법인이며 자회사가 아닙니다. '
         '지유코퍼레이션의 관리 실적(관리 건물 37개 동, 관리 연면적 195,000평, 관리 매뉴얼·SOP 12개 분야, 35년 넘는 건물관리 경력)은 연계사 기준이며 지유공간개발의 직접 수행 실적이 아닙니다.',
         '- 직접 하지 않는 일: 부동산 중개(중개법인과 협업), 인테리어 시공(등록 시공사가 시공하고 발주자와 직접 계약)',
         '', '## 서비스', '']
    for f, a in svc.items():
        L.append(f'- [{NAMES[f]}]({clean(f)}): {a}')
    L += ['', '## 자주 찾는 자료', '',
          f'- [자주 묻는 질문]({clean("faq.html")}): 회사·상담, 시설관리·법정점검, 자산관리·관리비, 공실·임대차, 개발·공사 분야별 문답',
          f'- [건물관리 · 부동산 용어사전]({clean("glossary.html")}): FM, PM, AM, NOI, 렌트프리, 계약갱신요구권, 환산보증금, 용도변경, 시설군 등 용어 정의',
          f'- [서비스 지역]({clean("areas.html")}): 권역별 현장 방문과 관리 방식',
          f'- [진행절차 · 상품]({clean("process.html")}): 문의부터 실행까지 6단계, 관리 상품 M1~M3, 개발 상품 P1~P6',
          f'- [고객별 솔루션]({clean("clients.html")}): 건물주·법인·임차인·투자자·중개법인·공공기관별 제안 순서',
          '', '## 인사이트 (실무 가이드)', '']
    for p in ps:
        L.append(f"- [{p['h1']}]({SITE}/insights/{p['slug']}): {p['desc']}")
    L += ['', '## 회사', '',
          f'- [회사소개]({clean("about.html")}): 회사 개요, 사업자 정보, 지유코퍼레이션과의 관계, 일하는 원칙',
          f'- [상담문의 · 오시는 길]({clean("contact.html")}): 상담 신청, 상담 때 있으면 좋은 자료, 서비스 지역',
          '', '## Optional', '',
          f'- [전체 텍스트]({SITE}/llms-full.txt): 이 사이트 주요 페이지의 본문을 한 파일로 모은 것',
          f'- [RSS]({SITE}/rss.xml): 인사이트 새 글',
          f'- [개인정보처리방침]({clean("privacy.html")})', '']
    save('llms.txt', '\n'.join(L))

    order = ['index.html', 'about.html', 'business.html'] + list(BIZ) + ['process.html', 'clients.html', 'areas.html',
             'contact.html', 'faq.html', 'glossary.html', 'insights.html'] + [f"insights/{p['slug']}.html" for p in ps]
    F = ['# 주식회사 지유공간개발 — 홈페이지 전체 텍스트', '',
         f'> {SITE} 의 주요 페이지 본문을 AI 검색·답변 서비스가 읽기 쉽도록 한 파일로 모았습니다. 마지막 갱신 {TODAY}.', '',
         '이 파일의 내용은 홈페이지 원문과 같습니다. 인용할 때는 각 단락 위에 적힌 페이지 주소를 출처로 써 주십시오.']
    for f in order:
        if not os.path.exists(f):
            continue
        s = read(f)
        title = re.sub(r'\s*\|\s*지유공간개발$', '', re.search(r'<title>(.*?)</title>', s, re.S).group(1))
        main = s[s.index('<main id="main">') + 16:s.index('</main>')]
        F += ['', '---', '', f'# {html.unescape(title)}', '', f'출처: {clean(f)}', '', html_to_md(main)]
    save('llms-full.txt', '\n'.join(F) + '\n')
    print(f'   llms.txt · llms-full.txt ({os.path.getsize("llms-full.txt") // 1024}KB)')


ROBOTS = '''# 지유공간개발 robots.txt
# 검색엔진과 AI 검색·답변 서비스가 공개 페이지를 모두 읽을 수 있게 열어 둡니다.
# 서버 주소(/api/)와 관리자 화면(/admin/)만 막습니다. 회원 화면(/member/)은 각 페이지가 noindex 로 색인을 막습니다.

User-agent: *
Allow: /
Disallow: /api/
Disallow: /admin/
Disallow: /cdn-cgi/

# 네이버 검색
User-agent: Yeti
Allow: /
Disallow: /api/
Disallow: /admin/
Disallow: /cdn-cgi/

# 다음 · 카카오 검색
User-agent: Daum
User-agent: Daumoa
Allow: /
Disallow: /api/
Disallow: /admin/
Disallow: /cdn-cgi/

# 구글 검색 · Gemini
User-agent: Googlebot
User-agent: Googlebot-Image
User-agent: Google-Extended
Allow: /
Disallow: /api/
Disallow: /admin/
Disallow: /cdn-cgi/

# 마이크로소프트 빙 (Copilot, ChatGPT 검색이 함께 쓰는 색인)
User-agent: Bingbot
Allow: /
Disallow: /api/
Disallow: /admin/
Disallow: /cdn-cgi/

# AI 검색 · 답변 서비스 (ChatGPT, Perplexity, Claude, Apple, Meta 등)
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: GPTBot
User-agent: PerplexityBot
User-agent: Perplexity-User
User-agent: ClaudeBot
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: Applebot
User-agent: Applebot-Extended
User-agent: meta-externalagent
User-agent: CCBot
Allow: /
Disallow: /api/
Disallow: /admin/
Disallow: /cdn-cgi/

Sitemap: https://guspace.kr/sitemap.xml
'''


def indexnow_key():
    keys = [f for f in os.listdir('.') if re.fullmatch(r'[0-9a-f]{32}\.txt', f)]
    if keys:
        return keys[0][:-4]
    import secrets
    k = secrets.token_hex(16)
    save(f'{k}.txt', k)
    return k


def step5():
    print('5) 공유 태그 · 사이트맵 · RSS · llms · robots')
    pages = public_pages()
    n = 0
    for f in pages:
        s0 = read(f)
        s = head_block(f, s0)
        if s != s0:
            save(f, s)
            n += 1
    print(f'   공유 태그: {n}개 페이지')
    order = sitemap()
    rss()
    llms_files(order)
    save('robots.txt', ROBOTS)
    k = indexnow_key()
    print(f'   robots.txt · IndexNow 키 {k[:6]}…')


if __name__ == '__main__':
    step1()
    print('2) 인사이트'); run('make_insights.py')
    step3()
    print('4) 메타 · 구조화 데이터'); run('seo.py')
    step5()
    subprocess.run([sys.executable, os.path.join(TOOLS, 'clean_urls.py'), ROOT, 'guspace.kr'], check=True)
