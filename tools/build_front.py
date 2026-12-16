# -*- coding: utf-8 -*-
r"""FRONT.OVL(메뉴·브리핑) 한글 훅 (2026-12-16) — 1편 build_front_ovl 과 같은 고침을 벤전스 주소로. 실행 파일 속 사본에도 같은 결과를 넣음(build_exe)
  python tools/build_front.py → work/build/FRONT.OVL · SLUS_007.22"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import hook, kenc, build_ui
from hook import hi, lo, j_word, asm, OVL_BASE
FB, MAP = 0x800C4710, 0x800C4DD0
SITES = [('M0', 0x80095094, 0x800950A0, None, 0x18, 'a0'), ('W1', 0x800A5A20, 0x800A5A28, 'a0', None, 'v1'), ('M1', 0x800A5E80, 0x800A5E8C, 's7', None, 'v1'), ('M3', 0x800A65A4, 0x800A65B0, 's4', None, 'v1'),
         ('W2', 0x800A6814, 0x800A681C, 'a0', None, 'v1'), ('M7', 0x800A6A74, 0x800A6A80, 's7', None, 'v1'), ('M8', 0x800A6EF4, 0x800A6F00, 't0', 0x18, 'v1'), ('M9', 0x800A7394, 0x800A73A0, 't0', 0x18, 'v1')]
ENTRY = [0x800A59D0, 0x800A67D8, 0x800A5E18, 0x800A6500, 0x800A68D4, 0x800A6CF8, 0x800A7190, 0x80094CE4]      # 마지막은 문자열이 [0x800C414C]
ANDI80 = [0x800A59E0, 0x800A6544]                                                                          # 첫 글자 0x80 이상이면 일본어 2바이트 함수로 빠지는 검사
WRAP_FN, WIDTH_FE, WRAP_W, WRAP_MAXL = 0x8008EC5C, 0x800A67D8, 344, 34
IMM = [(0x8008F7F4, 0x2631002C, 0x40), (0x8008F910, 0x2631002C, 0x40), (0x8008F91C, 0x2631002C, 0x40), (0x8008FC58, 0x2692002C, 0x40), (0x8008FC9C, 0x2652002C, 0x40),
       (0x8008F6D4, 0x34020026, 0x40), (0x8008F7E0, 0x34020026, 0x40), (0x8008F828, 0x34020026, 0x40)]        # 줄 간격 44 → 64B · 그릴 글자 수
def build():
    ovl = bytearray(open(os.path.join(R, 'work', 'rsc', 'FRONT.OVL'), 'rb').read()); t = hook.Tail(OVL_BASE + len(ovl)); orig = bytes(ovl); M = kenc.load(); rep = {}
    word = lambda a: struct.unpack_from('<I', ovl, a - OVL_BASE)[0]
    def put(a, b): ovl[a - OVL_BASE:a - OVL_BASE + len(b)] = b
    cfg = dict(kinds=[(None, 1, 'menu', 1), (0x114, 1, 'menu', 3)], sets={'menu': len(M)}, cell_h=18, page_x=896, page_y=256, ncol=19, icons=(761, 370, 954, 256, 1008, 267), map=MAP, msh=2, mld='lw', fontbase=FB)
    info = hook.emit(t, cfg); reg = []
    for nm, a, z, ptr, soff, out in SITES:
        w = word(z - 4); assert w >> 26 == 0x23 and (w >> 16 & 31) == {'a0': 4, 'v1': 3}[out], (nm, hex(w))
        s = hook.jstub(t, nm, ptr, 0, out, z, soff=soff); put(a, j_word(2, s) + bytes(z - a - 4)); reg.append((a, z))
    for e in ENTRY:
        w0, w1 = word(e), word(e + 4); assert not any(w >> 26 in (1, 2, 3, 4, 5, 6, 7) for w in (w0, w1)), hex(e)
        g = f'sw $a0,4($sp)\n lui $a0,0x800c\n lw $a0,0x414c($a0)' if e == 0x80094CE4 else ''; g2 = 'lw $a0,4($sp)' if g else ''
        s = t.code(f'K{e:08x}', f"""
    addiu $sp,$sp,-0x18
    sw $ra,0x14($sp)
    {g}
    jal {t.C['SETKO']}
    nop
    lw $ra,0x14($sp)
    {g2}
    addiu $sp,$sp,0x18
    """); t.b += struct.pack('<I', w0) + j_word(2, e + 8) + struct.pack('<I', w1); put(e, j_word(2, s) + b'\0' * 4); reg.append((e, e + 8))
        assert not (w0 >> 26 in (0x20, 0x21, 0x23, 0x24, 0x25) and w1 != 0)
    for a in ANDI80: w = word(a); assert w >> 26 == 0xC and w & 0xFFFF == 0x80; put(a, struct.pack('<I', w & 0xFFFF0000))
    for a, old, im in IMM: assert word(a) == old, (hex(a), hex(word(a))); put(a, struct.pack('<I', old & 0xFFFF0000 | im))
    t.code('CNT', f"""
    addiu $t0,$zero,0x40
    j 0x800A68D4
    sw $t0,0x14($a1)
    """); assert word(0x8008FC94) == struct.unpack('<I', j_word(3, 0x800A68D4))[0]; put(0x8008FC94, j_word(3, t.C['CNT']))     # 격납고 목표 목록: 원래 글자 수 칸을 안 채움(우연히 남은 값) → 64
    # 브리핑 줄 나누기: 폭 344 이하·62B 이하로 낱말 채우기, 줄 버퍼 64B×34. 돌려주는 값 = 글자 수(한글 2바이트 = 1)
    t.code('WRAP', f"""
    addiu $sp,$sp,-0x40
    sw $ra,0x3c($sp)
    sw $s0,0x18($sp)
    sw $s1,0x1c($sp)
    sw $s2,0x20($sp)
    sw $s3,0x24($sp)
    sw $s4,0x28($sp)
    sw $s5,0x2c($sp)
    sw $s6,0x30($sp)
    move $s0,$a0
    move $s1,$a1
    move $s4,$zero
    sw $zero,8($s1)
    move $t0,$a0
