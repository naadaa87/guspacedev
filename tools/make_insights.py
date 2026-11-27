# -*- coding: utf-8 -*-
"""인사이트 글과 목록 페이지 생성.

글 머리에 '핵심 요약'(검색 요약·AI 답변이 가장 먼저 읽는 부분), 끝에 작성 주체 안내,
오른쪽에 관련 글·관련 용어를 붙이고 Article · BreadcrumbList · FAQPage 구조화 데이터를 넣는다.
"""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_insights import write, SITE
from content import POSTS as BASE_POSTS
from content_more import MORE_POSTS, MORE_FAQ, SUMMARY, MODIFIED
from faq import FAQ as BASE_FAQ
from hub_content import GLOSSARY, POST_TERMS

FAQ = dict(BASE_FAQ)
FAQ.update(MORE_FAQ)
# 새 글이 위로 오게 (같은 날짜는 적어 둔 순서대로)
POSTS = sorted(BASE_POSTS + MORE_POSTS, key=lambda p: p['date'], reverse=True)

ORG_ID = SITE + '/#organization'
ORG = {"@type": "Organization", "@id": ORG_ID, "name": "주식회사 지유공간개발",
       "url": SITE + "/", "logo": {"@type": "ImageObject", "url": SITE + "/favicon.svg"}}
AUTHOR = ORG

TERM = {a: (t, cat) for cat, _, items in GLOSSARY for a, t, *_ in items}

CATS = [
    ('건물관리', '건물관리 · 운영', '위탁 견적, 관리 인원, 법정점검, 관리비, 업체 선정처럼 건물을 매일 돌리는 데 필요한 기준입니다.'),
    ('공실 · 임대', '공실 · 임대차', '공실이 길어지는 이유, 임차인을 구하는 순서, 임대차 만기와 갱신을 다룹니다.'),
    ('개발 · 밸류업', '개발 · 밸류업', '노후 건물 공사 순서와 공실층 용도변경처럼 공간을 바꾸기 전에 확인할 것들입니다.'),
]


