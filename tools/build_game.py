# -*- coding: utf-8 -*-
r"""GAME.OVL(비행) 한글 훅 (2026-12-16) — 1편 build_game_ovl 과 같은 방식: 실행 파일 렌더러 묶음을 꼬리에 복사하고 글자 읽기만 바꿈, GAME 의 호출을 사본으로
  python tools/build_game.py → work/build/GAME.OVL"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import hook, kenc, build_ui
from hook import hi, lo, j_word, asm, OVL_BASE
EXE = open(os.path.join(R, 'work', 'disc0', 'SLUS_007.22'), 'rb').read()
A0, A1, B0, B1 = 0x8001D310, 0x8001DCE4, 0x80028890, 0x80028BA0
FB, MAP = 0x800377A0, 0x8003D830
PX, PY = 960, 256                                        # 비행 중 늘 빈 VRAM(x 960~1007, y 256~511 — 배경 .BOT 13개·스테이트 3개에서 확인)
# HUD 경고 줄(0x800CD6F8, 최대 4줄): 시작 y = 105 − 줄 수×6, 줄 간격 6(영어 5px) → 갈무리7 이라 8 (1편 §18 과 같은 고침)
HUDROW = [(0x800CD770, 0x00441021, 0x00401021), (0x800CD774, 0x00021040, 0x00021080), (0x800CD874, 0x26B50006, 0x26B50008),
          # 무전 자막(0x800CCEF8, 최대 4줄) 줄 간격 10 → 12
          (0x800CD030, 0x00051080, 0x00051040), (0x800CD040, 0x00021040, 0x00021080), (0x800CD484, 0x26B5000A, 0x26B5000C)]
ENTRY = [0x8001D760, 0x8001DB24, 0x8001DAA0, 0x8001DAD0, 0x8001DC4C]  # ③ · ①c · ① · ①b · 폭 (모두 a0 = 문자열)
def build(hudrow=True):
    ovl = bytearray(open(os.path.join(R, 'work', 'rsc', 'GAME.OVL'), 'rb').read()); t = hook.Tail(OVL_BASE + len(ovl)); rep = {}
    M = kenc.load(); hud, fl, al = kenc.groups(); n_h, n_f = kenc.limit(hud, M), kenc.limit(fl, M)
    cfg = dict(kinds=[(None, 1, 'radio', 1), (0xFC, 1, 'hud', 0), (0x56, 15, 'radio', 1), (0x1A9, 1, 'radio', 5)], sets={'radio': n_f, 'hud': n_h}, cell_h=16, page_x=PX, page_y=PY, ncol=16, map=MAP, msh=1, mld='lh', fontbase=FB)
    info = hook.emit(t, cfg)
    cp = {}
    for a, z in ((A0, A1), (B0, B1)): t.align(16); cp[a] = t.here(); t.b += EXE[a - 0x80010000 + 0x800:z - 0x80010000 + 0x800]
    c = lambda x: cp[A0] + x - A0 if A0 <= x < A1 else cp[B0] + x - B0 if B0 <= x < B1 else None
    def put(x, b): o = c(x) - t.base; t.b[o:o + len(b)] = b
    for a, z in ((A0, A1), (B0, B1)):
        for x in range(a, z, 4):
            w = struct.unpack_from('<I', t.b, c(x) - t.base)[0]
            if w >> 26 in (2, 3):
                n = c(0x80000000 | (w & 0x3FFFFFF) << 2)
                if n: put(x, j_word(w >> 26, n))
    reg = []
    def patch(name, a, z, ptr, off, out, back=None, body=None, **k):
        s = hook.jstub(t, name, ptr, off, out, back or c(z), add_base=FB, **k); n = z - a; b = body or b'\0' * 4; assert 4 + len(b) <= n; put(a, j_word(2, s) + b + b'\0' * (n - 4 - len(b))); reg.append((a, z))
    patch('S3', 0x8001D824, 0x8001D85C, 's6', 0, 's2')
    patch('S2', 0x8001D4B0, 0x8001D4DC, 's7', 0, 'v1')
    pv = f'lui $v0,{hi(FB)}\n    lw $v0,{lo(FB)}($v0)'
    patch('W1', 0x8001DBCC, 0x8001DBF8, 'a0', -1, 'v1', post=pv); patch('W2', 0x8001DC78, 0x8001DCA4, 'a0', -1, 'v1', post=pv)
    # 폭 함수에서 -1(공백)은 원래도 표[-1 + …] 을 읽음(글꼴 바로 앞 항목) — 원래 코드와 같은 값(-1)을 돌려주므로 그대로
    for nm, d in (('S1a', 0xCC), ('S1b', 0x1CC)):
        a, z = B0 + d, B0 + d + 0x24; ca = c(a); neg = c(B0 + (0x1BC if nm == 'S1a' else 0x2B8)); end = c(B0 + 0x2C8)
        patch(nm, a, z, 't2', 0, 's0', back=ca + 8, body=body_fix(ca, end, neg), end2=True)
    # ① 은 문자열마다 텍스처 페이지를 글꼴 첫 항목으로 정함 → 한글 문장이면 캐시 페이지
    a, z = 0x8001D3D4, 0x8001D3E0; assert [struct.unpack_from('<I', EXE, x - 0x80010000 + 0x800)[0] for x in (a, a + 4, a + 8)] == [0x86860000, 0x86870002, 0x30C6FFC0]
    t.code('PG', f"""
    lh $a2,0($s4)
    lh $a3,2($s4)
    lui $at,{hi(t.V['KO'])}
    lw $at,{lo(t.V['KO'])}($at)
    nop
    beqz $at,pg_e
    nop
    addiu $a2,$zero,{PX}
    addiu $a3,$zero,{PY}
