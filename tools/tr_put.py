# -*- coding: utf-8 -*-
r"""번호|한글 파일(work/trin/<종류>*.txt, 번호 = work/todo_<종류>.txt) → data/tr/<종류>.tsv (2026-12-16)
  쓰는 순간 검사: 토큰(%s·%d·~·{CR}{LF}·<…>) 수 같음 · 글자는 한글+ASCII 만 · 남은 영어 낱말 보고
  python tools/tr_put.py msg work/trin/msg1.txt …"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import todo
R = todo.R; ALLOW = set('SLU SEC SU LEV GT EMP MFD HUD AS Z A S T XG XR DUAL SHOCK VOODOO X'.split())
def main(k, files):
    T = [l.rstrip('\n').split('|', 1)[1] for l in open(os.path.join(R, 'work', f'todo_{k}.txt'), encoding='utf-8')]
    f = os.path.join(R, 'data', 'tr', k + '.tsv'); D = todo.rd(f); bad = 0; n = 0
    for p in files:
        for l in open(p, encoding='utf-8'):
            if '|' not in l: continue
            i, ko = l.rstrip('\n').split('|', 1); en = T[int(i)]
            for t in (r'%[sd]', '~', r'\{CR\}|\{LF\}'):
                if t == r'\{CR\}|\{LF\}' and k == 'ui' and '{CR}' in en: continue
                if len(re.findall(t, en)) != len(re.findall(t, ko)): print('토큰', i, t, en[:60], '→', ko[:60]); bad += 1
            x = [c for c in ko if not ('가' <= c <= '힣' or ' ' <= c <= '~')]
            if x: print('글자', i, x); bad += 1
            w = [q for q in re.findall(r'[A-Za-z]{2,}', re.sub(r'\{..\}|%[sd]', '', ko)) if q not in ALLOW]
            if w: print('영어', i, w)
            D[en] = ko; n += 1
    if bad: raise SystemExit('고칠 것 %d' % bad)
    open(f, 'w', encoding='utf-8', newline='\n').write('# 원문\t한글\n' + ''.join(f'{s}\t{D[s]}\n' for s in todo.src(k) if s in D)); print(k, '넣음', n, '남음', sum(s not in D for s in todo.src(k)))
main(sys.argv[1], sys.argv[2:])