def strip(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def minutes(p):
    """한국어 분당 약 500자 기준 읽는 시간."""
    extra = ''.join(q + a for q, a in FAQ.get(p['slug'], []))
    extra += ''.join(SUMMARY.get(p['slug'], []))
    chars = len(strip(p['lede'] + p['body'] + extra).replace(' ', ''))
    return max(3, round(chars / 500)), chars


def dot(d):
    return d.replace('-', '. ') + '.'


# ---------- 개별 글 ----------
for p in POSTS:
    p['read'], p['chars'] = (lambda t: (f'{t[0]}분', t[1]))(minutes(p))
    p['modified'] = MODIFIED.get(p['slug'], p['date'])
    path = f"insights/{p['slug']}.html"

    rel = ''.join(f'<li><a class="text-link" href="../{h}">{t}</a></li>' for h, t in p['related'])
    terms = ''.join(
        f'<li><a class="text-link" href="../glossary.html#{a}">{TERM[a][0]}</a></li>'
        for a in POST_TERMS.get(p['slug'], []) if a in TERM)
    terms_html = f'<h4>관련 용어</h4><ul>{terms}</ul>' if terms else ''

    summ = SUMMARY.get(p['slug'], [])
    summ_html = ''
    if summ:
        summ_html = ('<div class="summary-box"><p class="sum-h">핵심 요약</p><ul>'
                     + ''.join(f'<li>{s}</li>' for s in summ) + '</ul></div>\n')

    qa = FAQ.get(p['slug'], [])
    faq_html = ''
    if qa:
        items = ''.join(
            f'<details><summary>{q}</summary><div class="a">{a}</div></details>' for q, a in qa)
        faq_html = f'''
<section class="section alt" id="faq">
  <div class="wrap">
    <div class="section-head"><h2>자주 묻는 질문</h2></div>
    <div class="faq">{items}</div>
    <p class="note mt-3">다른 질문은 <a class="text-link" href="../faq.html">자주 묻는 질문 모음</a>에 분야별로 정리해 두었습니다. 여기서 다루지 못한 내용은 <a class="text-link" href="../contact.html">상담문의</a>로 알려주시면 건물 상황에 맞춰 정리해 드립니다.</p>
  </div>
</section>'''

    mod = ''
    if p['modified'] != p['date']:
        mod = f'<span>고친 날 <time datetime="{p["modified"]}">{dot(p["modified"])}</time></span>'
    byline = '''
<div class="byline-box">
  <p><strong>지유공간개발 편집</strong>주식회사 지유공간개발이 건물관리와 공실 상담 현장에서 쓰는 기준을 정리합니다. 연계법인 ㈜지유코퍼레이션이 35년 넘게 건물을 관리하며 쌓은 실무 기준을 바탕으로 쓰고, 법령과 통계는 글 안에 기준 시점을 적어 두었습니다. 바뀐 내용은 확인하는 대로 고칩니다.</p>
  <p class="links"><a class="text-link" href="../about.html">회사소개</a><a class="text-link" href="../insights.html">인사이트 전체</a><a class="text-link" href="../glossary.html">용어사전</a></p>
</div>'''

    main = f'''<section class="page-hero">
  <div class="wrap">
    <div class="crumb"><a href="../index.html">홈</a> › <a href="../insights.html">인사이트</a> › <span>{p['cat']}</span></div>
    <h1>{p['h1']}</h1>
    <p class="lede">{p['lede']}</p>
    <div class="post-meta"><span><time datetime="{p['date']}">{dot(p['date'])}</time></span>{mod}<span>읽는 데 {p['read']}</span><span>지유공간개발 편집</span></div>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="post">
      <article class="post-body">
{summ_html}{p['body']}{byline}
      </article>
      <aside class="post-aside">
        <h4>함께 보면 좋은 글</h4>
        <ul>{rel}</ul>
        {terms_html}
        <div class="ask">
          <p>건물 주소와 층별 현황만 알려주셔도 첫 상담이 가능합니다.</p>
          <a class="btn btn-point btn-sm" href="../contact.html">상담 신청하기</a>
        </div>
      </aside>
    </div>
  </div>
</section>{faq_html}'''
    ld = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": p['title'], "description": p['desc'],
         "abstract": ' '.join(summ) if summ else p['desc'],
         "datePublished": p['date'], "dateModified": p['modified'],
         "inLanguage": "ko-KR",
         "image": {"@type": "ImageObject", "url": f"{SITE}/assets/img/{p['og']}.webp", "width": 1600, "height": 900},
         "author": AUTHOR, "publisher": ORG,
         "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "지유공간개발", "url": SITE + "/"},
         "mainEntityOfPage": {"@type": "WebPage", "@id": f"{SITE}/{path}"},
         "articleSection": p['cat'], "keywords": p['keywords'],
         "about": [{"@type": "DefinedTerm", "name": TERM[a][0], "url": f"{SITE}/glossary.html#{a}"}
                   for a in POST_TERMS.get(p['slug'], []) if a in TERM],
         "wordCount": p['chars']},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "인사이트", "item": SITE + "/insights.html"},
            {"@type": "ListItem", "position": 3, "name": p['h1'], "item": f"{SITE}/{path}"}]},
    ]
    if qa:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in qa]})
    n = write(path, f"{p['title']} | 지유공간개발", p['desc'], main, 1, p['og'], ld, p['keywords'])
    print(f"  {path}  본문 {p['chars']:,}자 · {p['read']} / 파일 {n // 1024}KB")


# ---------- 목록 ----------
def li(p, prefix='insights/'):
    return f'''<li><a href="{prefix}{p['slug']}.html">
      <span class="cat">{p['cat']}</span>
      <span><h3>{p['h1']}</h3><p>{p['desc']}</p><span class="meta">{dot(p['date'])} · 읽는 데 {p['read']}</span></span>
    </a></li>'''


chips = ''.join(f'<a href="#cat-{i}">{name} <span>{sum(1 for p in POSTS if p["cat"] == c)}</span></a>'
                for i, (c, name, _) in enumerate(CATS))
groups = ''
for i, (c, name, desc) in enumerate(CATS):
    ps = [p for p in POSTS if p['cat'] == c]
    if not ps:
        continue
    groups += f'''
<section class="section{' alt' if i % 2 else ''}" id="cat-{i}">
  <div class="wrap">
    <div class="section-head"><h2>{name}</h2><p class="lede">{desc}</p></div>
    <ul class="post-list">{''.join(li(p) for p in ps)}</ul>
  </div>
</section>'''

