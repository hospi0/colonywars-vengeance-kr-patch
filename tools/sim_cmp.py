# -*- coding: utf-8 -*-
"""영어 문자열 = 원래 렌더러와 램 결과 같음 검사 + 한글 폭·올리기 (2026-12-16)"""
import sys; import numpy as np
from sim import *; import kenc, json, build_game as G, build_front as F
sys.stdout.reconfigure(encoding='utf-8'); STR, ST = 0x801E8000, 0x801E9000; en = b'Hello [Pilot] 123, ready? HUD-7'; ko = kenc.enc('적 전투기 HUD 3대 [격추] 완료!')
def one(state, ovl, fn_o, fn_n, s, args, fb, FBA):
    out = []; L = ((False, fn_o), (True, fn_n))
    for new, fn in L if s is en else (L[1], L[1]):
        m = Sim(state, ovl, new); m.mu.mem_write(P(STR), s + b'\0'); m.w(FBA, fb); m.mu.mem_write(P(ST), struct.pack('<6i', 40, 100, 0x808080, 0, 0, 200)); v = m.call(fn, *args); out.append((m, v, np.frombuffer(m.mem(), 'u1')))
    (a, va, A), (b, vb, B) = out; d = np.nonzero(A != B)[0]; t = b.tail; o = P(BASE); d = [i for i in d if not (o <= i < t[1]) and not 0x1E7000 <= i < 0x1F0000 and not P(hook.TABLE) + 30 <= i < P(hook.TABLE) + 32]
    return va, vb, d, b
_, gi, _ = G.build(); cp = {int(k, 16): int(v, 16) for k, v in gi['cp'].items()}; C = lambda n: int(gi['C'][n], 16)
print('== 비행')
for fb in (2, 0x56, 0xFC):
    for nm, fn, args in (('③', 0x8001D760, (STR, ST)), ('①c', 0x8001DB24, (STR, 40, 100)), ('①c 배치', 0x8001DB24, (STR, 40, 0)), ('①b', 0x8001DAD0, (STR, 60)), ('①', 0x8001DAA0, (STR,)), ('폭', 0x8001DC4C, (STR,))):
        va, vb, d, _ = one('미션시작', 'GAME.OVL', fn, C(f'T{fn:08x}'), en, args, fb, G.FB); k = one('미션시작', 'GAME.OVL', fn, C(f'T{fn:08x}'), ko, args, fb, G.FB)
        print(fb, nm, '영어', va, vb, '램 차이', len(d), [hex(0x80000000 + i) for i in d[:4]], '| 한글 값', k[1], '올림', len(k[3].log), k[3].log[:1])
for fb in (2, 0x56, 0x1A9):
    for nm, fn in (('일시정지', 0x800D7848), ('제목', 0x800D7B34)):
        va, vb, d, _ = one('미션시작', 'GAME.OVL', fn, fn, en, (STR, 40, 100), fb, G.FB); k = one('미션시작', 'GAME.OVL', fn, fn, ko, (STR, 40, 100), fb, G.FB)
        print(hex(fb), nm, '영어', va == vb, '램 차이', len(d), '| 올림', len(k[3].log), '표항목', struct.unpack('<8h', k[3].mem()[P(int(gi['V']['SCR'], 16)):][:16]))
print('== 메뉴')
for fb in (0x53, 0x114, 0):
    for nm, fn, args in (('폭', 0x800A59D0, (STR,)), ('폭[]', 0x800A67D8, (STR,)), ('기본', 0x800A5E18, (STR, 40, 100, 0x808080)), ('줄', 0x800A6500, (STR, 40, 100, 0x808080, 0, 0)), ('양쪽', 0x800A68D4, (STR, ST)), ('위 잘림', 0x800A6CF8, (STR, ST, 5)), ('아래 잘림', 0x800A7190, (STR, ST, 6))):
        va, vb, d, _ = one('브리핑', 'FRONT.OVL', fn, fn, en, args, fb, F.FB); k = one('브리핑', 'FRONT.OVL', fn, fn, ko, args, fb, F.FB)
        print(hex(fb), nm, '영어', va, vb, '램 차이', len(d), [hex(0x80000000 + i) for i in d[:4]], '| 한글 값', k[1], '올림', len(k[3].log))