pg_e:
    j {c(z)}
    andi $a2,$a2,0xffc0
    """); put(a, j_word(2, t.C['PG']) + b'\0' * 8); reg.append((a, z))
    TR = {}
    for e in ENTRY:
        TR[e] = t.code(f'T{e:08x}', f"""
    addiu $sp,$sp,-0x20
    sw $ra,0x1c($sp)
    jal {t.C['SETKO']}
    nop
    lw $ra,0x1c($sp)
    j {c(e)}
    addiu $sp,$sp,0x20
    """)
    hook.no_branch_into(EXE[A0 - 0x80010000 + 0x800:A1 - 0x80010000 + 0x800], A0, [r for r in reg if r[0] < A1]); hook.no_branch_into(EXE[B0 - 0x80010000 + 0x800:B1 - 0x80010000 + 0x800], B0, [r for r in reg if r[0] >= B0])
    for x, o_, n_ in HUDROW: assert struct.unpack_from('<I', ovl, x - OVL_BASE)[0] == o_, hex(x); struct.pack_into('<I', ovl, x - OVL_BASE, n_)
    # 공용 전투 음성 자막: 음성 재생 0x8001E818 의 7번째 인자(무전 창 글)가 비었으면 번호에 맞는 한글을 채움 — 시각·길이는 게임이 맞춤
    V = {}
    for l in open(os.path.join(R, 'data', 'sub', 'voice_ko.txt'), encoding='utf-8'):
        if l[0] != '#' and '|' in l: k, v = l.rstrip('\n').split('|'); V[int(k)] = kenc.enc(v, M)
    NV = max(V) + 1; uniq = {}; blob = bytearray(b'\0\0')
    for k in sorted(V):
        if V[k] not in uniq: uniq[V[k]] = len(blob); blob += V[k] + b'\0'
    t.data('VTXT', bytes(blob)); t.data('VTAB', struct.pack('<%dH' % NV, *[uniq[V[k]] if k in V else 0 for k in range(NV)]))
    t.code('VO', f"""
    lw $t0,0x18($sp)
    lui $t1,0x8012
    bnez $t0,vo_e
    lw $t1,-0x2068($t1)
    addiu $t2,$zero,24
    subu $t1,$a0,$t1
    addiu $t1,$t1,-0x10
    sltiu $t0,$t1,{NV * 24}
    beqz $t0,vo_e
    nop
    divu $zero,$t1,$t2
    mflo $t1
    sll $t1,$t1,1
    lui $t0,{hi(t.V['VTAB'])}
    addu $t0,$t0,$t1
    lhu $t0,{lo(t.V['VTAB'])}($t0)
    lui $t1,{hi(t.V['VTXT'])}
    beqz $t0,vo_e
    addiu $t1,$t1,{lo(t.V['VTXT'])}
    addu $t0,$t0,$t1
    sw $t0,0x18($sp)
