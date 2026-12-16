# -*- coding: utf-8 -*-
"""공용 음성 자막 훅 검사 (2026-12-16): 번호마다 7번째 인자가 맞는 글로 채워지는지, 원래 글이 있으면 그대로인지"""
import sys; from sim import *; import kenc, build_game as G; sys.stdout.reconfigure(encoding='utf-8'); M = kenc.load(); _, gi, _ = G.build(); VO = int(gi['C']['VO'], 16)
m = Sim('미션시작', 'GAME.OVL'); B = m.r(0x8011DF98); V = dict(l.rstrip('\n').split('|') for l in open(os.path.join(R, 'data', 'sub', 'voice_ko.txt'), encoding='utf-8') if l[0] != '#'); got = []
m.mu.hook_add(UC_HOOK_CODE, lambda uc, a, s, _: (got.append(m.r(uc.reg_read(UC_MIPS_REG_SP) + 0x18)), uc.reg_write(UC_MIPS_REG_PC, uc.reg_read(UC_MIPS_REG_RA))) if a | 0x80000000 == 0x8001E818 else None); bad = 0
st = lambda p: bytes(m.mu.mem_read(P(p), 200)).split(b'\0')[0]
print('목차', hex(B), [hex(m.r(B + 0x10 + 24 * 24 + 4 * i)) for i in range(6)])
for k in range(0, 540):
    for pre in (0, 0x801E8000):
        m.w(0x801F0000 + 0x18, pre); m.call(VO, B + 0x10 + 24 * k, 0, 0, 0); g = got.pop(); w = kenc.enc(V[str(k)], M) if str(k) in V else b''; bad += (g != pre) if pre else (st(g) if g else b'') != w
print('검사', 540 * 2, '어긋남', bad, '글', len(V))