w_cnt:
    lbu $t1,0($t0)
    addiu $t0,$t0,1
    beqz $t1,outer
    addiu $t1,$t1,-0x80
    sltiu $t1,$t1,0x20
    xori $t1,$t1,1
    j w_cnt
    addu $s4,$s4,$t1
outer:
    lw $t0,8($s1)
    nop
    sltiu $t1,$t0,{WRAP_MAXL}
    beqz $t1,w_end
    nop
    lbu $t1,0($s0)
    nop
    beqz $t1,w_end
    sll $t2,$t0,6
    addu $s2,$s1,$t2
    addiu $s2,$s2,0x34
    move $s3,$zero
    move $s5,$zero
    move $s6,$s0
    sb $zero,0($s2)
word:
    move $t3,$s3
    beqz $s3,cp
    addu $t4,$s2,$s3
    addiu $t5,$zero,0x20
    sb $t5,0($t4)
    addiu $t3,$s3,1
cp:
    move $t6,$s6
cp_loop:
    lbu $t5,0($t6)
    nop
    beqz $t5,cp_end
    addiu $t7,$zero,0x20
    beq $t5,$t7,cp_end
    addiu $t7,$zero,0x0d
    beq $t5,$t7,cp_end
    addiu $t7,$zero,0x0a
    beq $t5,$t7,cp_end
    sltiu $t7,$t3,63
    beqz $t7,cp_end
    addu $t4,$s2,$t3
    sb $t5,0($t4)
    addiu $t3,$t3,1
    j cp_loop
    addiu $t6,$t6,1
cp_end:
    addu $t4,$s2,$t3
    sb $zero,0($t4)
    sw $t3,0x10($sp)
    sw $t6,0x14($sp)
    jal {WIDTH_FE}
    move $a0,$s2
    lw $t3,0x10($sp)
    lw $t6,0x14($sp)
    sltiu $t1,$v0,{WRAP_W + 1}
    beqz $t1,too_long
    sltiu $t1,$t3,63
    beqz $t1,too_long
    nop
    beqz $s3,acc1
    nop
    addiu $s5,$s5,1
acc1:
    move $s3,$t3
    move $s6,$t6
    lbu $t5,0($t6)
    addiu $t7,$zero,0x20
    bne $t5,$t7,para_end
    nop
    j word
    addiu $s6,$s6,1
too_long:
    beqz $s3,acc1
    addu $t4,$s2,$s3
    sb $zero,0($t4)
    jal {WIDTH_FE}
    move $a0,$s2
    addiu $t1,$zero,{WRAP_W}
    subu $t1,$t1,$v0
    lw $t0,8($s1)
    nop
    sll $t2,$t0,2
    addu $t2,$t2,$s1
    sw $t1,0x8cc($t2)
    sw $s5,0x994($t2)
    addiu $t0,$t0,1
    sw $t0,8($s1)
    j outer
    move $s0,$s6
