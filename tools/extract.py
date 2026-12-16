# -*- coding: utf-8 -*-
r"""벤전스 번역 대상 추출 (2026-12-16, 1편 tools/extract.py 옮김) — work/rsc/ → data/src/*.tsv (id·원문·메모)
  종류: msg 무전(마지막 탭 뒤, «;» 주석 줄 제외) · txt 미션 목표 화면(줄) · cw objective_text·newname · vue 함선 자료 · slr 행성 이름 · credits(⛔허락 없이 번역 금지)
  왕복 검사 포함. rebuild() 는 빌더가 그대로 씀"""
import os, re, sys, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RSC = os.path.join(R, 'work', 'rsc')
def lines(b): return re.split(rb'(?<=\n)', b)
def msg(b):
    out = []
    for i, l in enumerate(lines(b)):
        m = re.match(rb'^((?:\d+|MESSAGE)[ \t][^\r\n]*\t)([^\t\r\n\x00]*)([\r\n\x00]*)$', l)
        if m and re.search(rb'[A-Za-z]', m.group(2)): out.append((i, m.group(1), m.group(2), m.group(3)))
    return out
def txt(b):
    out = []
    for i, l in enumerate(lines(b)):
        m = re.match(rb'^([^\r\n\x00]*)([\r\n\x00]*)$', l)
        if m and re.search(rb'[A-Za-z]', m.group(1)): out.append((i, b'', m.group(1), m.group(2)))
    return out
def keyed(keys):
    def f(b):
        out = []
        for i, l in enumerate(lines(b)):
            m = re.match(rb'^((?:' + keys + rb')[ \t]+)([^\r\n\x00]*?)([ \t]*[\r\n\x00]*)$', l)
            if m and m.group(2): out.append((i, m.group(1), m.group(2), m.group(3)))
        return out
    return f
KINDS = [('msg', '*.MSG', msg), ('txt', '*.TXT', txt), ('cw', '*.CW', keyed(rb'objective_text|newname')), ('vue', '*.VUE', keyed(rb'v[a-z]+\d*'))]
def rebuild(b, rule, tr):
    L = lines(b)
    for i, a, t, z in rule(b): L[i] = a + tr.get(i, t) + z
    return b''.join(L)
def slr(b): return [(k, b[k * 0x50 + 4:k * 0x50 + 24].split(b'\0')[0]) for k in range(len(b) // 0x50) if b[k * 0x50:k * 0x50 + 4] == b'PLNT']
def write(kind, rows): open(os.path.join(R, 'data', 'src', kind + '.tsv'), 'w', encoding='utf-8', newline='\n').write('# id\t원문\t메모\n' + '\n'.join(rows) + '\n')
def main():
    for kind, pat, rule in KINDS:
        rows = []
        for f in sorted(glob.glob(os.path.join(RSC, pat)), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', os.path.basename(p))]):
            b = open(f, 'rb').read(); assert rebuild(b, rule, {}) == b, f
            rows += [f"{os.path.basename(f)}:{i}\t{t.decode('latin1')}\t{a.decode('latin1').split()[0] if kind != 'msg' and a else ''}" for i, a, t, z in rule(b)]
        write(kind, rows); print(kind, len(rows), '고유', len({r.split('\t')[1] for r in rows}))
    S = slr(open(os.path.join(RSC, 'ALL.SLR'), 'rb').read()); write('slr', [f"ALL.SLR:{k}\t{t.decode('latin1')}\t" for k, t in S]); print('slr', len(S))
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); main()