vo_e:
    j 0x8001E818
    nop
    """); TR[0x8001E818] = t.C['VO']
    W = struct.unpack('<%dI' % (len(ovl) // 4), ovl); n = 0
    for i, w in enumerate(W):
        if w >> 26 == 3 and (0x80000000 | (w & 0x3FFFFFF) << 2) in TR: struct.pack_into('<I', ovl, 4 * i, struct.unpack('<I', j_word(3, TR[0x80000000 | (w & 0x3FFFFFF) << 2]))[0]); n += 1
        elif w >> 26 in (2, 3) and c(0x80000000 | (w & 0x3FFFFFF) << 2): raise SystemExit(f'모르는 렌더러 호출 {hex(OVL_BASE + 4 * i)} {hex(w)}')
    # GAME 자체 렌더러(일시 정지 메뉴 0x800D7848 · 두 배 높이 제목 0x800D7B34): 첫 글자로 팔레트(건너뛰지 않고 보기만) · 글자마다 페이지
    reg2 = []
    for nm, a, z, p, pk in (('G1', 0x800D7884, 0x800D7890, 's5', True), ('G2', 0x800D7904, 0x800D7910, 's5', False), ('G3', 0x800D7B70, 0x800D7B7C, 's6', True), ('G4', 0x800D7BDC, 0x800D7BE8, 's6', False)):
        o = a - OVL_BASE; assert struct.unpack_from('<I', ovl, o + 8)[0] == 0x8423D830, nm
        s_ = hook.jstub(t, nm, p, 0, 'v1', z, peek=pk); ovl[o:o + 12] = j_word(2, s_) + b'\0' * 8; reg2.append((a, z))
    for e in (0x800D7848, 0x800D7B34):
        o = e - OVL_BASE; w = ovl[o:o + 8]; assert w[:4] == bytes.fromhex('c0ffbd27')
        s_ = t.code(f'K{e:08x}', f'addiu $sp,$sp,-0x18\n sw $ra,0x14($sp)\n jal {t.C["SETKO"]}\n nop\n lw $ra,0x14($sp)\n addiu $sp,$sp,0x18'); t.b += w[:4] + j_word(2, e + 8) + w[4:]; ovl[o:o + 8] = j_word(2, s_) + b'\0' * 4; reg2.append((e, e + 8))
    g0 = open(os.path.join(R, 'work', 'rsc', 'GAME.OVL'), 'rb').read(); hook.no_branch_into(g0[0x800D7000 - OVL_BASE:0x800D8000 - OVL_BASE], 0x800D7000, reg2)
    rep['렌더러 호출'] = n; rep['화면 글'] = build_ui.apply('GAME.OVL', ovl, t); t.align(4)
    return bytes(ovl) + bytes(t.b), dict(info, 꼬리=len(t.b), C={k: hex(v) for k, v in t.C.items()}, V={k: hex(v) for k, v in t.V.items()}, cp={hex(k): hex(v) for k, v in cp.items()}), rep
def body_fix(ca, end, neg):
    """S1a/S1b 자리(0x24B): [j 스텁][nop] → 돌아오는 곳 ca+8: lh s2,0xc(t6)… 1편과 같은 배치"""
    br = lambda op, rs, rt, pc, to: struct.pack('<I', op << 26 | rs << 21 | rt << 16 | ((to - pc - 4) >> 2) & 0xFFFF)
    return (asm('lh $s2,0xc($t6)', ca + 4) + asm('addiu $at,$zero,-2', ca + 8) + br(4, 16, 1, ca + 12, end) + b'\0' * 4 + br(1, 16, 0, ca + 20, neg) + asm('sw $t3,8($a1)', ca + 24) + b'\0' * 8)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); o, info, rep = build(); open(os.path.join(R, 'work', 'build', 'GAME.OVL'), 'wb').write(o); print(info); print(rep, len(o))