para_end:
    lw $t0,8($s1)
    nop
    sll $t2,$t0,2
    addu $t2,$t2,$s1
    sw $zero,0x8cc($t2)
    addiu $t1,$zero,-2
    sw $t1,0x994($t2)
    addiu $t0,$t0,1
    sw $t0,8($s1)
    lbu $t5,0($s6)
    addiu $t7,$zero,0x0d
    bne $t5,$t7,sk1
    nop
    addiu $s6,$s6,1
sk1:
    lbu $t5,0($s6)
    addiu $t7,$zero,0x0a
    bne $t5,$t7,sk2
    nop
    addiu $s6,$s6,1
sk2:
    j outer
    move $s0,$s6
w_end:
    move $v0,$s4
    lw $ra,0x3c($sp)
    lw $s0,0x18($sp)
    lw $s1,0x1c($sp)
    lw $s2,0x20($sp)
    lw $s3,0x24($sp)
    lw $s4,0x28($sp)
    lw $s5,0x2c($sp)
    lw $s6,0x30($sp)
    jr $ra
    addiu $sp,$sp,0x40
    """); assert word(WRAP_FN) == 0x27BDFFD8; put(WRAP_FN, j_word(2, t.C['WRAP']) + b'\0' * 4); reg.append((WRAP_FN, WRAP_FN + 8))
    # 위아래 경계 잘라 그리기 높이 묶기(1편 docs §14)
    a, z = 0x800A7088, 0x800A7098; assert [word(a + 4 * k) for k in range(4)] == [0x9622000A, 0, 0x00571023, 0xA6020012], [hex(word(a + 4 * k)) for k in range(4)]
    t.code('C8', f"""
    lhu $v0,0xa($s1)
    nop
    subu $v0,$v0,$s7
    bgez $v0,c8
    nop
    move $v0,$zero
c8:
    j {z}
    sh $v0,0x12($s0)
    """); put(a, j_word(2, t.C['C8']) + bytes(12)); reg.append((a, z))
    a, z = 0x800A7518, 0x800A7524; assert [word(a + 4 * k) for k in range(3)] == [0x97A80028, 0, 0xA6080012]
    t.code('C9', f"""
    lhu $t0,0x28($sp)
    lhu $at,0xa($s1)
    nop
    sltu $at,$at,$t0
    beqz $at,c9
    nop
    lhu $t0,0xa($s1)
    nop
c9:
    j {z}
    sh $t0,0x12($s0)
    """); put(a, j_word(2, t.C['C9']) + bytes(8)); reg.append((a, z))
    # 구간 검사는 원본 코드로(자료 구간의 가짜 분기는 코드 범위만 봄)
    cs, ce = 0x8008B000, 0x800AD000; hook.no_branch_into(orig[cs - OVL_BASE:ce - OVL_BASE], cs, reg)
    rep['화면 글'] = build_ui.apply('FRONT.OVL', ovl, t); t.align(4)
    return bytes(ovl) + bytes(t.b), dict(info, 꼬리=len(t.b), C={k: hex(v) for k, v in t.C.items()}, V={k: hex(v) for k, v in t.V.items()}), rep
def build_exe(front):
    """실행 파일 = 상주 코드 + 원래 FRONT.OVL 사본(램 같은 자리) → 사본을 새 FRONT.OVL 로, 파일 길이(t_size)를 늘림"""
    e = bytearray(open(os.path.join(R, 'work', 'disc0', 'SLUS_007.22'), 'rb').read()); o = open(os.path.join(R, 'work', 'rsc', 'FRONT.OVL'), 'rb').read(); s = OVL_BASE - 0x80010000 + 0x800
    d = [i for i in range(0, len(o), 4) if e[s + i:s + i + 4] != o[i:i + 4]]; assert len(d) == 19 and not any(e[s + len(o):])                    # 다른 19워드 = 문자열 사이 채움
    e[s:] = front; e += bytes(-len(e) % 2048); size = len(e) - 0x800; struct.pack_into('<I', e, 0x1C, size); assert 0x80010000 + size < 0x80133A00; return bytes(e)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); o, info, rep = build(); open(os.path.join(R, 'work', 'build', 'FRONT.OVL'), 'wb').write(o); x = build_exe(o); open(os.path.join(R, 'work', 'build', 'SLUS_007.22'), 'wb').write(x); print(info); print(rep, len(o), '실행 파일', len(x))
