# -*- coding: utf-8 -*-
r"""벤전스 글자 코드 (2026-12-16): 한글 = 2바이트(앞 0x80~0x9F, 뒤 0xA0~0xFF), 번호 = data/charmap.tsv 고정
  번호 0~93 = ASCII '!'~'~' 자리(한글이 든 문장은 영숫자도 우리 글꼴로 그림 — 훅이 ASCII 를 이 번호로 바꿈, 글 파일엔 ASCII 그대로)
  이어서 HUD 에 나오는 음절(표적 이름·결과·비행 알림) → 나머지 비행 음절(무전) → 메뉴에만 나오는 음절 : 비행 쪽 글꼴은 앞부분만 실음
  python tools/kenc.py update"""
import os, sys, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CM = os.path.join(R, 'data', 'charmap.tsv'); NA = 94
def code(n): return bytes([0x80 + n // 96, 0xA0 + n % 96])
def load():
    L = [l.rstrip('\n').split('\t')[1] for l in open(CM, encoding='utf-8') if not l.startswith('#')]; return {c: i for i, c in enumerate(L)}
def is_ko(c): return '가' <= c <= '힣'
def groups():
    """(HUD, 비행, 전체) 음절 집합"""
    def rd(k):
        D = {}
        for l in open(os.path.join(R, 'data', 'tr', k + '.tsv'), encoding='utf-8'):
            if '\t' in l and l[0] != '#': a, b = l.rstrip('\n').split('\t', 1); D[a] = b
        return D
    ui = rd('ui'); game = {l.split('\t')[1] for l in open(os.path.join(R, 'data', 'src', 'ui.tsv'), encoding='utf-8') if l.startswith('GAME.OVL')}
    S = lambda it: {c for t in it for c in t if is_ko(c)}
    hud = S(rd('cw').values()) | S(v for k, v in ui.items() if k in game); fl = hud | S(rd('msg').values()) | S(rd('txt').values()) | S(open(os.path.join(R, 'data', 'sub', 'voice_ko.txt'), encoding='utf-8').read().split('\n', 1)[1:])
    al = fl | S(ui.values()) | S(rd('vue').values()) | S(rd('slr').values())
    for f in glob.glob(os.path.join(R, 'data', 'sub', '*_ko.txt')): al |= S(open(f, encoding='utf-8')); 
    return hud, fl, al
def update():
    M = load() if os.path.exists(CM) else {chr(0x21 + i): i for i in range(NA)}; n0 = len(M)
    for g in groups():
        for c in sorted(g):
            if c not in M: M[c] = len(M)
    assert len(M) <= 32 * 96
    with open(CM, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# 번호\t글자\t코드\n'); [f.write(f'{i}\t{c}\t{code(i).hex()}\n') for c, i in sorted(M.items(), key=lambda x: x[1])]
    hud, fl, al = groups(); print('글자', len(M), '(새로', len(M) - n0, ') HUD 끝', limit(hud, M), '비행 끝', limit(fl, M))
def limit(g, M): return max(M[c] for c in g) + 1
def enc(s, M=None):
    M = M or load(); out = bytearray()
    for c in s:
        if is_ko(c): out += code(M[c])
        elif ord(c) < 0x80: out.append(ord(c))
        else: raise ValueError(f'인코딩 불가 {c!r} in {s[:40]}')
    return bytes(out)
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); update()
