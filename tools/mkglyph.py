# -*- coding: utf-8 -*-
r"""글자 그림 (2026-12-16) — 1편에서 하스피가 확정한 글꼴: 무전 갈무리9(10) 가로 1px 굵게 · HUD 갈무리7(8) · 메뉴 갈무리11(12), 안티 없음
  형식: 글자마다 가로 W×세로 H 비트를 줄 순서로 이어 담음(아래 비트 = 왼쪽), 바이트 맞춤 → 글자당 (W*H+7)//8 B. 전진폭: 한글은 고정, ASCII 94자는 표"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools')); import kenc
FD = r'C:\claude\utils\font\Galmuri-v2.40.3' + '\\'
SETS = {'radio': (FD + 'Galmuri9.ttf', 10, True, 11), 'hud': (FD + 'Galmuri7.ttf', 8, False, 8), 'menu': (FD + 'Galmuri11.ttf', 12, False, 12)}
def draw(c, kind):
    path, size, bold, adv = SETS[kind]; F = ImageFont.truetype(path, size); im = Image.new('1', (32, 32)); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((4, 4), c, 1, font=F)
    a = np.array(im); g = a.copy()
    if bold: g[:, 1:-1] |= a[:, :-2] & ~a[:, 2:]                  # 1px 틈은 안 메움
    if not kenc.is_ko(c): adv = int(F.getlength(c)) + bold
    xs = np.nonzero(g.any(0))[0]
    if xs[0] < 4: g = np.roll(g, 4 - xs[0], 1); xs = np.nonzero(g.any(0))[0]
    return g, max(adv, xs[-1] - 4 + 1 + (0 if kenc.is_ko(c) else 1))
def make(kind, n):
    """앞에서 n 글자 → dict(data, W, H, stride, adv(한글), advs(ASCII 94B), top)"""
    M = kenc.load(); L = sorted(M, key=M.get)[:n]; G = [draw(c, kind) for c in L]
    ko = [g for c, (g, a) in zip(L, G) if kenc.is_ko(c)]; r = np.nonzero(np.any(ko, 0).any(1))[0]; y0 = r[0]
    al = np.nonzero(np.any([g for g, a in G], 0).any(1))[0]; y1 = al[-1]; w = np.nonzero(np.any([g for g, a in G], 0).any(0))[0][-1] - 4 + 1
    cut = [c for c, (g, a) in zip(L, G) if g[:y0].any()]; H = y1 - y0 + 1; out = bytearray(); assert w <= 12 and H <= 14, (kind, w, H)
    for g, a in G:
        b = g[y0:y1 + 1, 4:4 + w].ravel(); v = sum(1 << i for i, p in enumerate(b) if p); out += v.to_bytes((w * H + 7) // 8, 'little')
    return dict(data=bytes(out), W=int(w), H=int(H), stride=(w * H + 7) // 8, adv=SETS[kind][3], advs=bytes(a for g, a in G[:94]), n=n, cut=cut, hangul_h=int(r[-1] - r[0] + 1))
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); M = kenc.load(); hud, fl, al = kenc.groups()
    for k, n in (('hud', kenc.limit(hud, M)), ('radio', kenc.limit(fl, M)), ('menu', len(M))):
        m = make(k, n); print(k, n, '칸', m['W'], m['H'], '한글 높이', m['hangul_h'], '바이트', len(m['data']), '윗줄 잘림', m['cut'], 'ASCII 최대폭', max(m['advs']))
