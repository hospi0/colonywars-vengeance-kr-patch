# -*- coding: utf-8 -*-
"""번역 안 된 원문 목록 (2026-12-16) — 1편 번역과 같은 원문은 data/tr 에 자동으로 옮겨 둠. python tools/todo.py → work/todo_<종류>.txt"""
import glob, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = os.path.join(R, '..', 'colonywars-kr-patch', 'data', 'tr')
def rd(f):
    T = {}
    if os.path.exists(f):
        for l in open(f, encoding='utf-8'):
            if '\t' in l and l[0] != '#': a, b = l.rstrip('\n').split('\t', 1); T[a] = b
    return T
T1 = {}
for f in glob.glob(O + '/*.tsv'): T1.update(rd(f))
def src(k):
    S = []
    for l in open(os.path.join(R, 'data', 'src', k + '.tsv'), encoding='utf-8'):
        if l[0] == '#': continue
        p = l.rstrip('\n').split('\t')
        if '개발용' in p[2] or '디버그' in p[2] or (k == 'txt' and p[0].startswith('LATEST')) or (k == 'vue' and not re.match('vname|vrole|valleg|vprim|vsecon', p[2])): continue
        if p[1] not in S: S.append(p[1])
    return S
if __name__ == '__main__':
    for k in ('ui', 'msg', 'txt', 'cw', 'vue', 'slr'):
        S = src(k); f = os.path.join(R, 'data', 'tr', k + '.tsv'); D = rd(f); D1 = rd(os.path.join(O, k + '.tsv'))
        for s in S:
            if s not in D and s in (D1 if k in ('cw',) else T1): D[s] = T1[s]
        open(f, 'w', encoding='utf-8', newline='\n').write('# 원문\t한글\n' + ''.join(f'{s}\t{D[s]}\n' for s in S if s in D))
        r = [s for s in S if s not in D]; open(os.path.join(R, 'work', f'todo_{k}.txt'), 'w', encoding='utf-8').write('\n'.join(f'{i}|{s}' for i, s in enumerate(r)))
        print(k, '고유', len(S), '됨', len(S) - len(r), '남음', len(r), sum(len(x.split()) for x in r), '낱말')
