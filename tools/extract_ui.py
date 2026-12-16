# -*- coding: utf-8 -*-
r"""오버레이 속 화면 글 → data/src/ui.tsv (2026-12-16) — 문자열은 4바이트 맞춤, 칸 = 다음 자료 전까지(끝 NUL 빼고)
  FRONT.OVL: 메뉴 글(포인터 표)·미션 이름·브리핑/디브리핑 본문 · GAME.OVL: HUD·알림. 실행 파일에는 FRONT.OVL 과 같은 사본이 있음(빌더가 같이 넣음)"""
import re, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANGES = [('FRONT.OVL', [(0x11F54, 0x11F70), (0x11FBC, 0x11FCC), (0x1251C, 0x13D14), (0x4F824, 0x5C4F0)]),
          ('GAME.OVL', [(0x70, 0xB8), (0xB8, 0xD4), (0x144, 0x154), (0x1AC, 0x1C4), (0x6E4, 0x6F0), (0x724, 0x72C), (0x8D0, 0x8DC), (0x1F20, 0x1F30), (0x2048, 0x2058), (0x256C, 0x31B4), (0xA3D98, 0xA3DA4)])]
SKIP = [(r'^(MISSION CRD|\.CW file select)$', '개발용'), (r'^(E 3 LEVEL SELECT|LEVEL SELECT|Level Select|View Models|Record Demo|Play (Act|End) Movie|Select Mission \d|Select Act)$', '개발용 메뉴 추정'), (r'^(NOT A WEAKSPOT|%d.*%d)$', '디버그')]
def rows():
    out = []
    for nm, L in RANGES:
        b = open(os.path.join(R, 'work', 'rsc', nm), 'rb').read()
        for a, z in L:
            o = a
            while o < min(z, len(b)):
                if b[o] == 0: o += 4; continue
                e = b.index(b'\0', o); s = b[o:e]; n = e
                while n < len(b) and b[n] == 0: n += 1
                n = n // 4 * 4
                if re.fullmatch(rb'[\x20-\x7e\xe9\r\n]+', s) and re.search(rb'[A-Za-z]{2}', s):
                    t = s.decode('latin1').replace('\r', '{CR}').replace('\n', '{LF}'); memo = next((m for r_, m in SKIP if re.search(r_, t)), '')
                    out.append(f'{nm}:{o:06x}\t{t}\t칸{n - o - 1}B' + (' · ' + memo if memo else ''))
                o = max(n, (e // 4 + 1) * 4)
    return out
if __name__ == '__main__':
    r = rows(); open(os.path.join(R, 'data', 'src', 'ui.tsv'), 'w', encoding='utf-8', newline='\n').write('# id(파일:위치)\t원문\t메모\n' + '\n'.join(r) + '\n'); print(len(r))
