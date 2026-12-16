# -*- coding: utf-8 -*-
r"""오버레이 화면 글 넣기 (2026-12-16, 1편 build_ui 옮김) — 칸에 들면 제자리, 넘치면 꼬리로 옮기고 lui/addiu 짝·포인터 워드 고침(못 찾으면 오류)"""
import os, sys, re, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import kenc, hook; sys.path.insert(1, os.path.join(R, '..', 'colonywars-kr-patch', 'tools'))
OVL_BASE = hook.OVL_BASE; N = lambda s: s.replace('{CR}', '\r').replace('{LF}', '\n')
def load():
    tr = {}
    for l in open(os.path.join(R, 'data', 'tr', 'ui.tsv'), encoding='utf-8'):
        if l[0] != '#' and '\t' in l: a, b = l.rstrip('\n').split('\t', 1); tr[a] = b
    for l in open(os.path.join(R, 'data', 'src', 'ui.tsv'), encoding='utf-8'):
        if l[0] == '#': continue
        p = l.rstrip('\n').split('\t'); f, off = p[0].split(':'); yield f, int(off, 16), p[1], int(re.search(r'칸(\d+)B', p[2]).group(1)), tr.get(p[1])
def reads_reg(w, r):
    op = w >> 26; rs = w >> 21 & 31; rt = w >> 16 & 31
    if op == 0: return rs == r or rt == r
    if op in (2, 3, 0xF): return False
    if op in (0x28, 0x29, 0x2B, 4, 5): return rs == r or rt == r
    return rs == r
def find_refs(ovl, addr, base=OVL_BASE):
    W = struct.unpack_from('<%dI' % (len(ovl) // 4), ovl); H = (addr + 0x8000) >> 16 & 0xFFFF; L = addr & 0xFFFF; pairs, bad, words = [], [], []
    for i, w in enumerate(W):
        if w == addr: words.append(i * 4)
        if w >> 26 == 0xF and w & 0xFFFF == H:
            rt = w >> 16 & 31
            for j in range(i + 1, min(i + 16, len(W))):
                v = W[j]; op = v >> 26
                if (v >> 21 & 31) == rt and v & 0xFFFF == L and op == 9:
                    ok = (v >> 16 & 31) == rt and not any(reads_reg(W[k], rt) for k in range(i + 1, j)); (pairs if ok else bad).append((i * 4, j * 4)); break
                if (v >> 21 & 31) == rt and v & 0xFFFF == L and op >= 0x20: bad.append((i * 4, j * 4)); break
                if op not in (2, 3, 0) and (v >> 16 & 31) == rt and op not in (0x28, 0x29, 0x2B, 4, 5): break
    return pairs, bad, words
def apply(name, ovl, t):
    M = kenc.load(); rep = dict(제자리=0, 옮김=0, 원문=0, 참조=0); fail = []
    for f, off, en, w, ko in load():
        if f != name: continue
        if ko is None or ko == en: rep['원문'] += 1; continue
        kb = kenc.enc(N(ko), M); eb = N(en).encode('latin1'); assert ovl[off:off + len(eb)] == eb, (name, hex(off), en[:40])
        if len(kb) <= w: ovl[off:off + w + 1] = kb + bytes(w + 1 - len(kb)); rep['제자리'] += 1; continue
        addr = OVL_BASE + off; pairs, bad, words = find_refs(ovl, addr)
        if bad or not (pairs or words): fail.append(f'{name}:{off:06x} 칸{w} 필요{len(kb)} «{en[:50]}» 짝{len(pairs)} 포인터{len(words)} 위험{len(bad)}'); continue
        na = t.data('_', kb + b'\0')
        for i, j in pairs:
            l, v = struct.unpack_from('<I', ovl, i)[0], struct.unpack_from('<I', ovl, j)[0]; struct.pack_into('<I', ovl, i, l & 0xFFFF0000 | hook.hi(na)); struct.pack_into('<I', ovl, j, v & 0xFFFF0000 | na & 0xFFFF)
        for i in words: struct.pack_into('<I', ovl, i, na)
        rep['옮김'] += 1; rep['참조'] += len(pairs) + len(words)
    if fail: raise SystemExit('\n'.join(['옮길 수 없음:'] + fail))
    return rep
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for nm in ('FRONT.OVL', 'GAME.OVL'):
        o = bytearray(open(os.path.join(R, 'work', 'rsc', nm), 'rb').read()); t = hook.Tail(OVL_BASE + len(o)); print(nm, apply(nm, o, t), '꼬리', len(t.b))
