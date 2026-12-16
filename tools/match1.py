# -*- coding: utf-8 -*-
r"""1편 코드 주소 → 벤전스 주소 (2026-12-16): 즉시값·절대 주소를 가린 명령열 비교
  python tools/match1.py exe|fe|game <1편 주소16진>[:길이(명령 수)] …"""
import sys, struct, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = os.path.join(R, '..', 'colonywars-kr-patch')
def words(p, h): d = open(p, 'rb').read()[h:]; return struct.unpack('<%dI' % (len(d) // 4), d[:len(d) // 4 * 4])
A = {'exe': (words(O + '/work/disc0/SLUS_005.43', 0x800), 0x80010000), 'fe': (words(O + '/work/rsc/FRONT.OVL', 0), 0x800744A8), 'game': (words(O + '/work/rsc/GAME.OVL', 0), 0x800744A8)}
V = {'exe': (words(R + '/work/disc0/SLUS_007.22', 0x800)[:0x67468 // 4], 0x80010000), 'fe': (words(R + '/work/rsc/FRONT.OVL', 0), 0x80077468), 'game': (words(R + '/work/rsc/GAME.OVL', 0), 0x80077468)}
def mask(w):
    op = w >> 26
    if op in (2, 3): return op << 26
    if op == 0xF: return w & 0xFFFF0000
    if op in (9, 13) or op >= 0x20: return w & 0xFFFF0000
    return w
MV = {k: [mask(w) for w in v[0]] for k, v in V.items()}
def find(src, addr, n):
    W, B = A[src]; i = (addr - B) // 4; pat = [mask(w) for w in W[i:i + n]]; out = []
    for k, M in MV.items():
        for j in range(len(M) - n):
            if M[j] == pat[0] and M[j + 1] == pat[1]:
                s = sum(a == b for a, b in zip(pat, M[j:j + n]))
                if s >= n * .7: out.append((round(s / n, 2), k, hex(V[k][1] + 4 * j)))
    return sorted(out, reverse=True)[:4]
if __name__ == '__main__':
    src = sys.argv[1]
    for a in sys.argv[2:]:
        a, _, n = a.partition(':'); n = int(n or 24); print(a, n, find(src, int(a, 16), n))
