# -*- coding: utf-8 -*-
"""실기 «글이 안 뜬다» 스테이트 재현 (2026-12-16): 메뉴 글을 그려 VRAM 캐시가 채워지는지 — 실제 LoadImage 본문(0x8006EACC)까지 들어가는 인자 확인"""
import sys; from sim import *; import kenc, build_front as F, build_text as B; from PIL import Image; sys.stdout.reconfigure(encoding='utf-8'); M = kenc.load(); ui = B.trmap('ui')
m = Sim('nt', 'FRONT.OVL'); m.w(hook.TABLE + 28, m.r(hook.TABLE + 28) & 0xFFFF)          # 표가 새로 읽힌 상태(캐시 비움)
print('그리기 전 캐시 자리', np.count_nonzero(m.vram[256:511, 896:959])); ot = m.r(0x800C5CE4)
for i in range(0x40): m.w(ot + 4 * i, (P(ot) + 4 * (i - 1)) if i else 0xFFFFFF)
for en, x, y, fb in (('COLONY WARS: VENGEANCE', 36, 66, 363), ('Logon', 450, 104, 276), ('Restart', 450, 134, 276), ('Demo', 450, 164, 276), ('Credits', 450, 194, 276), ('~ Confirm', 400, 431, 276), ('# Go back', 510, 431, 276), ('{ Go home', 60, 431, 276), ('Center and press ~ button..', 50, 300, 276), ('DEFENSE_TURRET', 50, 330, 276), ('COLONY WARS: VENGEANCE', 300, 330, 276), ('Special Primary ', 50, 365, 83), ('Grapple Gun and Seismic Lance.', 190, 365, 83), ('Act %d Mission 1', 50, 400, 276)):
    m.mu.mem_write(P(0x801E8000), kenc.enc((en[0] + ui[en[1:]] if en[0] in '~#{' else ui[en].replace('%d', '3')) + ('!' if fb == 276 else ''), M) + b'\0'); m.w(F.FB, fb); m.call(0x800A5E18, 0x801E8000, x, y, 0x808080)
print('그린 뒤', np.count_nonzero(m.vram[256:511, 896:959]), '올림', len(m.log)); Image.fromarray(m.render(m.prims(ot + 4 * 0x3F), (640, 480))).save(os.path.join(R, 'work', 'sim_menu.png'))
