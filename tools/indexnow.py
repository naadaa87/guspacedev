# -*- coding: utf-8 -*-
"""바뀐 페이지 주소를 IndexNow 로 검색엔진(네이버·빙 등)에 바로 알린다.

GitHub Actions(.github/workflows/indexnow.yml)가 main 에 올라올 때마다 실행한다.
  - 기본: 직전 커밋 대비 바뀐 HTML 페이지만 알림
  - INDEXNOW_ALL=1: sitemap.xml 의 모든 주소를 알림
키 파일은 사이트 최상위의 32자리 16진수 이름 .txt 파일이다(seo_geo.py 가 만든다).
"""
import os, re, json, subprocess, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'guspace.kr'
SITE = 'https://' + HOST
os.chdir(ROOT)

key = next(f[:-4] for f in os.listdir('.') if re.fullmatch(r'[0-9a-f]{32}\.txt', f))
loc = re.findall(r'<loc>([^<]+)</loc>', open('sitemap.xml', encoding='utf-8').read())

if os.environ.get('INDEXNOW_ALL') == '1':
    urls = loc
else:
    try:
        changed = subprocess.run(['git', 'diff', '--name-only', 'HEAD~1', 'HEAD'],
                                 capture_output=True, text=True, check=True).stdout.split()
    except subprocess.CalledProcessError:
        changed = []
    def url(p):
        if p == 'index.html':
            return SITE + '/'
        return SITE + '/' + p[:-5]
    urls = [url(p) for p in changed if p.endswith('.html') and url(p) in loc]
    if 'sitemap.xml' in changed and not urls:
        urls = loc

if not urls:
    print('알릴 주소가 없습니다.')
    raise SystemExit(0)

body = json.dumps({'host': HOST, 'key': key, 'keyLocation': f'{SITE}/{key}.txt', 'urlList': urls[:10000]}).encode()
for endpoint in ('https://api.indexnow.org/indexnow', 'https://searchadvisor.naver.com/indexnow'):
    req = urllib.request.Request(endpoint, data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(endpoint, r.status, f'{len(urls)}개 주소')
    except Exception as e:  # 한 곳이 실패해도 나머지는 보낸다
        print(endpoint, '실패:', e)
