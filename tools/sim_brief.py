# -*- coding: utf-8 -*-
"""브리핑 줄 나누기 전수 + 화면 그림 (2026-12-16): python tools/sim_brief.py <그리기 함수 주소>"""
import sys; from sim import *; import build_ui, build_front as F; from PIL import Image
sys.stdout.reconfigure(encoding='utf-8'); ovl = rd('work', 'build', 'FRONT.OVL'); ST = 0x800AD2A0
B = [(off, en, ko) for f, off, en, w, ko in build_ui.load() if f == 'FRONT.OVL' and off >= 0x4F824]; m = Sim('브리핑', 'FRONT.OVL'); mx = [0, 0]; gap = []; n = 0
import kenc; M = kenc.load(); BUF = 0x80120000
for off, en, ko in B:
    t = kenc.enc(build_ui.N(ko), M); t = t.split(b'********')
    for part in t:
        m.mu.mem_write(P(BUF), part + b'\0'); m.w(F.FB, 0x114); v = m.call(F.WRAP_FN, BUF, ST); k = m.r(ST + 8); L = []
        for i in range(k):
            b = bytes(m.mu.mem_read(P(ST + 0x34 + 64 * i), 64)).split(b'\0')[0]; L.append(b); g, c = m.r(ST + 0x8CC + 4 * i), struct.unpack('<i', struct.pack('<I', m.r(ST + 0x994 + 4 * i)))[0]
            if c > 0: gap.append((g / c, off, b))
        a = b''.join(L).replace(b' ', b''); want = part.replace(b'\r\n', b'').replace(b' ', b''); assert a == want, (hex(off), len(a), len(want)); mx = [max(mx[0], k), max(mx[1], *map(len, L))]; n += 1
gap.sort(reverse=True); print('조각', n, '최대 줄', mx[0], '최대 바이트', mx[1], '낱말 틈 여분 최대(px)', [(round(g, 1), hex(o)) for g, o, b in gap[:6]])
fn = int(sys.argv[1], 16); ims = []
for k, y in ((1, 0x80), (33, 0x80), (33, 0x60)):
    m = Sim('브리핑', 'FRONT.OVL'); t = kenc.enc(build_ui.N(B[k][2]), M).split(b'********')[0]; m.mu.mem_write(P(BUF), t + b'\0'); m.w(F.FB, 0x114); m.call(F.WRAP_FN, BUF, ST); m.w(ST + 0x10, y); m.w(ST + 0xC, m.r(ST + 8)); m.w(ST + 0x14, 64)
    ot = m.r(0x800C5CE4)
    for i in range(0x40): m.w(ot + 4 * i, (P(ot) + 4 * (i - 1)) if i else 0xFFFFFF)
    try: m.call(fn)
    except Exception as e: print('그리기 멈춤', e, hex(m.mu.reg_read(UC_MIPS_REG_PC)))
    pr = m.prims(ot + 4 * 0x3F); print('프리미티브', len(pr), '올림', len(m.log)); ims.append(m.render(pr, (640, 480))[40:420])
Image.fromarray(np.concatenate(ims)).save(os.path.join(R, 'work', 'sim_brief.png'))