latest = POSTS[0]
main = f'''<section class="page-hero">
  <div class="wrap">
    <div class="crumb"><a href="index.html">홈</a> › <span>인사이트</span></div>
    <h1>건물을 가진 분들이 실제로 묻는 것들</h1>
    <p class="lede">관리 현장과 공실 상담에서 반복해서 나오는 질문을 글로 정리했습니다. 위탁 견적서 읽는 법, 관리 인원 산정, 법정점검 일정, 관리비 산정과 절감, 공실의 원인과 임차인 유치, 임대차 만기, 용도변경과 노후 건물 공사 순서까지 — 실제 업무에서 쓰는 기준 그대로 적었습니다.</p>
    <nav class="chip-nav" aria-label="주제별로 보기">{chips}<a href="faq.html">자주 묻는 질문</a><a href="glossary.html">용어사전</a></nav>
  </div>
</section>{groups}
<section class="section tight">
  <div class="wrap">
    <div class="res-links">
      <a href="faq.html"><small>분야별 문답</small><strong>자주 묻는 질문 모음</strong><span>회사·상담, 시설관리, 관리비, 공실·임대차, 개발·공사까지 한곳에서 찾아보십시오.</span></a>
      <a href="glossary.html"><small>건물관리 · 부동산</small><strong>용어사전</strong><span>FM·PM·NOI·렌트프리·용도변경처럼 자주 나오는 말을 짧게 풀었습니다.</span></a>
      <a href="areas.html"><small>서울 · 경기 · 인천</small><strong>서비스 지역</strong><span>지역별로 현장 방문과 관리 방식을 어떻게 하는지 안내합니다.</span></a>
    </div>
    <p class="note mt-6">새 글은 <a class="text-link" href="rss.xml">RSS</a>로도 받아 보실 수 있습니다. 여기에 없는 내용이라도 건물 상황을 알려주시면 정리해 드립니다.</p>
  </div>
</section>'''

ld = [
    {"@context": "https://schema.org", "@type": "CollectionPage",
     "name": "인사이트 | 지유공간개발", "url": SITE + "/insights.html", "inLanguage": "ko-KR",
     "description": "건물관리·법정점검·관리비·공실·임대차·용도변경·노후건물 개선에 대해 지유공간개발이 실무에서 쓰는 기준을 정리한 글 모음입니다.",
     "dateModified": max(p['modified'] for p in POSTS),
     "isPartOf": {"@id": SITE + "/#website"},
     "publisher": ORG,
     "mainEntity": {"@type": "ItemList", "numberOfItems": len(POSTS), "itemListElement": [
         {"@type": "ListItem", "position": i + 1, "name": p['h1'],
          "url": f"{SITE}/insights/{p['slug']}.html"} for i, p in enumerate(POSTS)]}},
    {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "인사이트", "item": SITE + "/insights.html"}]},
]
n = write('insights.html', '인사이트 — 건물관리·법정점검·공실·임대차 실무 자료 | 지유공간개발',
          '건물관리 위탁 견적서 읽는 법, 관리 인력 산정, 건물 법정점검 주기, 관리비 산정과 절감, 관리업체 고르는 법, 공실 원인과 임차인 유치, 상가 임대차 만기, 용도변경, 노후 건물 공사 순서 — 지유공간개발이 실무에서 쓰는 기준을 정리했습니다.',
          main, 0, 'dev-design-meeting', ld,
          '건물관리, 시설관리, 건물 법정점검, 관리비 절감, 건물관리 업체, 공실 해결, 상가 임대차, 렌트프리, 용도변경, 노후건물 개선, 꼬마빌딩 관리')
print(f"  insights.html  {n // 1024}KB")
print(f"\n총 {len(POSTS)}편 + 목록 1개 생성")

# 링크·대표 주소·사이트맵의 .html 을 떼어 실제 열리는 주소와 맞춘다 (서치 콘솔 '리디렉션이 포함된 페이지' 방지)
import subprocess as _sp
_sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clean_urls.py'),
         os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'guspace.kr'], check=False)
