# -*- coding: utf-8 -*-
"""번역 전수 검사 (2026-12-16): 조사 받침 호응(Kiwi) · 용어 · 토큰 · 이중 공백"""
import os, re, sys; from kiwipiepy import Kiwi
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import todo
K = Kiwi(); B = lambda c: (ord(c) - 0xAC00) % 28 if '가' <= c <= '힣' else None
NEED = {'을': 1, '를': 0, '은': 1, '는': 0, '이': 1, '가': 0, '과': 1, '와': 0, '으로': 2, '로': 3, '이라': 1, '라': 0}
OKW = set('마을 가을 노을 결과 효과 성과 초과 통과 차이 사이 나이 높이 길이 깊이 아이 놀이 종이 먹이 별로 따로 바로 서로 새로 홀로 스스로 그대로 도로 진로 경로 항로 추가 허가 평가 대가 국가 작은 적은 좋은 높은 많은 같은 깊은 얕은 젊은 짙은'.split())
def josa(t):
    """낱말 끝 글자가 조사 꼴이고 앞 글자 받침과 안 맞는 것. «는» 은 용언 어미(있는·찾는…)를 Kiwi 로 가름"""
    out = []
    for m in re.finditer(r'[가-힣]+', t):
        w = m.group()
        if w in OKW or len(w) < 2: continue
        for j in ('으로', '을', '를', '은', '는', '이', '가', '과', '와', '로'):
            if not w.endswith(j) or len(w) <= len(j): continue
            b = B(w[-len(j) - 1]); x = {'을': b == 0, '를': b > 0, '은': b == 0, '는': b > 0, '이': b == 0, '가': b > 0, '과': b == 0, '와': b > 0, '으로': b in (0, 8), '로': b not in (0, 8)}[j]
            if j == '로' and w.endswith('으로'): x = False
            if x and j == '는' and (K.tokenize(w)[-1].tag.startswith('E')): x = False
            if x and not (last_ok(w)): out.append(t[max(0, m.start() - 6):m.end() + 3])
            break
    return out
def last_ok(w): return any(w.endswith(o) for o in OKW)
bad = ['해군를 파괴하라', '전함가 온다', '임무을 마쳤다', '크론와 함께', '플랫폼로 옮겨라', '게이트으로 탈출', '기뢰은 위험하다', '연맹는 강하다']
print('심은 오류 검출', sum(bool(josa(x)) for x in bad), '/', len(bad))
TERM = [('Gallonigher', '갈로니거'), ('Boreas', '보레아스'), ('Cronus', '크로노스'), ('Alpha-Centauri', '알파 센타우리'), ('Kron', '크론'), ('Mertens', '머텐스'), ('Klein', '클라인'), ('Becks', '벡스'), ('Drake', '드레이크'), ('Watch', '감시대'), ('Widowmaker', '위도우메이커'), ('jumpgate', '점프 게이트'), ('warp ?hole', '워프 홀'), ('seismic lance', '진동 랜스'), ('leech beam|leach beam', '흡수 광선'), ('super-gun|supergun', '초대형포'), ('Navy', '해군'), ('League', '연맹'), ('battleship', '전함'), ('sentinel', '센티널'), ('tribe|tribal', '부족'), ('asteroid', '소행성'), ('Ops\\b', '작전본부'), ('probe', '탐사'), ('web lock', '웹 록'), ('grapple', '그래플')]
for k in ('ui', 'msg', 'txt', 'cw', 'vue'):
    D = todo.rd(os.path.join(todo.R, 'data', 'tr', k + '.tsv'))
    for en, ko in D.items():
        t = re.sub(r'\{CR\}|\{LF\}', ' ', ko).replace('_', ' ')
        for j in josa(t): print(k, '조사', j)
        for e, h in TERM:
            if re.search(e, en.replace('_', ' '), re.I) and h not in t and not (h == '해군' and re.search('navy command|naval', en, re.I)): print(k, '용어', e, '|', en[:70].replace('{CR}{LF}', ' '), '→', t[:70])
        if re.search(r'\S  \S', t) and '  ' not in en.replace('{CR}{LF}', ' '): print(k, '공백', t[:60])
