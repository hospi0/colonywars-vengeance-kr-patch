# -*- coding: utf-8 -*-
"""비행 화면 무전·경고 줄·일시 정지 글 그림 (2026-12-16) → work/sim_hud.png"""
import sys; from sim import *; import kenc, build_text as B, build_ui as U, build_game as G; from PIL import Image
sys.stdout.reconfigure(encoding='utf-8'); M = kenc.load(); tm = B.trmap('msg'); msgs = list(tm.values()); ui = U.trmap('ui') if hasattr(U, 'trmap') else B.trmap('ui'); ims = []; S = 0x801E8000
def ot_reset(m): ot = m.r(0x800457BC); [m.w(ot + 4 * i, (P(ot) + 4 * (i - 1)) if i else 0xFFFFFF) for i in range(64)]; return ot
long_ = sorted(msgs, key=lambda x: -len(kenc.enc(x, M)))[:1] + [tm['Mission Objectives: Ensure the civilian convoy reaches its destination safely. You are cleared to take offensive actions against any hostile craft.']]
for k, t in enumerate(long_):
    m = Sim('미션시작 (2)', 'GAME.OVL'); m.skip = {0x80015AB0: 1}; ot = ot_reset(m); b = kenc.enc(t, M)
    for i in range(4): m.mu.mem_write(P(0x80041AD0 + 0x120 * i), bytes(0x120))
    for a in (0x80034AE4, 0x80034AE8): m.w(a, 0)
    m.mu.mem_write(P(0x800550F8), struct.pack('<h', 1)); m.mu.mem_write(P(S), b + b'\0'); m.call(0x8002EC5C, S, 0, 300)
    L = []
    for i in range(4):
        n = struct.unpack('<h', m.mu.mem_read(P(0x80041BE2 + 0x120 * i), 2))[0]
        if n: L.append(n); m.mu.mem_write(P(0x80041BE4 + 0x120 * i), struct.pack('<h', n if k or i < 2 else 20))
    for _ in range(1): m.call(0x800CCEF8)
    nm = [kenc.enc(x, M) for x in (ui['%s entering sector'].replace('%s', '부족 무장선'), ui['%s  Is under attack'].replace('%s', '해군 민간 수송선'), ui['%s has been stunned'].replace('%s', '클라인'), ui['Shields destroyed'])]
    m.mu.mem_write(P(0x8011E888), bytes(8))
    for x in nm: m.mu.mem_write(P(S), x + b'\0'); m.call(0x800CD5EC, S)
    m.w(0x8011CAD8, 0); m.w(0x80059D10, 0); m.call(0x800CD6F8)
    for j, (en, fb) in enumerate((('PAUSED', 2), ('Continue', 0x1A9), ('Restart', 0x1A9), ('Audio Options', 0x1A9), ('MISSION OBJECTIVES' if 0 else 'Quit', 0x1A9))):
        m.w(G.FB, fb); m.mu.mem_write(P(S), kenc.enc(ui[en], M) + b'\0'); m.call(0x800D7B34 if not j else 0x800D7848, S, 60, 155 + 18 * j if j else 140)
    pr = m.prims(ot + 4 * 63); ims.append(m.render(pr, (512, 240))); print('줄 바이트', L, '프리미티브', len(pr), '올림', len(m.log))
I = Image.fromarray(np.concatenate(ims)); I.resize((1024, 960), 0).save(os.path.join(R, 'work', 'sim_hud.png'))
