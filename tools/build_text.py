# -*- coding: utf-8 -*-
r"""글 파일 재삽입 (2026-12-16): msg·txt·cw·vue·slr + 임무 목표 그림(TIM 54장) → {이름: 새 바이트}"""
import os, sys, glob, struct
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import extract as E, kenc, mkglyph
RS = os.path.join(R, 'work', 'rsc')
TOP = int(np.nonzero(np.any([mkglyph.draw(c, 'menu')[0] for c in '한뷁무를'], 0).any(1))[0][0])      # 한글 잉크 첫 줄
def trmap(k):
    m = {}
    for l in open(os.path.join(R, 'data', 'tr', k + '.tsv'), encoding='utf-8'):
        if l[0] != '#' and '\t' in l: a, b = l.rstrip('\n').split('\t', 1); m[a] = b
    return m
def tim(b, lines):
    """256×(12×줄) 4비트 그림을 한글로 다시 그림. 색: 0 투명, 15 흰색 (갈무리11, 안티 없음)"""
    b = bytearray(b); o = 8 + struct.unpack_from('<I', b, 8)[0]; n, x, y, w, h = struct.unpack_from('<I4h', b, o); assert w == 64 and h == 12 * len(lines), (w, h, lines); px = np.zeros((h, 256), 'u1')
    for r, s in enumerate(lines):
        X = 0
        for c in s:
            if c == ' ': X += 5; continue
            g, a = mkglyph.draw(c, 'menu'); g = g[TOP:TOP + 14, 4:16]
            for yy, xx in zip(*np.nonzero(g)):
                Y = r * 12 + yy
                if 0 <= Y < h and X + xx < 256: px[Y, X + xx] = 15
            X += a
        assert X <= 256, (s, X)
    d = (px[:, ::2] | px[:, 1::2] << 4).astype('u1').tobytes(); b[o + 12:o + 12 + len(d)] = d; return bytes(b)
def build():
    M = kenc.load(); out = {}; L = {}
    for kind, pat, rule in E.KINDS:
        tm = trmap(kind)
        for f in sorted(glob.glob(os.path.join(RS, pat))):
            if os.path.basename(f).startswith('LATEST'): continue
            b = open(f, 'rb').read(); tr = {}
            for i, a, t, z in rule(b):
                en = t.decode('latin1')
                if en in tm: tr[i] = kenc.enc(tm[en], M)
                if kind == 'cw' and a.startswith(b'newname') and i in tr: assert len(tr[i]) <= 25, (tm[en], len(tr[i]))      # 엔진 max name len < 0x1A
            nb = E.rebuild(b, rule, tr); nm = os.path.basename(f)
            if nb != b: out[nm] = nb
            if kind == 'txt':
                p = os.path.join(RS, nm[:-4] + '.TIM'); lines = [tm[t.decode('latin1')] for i, a, t, z in rule(b)]
                if os.path.exists(p): out[nm[:-4] + '.TIM'] = tim(open(p, 'rb').read(), lines); L[nm] = lines
    b = bytearray(open(os.path.join(RS, 'ALL.SLR'), 'rb').read()); tm = trmap('slr')
    for k, t in E.slr(bytes(b)): kb = kenc.enc(tm[t.decode('latin1')], M); assert len(kb) <= 19; b[k * 0x50 + 4:k * 0x50 + 24] = kb.ljust(20, b'\0')
    out['ALL.SLR'] = bytes(b); return out, L
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); O, L = build(); d = {}
    for n, b in O.items(): k = n.rsplit('.', 1)[1]; a = os.path.getsize(os.path.join(RS, n)); x = d.setdefault(k, [0, 0, 0]); x[0] += 1; x[1] += a; x[2] += len(b)
    print(d); from PIL import Image
    ims = [np.frombuffer(O[n][:-4] + b'' if False else O[n], 'u1')[64:].reshape(-1, 128) for n in O if n.endswith('.TIM')][:54]; S = np.zeros((14 * 50, 4 * 260), 'u1')
    for k, a in enumerate(ims): p = np.stack([a & 15, a >> 4], -1).reshape(len(a), -1) * 17; S[k // 4 * 50:k // 4 * 50 + len(p), k % 4 * 260:k % 4 * 260 + 256] = p
    Image.fromarray(S).save(os.path.join(R, 'work', 'tim_kr.png'))
    import extract
    for kind, pat, rule in extract.KINDS[:3]:
        mo = mk = (0, '')
        for f in glob.glob(os.path.join(RS, pat)):
            n = os.path.basename(f)
            for x in rule(open(f, 'rb').read()): mo = max(mo, (len(x[2]), n))
            if n in O:
                for l in O[n].split(b'\n'): mk = max(mk, (len(l.split(b'\t')[-1].strip()), n))
        print(kind, '한 줄 최대 바이트 원본', mo, '번역', mk)
