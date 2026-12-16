# -*- coding: utf-8 -*-
r"""벤전스 한글 훅 공용 도우미 (2026-12-16, 1편 build_game_ovl.emit_helpers 를 고쳐 씀)
  1편과 다른 점: ① 한글이 든 문장(V_KO=1, 그리기·폭 함수 입구에서 문자열을 훑어 정함)은 ASCII 도 우리 글꼴(번호 0~93)로 → 원래 글꼴 재배치 없이 한 문장 = 한 텍스처 페이지
  ② 글꼴 표가 다시 읽히면(표 항목 1 의 전진폭 칸 표지가 사라짐) 캐시 비움 ③ 글자 그림 비트 압축·비행 글자만 ④ 예비 표 항목 = 꼬리 안"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
from keystone import Ks, KS_ARCH_MIPS, KS_MODE_MIPS32, KS_MODE_LITTLE_ENDIAN
import mkglyph
ks = Ks(KS_ARCH_MIPS, KS_MODE_MIPS32 + KS_MODE_LITTLE_ENDIAN); OVL_BASE = 0x80077468
TABLE, LOADIMAGE, MARK = 0x800514A8, 0x8006EACC, 0x7A5A
def lib_name(a):
    """PsyQ GPU 함수가 스스로 찍는 이름 문자열 — LoadImage·StoreImage·MoveImage 는 코드 모양이 같아 주소만으로 헷갈린다(12-16 «글이 안 뜬다» 원인)"""
    b = open(os.path.join(R, 'work', 'disc0', 'SLUS_007.22'), 'rb').read()[0x800:]; W = struct.unpack_from('<12I', b, a - 0x80010000); u = next(w & 0xFFFF for w in W if w >> 16 == 0x3C04); l = next(w & 0xFFFF for w in W if w >> 16 == 0x2484)
    p = (u << 16) + ((l ^ 0x8000) - 0x8000) - 0x80010000; return b[p:b.index(b'\0', p)].decode('latin1')
assert lib_name(LOADIMAGE) == 'LoadImage', lib_name(LOADIMAGE)
def asm(src, addr): enc, _ = ks.asm('.set noreorder\n.set noat\n' + src, addr); check_load_delay(bytes(enc), addr); return bytes(enc)
def j_word(op, tgt): return struct.pack('<I', (op << 26) | ((tgt >> 2) & 0x3FFFFFF))
hi = lambda v: (v + 0x8000) >> 16 & 0xFFFF
lo = lambda v: ((v & 0xFFFF) ^ 0x8000) - 0x8000
T = ['v0', 'v1', 'a0', 'a1', 'a2', 'a3', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7', 't8', 't9']
def check_load_delay(code, addr):
    """R3000: 읽기 명령 바로 다음 명령이 그 레지스터를 쓰면 옛 값 — 흉내는 못 잡으므로 여기서 막음"""
    W = struct.unpack('<%dI' % (len(code) // 4), code)
    for i in range(len(W) - 1):
        w = W[i]; op = w >> 26
        if op in (0x20, 0x21, 0x23, 0x24, 0x25):
            rt = w >> 16 & 31; v = W[i + 1]; o2 = v >> 26; rs, r2 = v >> 21 & 31, v >> 16 & 31
            use = {rs, r2} if o2 == 0 or o2 in (4, 5) or 0x28 <= o2 <= 0x2E else set() if o2 in (2, 3, 0xF) else {rs}
            if rt and rt in use: raise SystemExit(f'로드 지연 {hex(addr + 4 * i)} {hex(w)} {hex(v)}')

class Tail:
    def __init__(s, base): s.base = base; s.b = bytearray(); s.C = {}; s.V = {}
    def here(s): return s.base + len(s.b)
    def align(s, n=4): s.b.extend(b'\0' * (-s.here() % n))
    def data(s, name, d, al=4): s.align(al); s.V[name] = s.here(); s.b.extend(d); return s.V[name]
    def code(s, name, src): s.align(4); s.C[name] = s.here(); s.b.extend(asm(src, s.here())); return s.C[name]

def emit(t, cfg):
    """cfg: kinds [(글꼴 시작 또는 None, 잉크 색 번호, 글꼴 이름, 칸 안 윗여백)], sets {이름: 글자 수}, cell_h, page_x, page_y, ncol, map, msh, mld, fontbase"""
    K = cfg['kinds']; CH = cfg['cell_h']; nrow = 256 // CH; NS = min(254, cfg['ncol'] * nrow); BUFSZ = 6 * CH; RING = cfg.get('ring', 64); V = t.V
    G = {k: mkglyph.make(k, n) for k, n in cfg['sets'].items()}; koff = []; o = 0
    for k in K: koff.append(o); o += G[k[2]]['n']
    NK = o + (-o % 4)
    t.align(4); t.b.extend(b'\0' * ((8 - t.here()) % 16)); V['SCR'] = t.here(); t.b.extend(bytes(16)); scr = (V['SCR'] - TABLE) // 16; assert (V['SCR'] - TABLE) % 16 == 0 and scr < 65536
    for n, sz in (('KO', 4), ('RR', 4), ('BUFI', 4), ('RECT', 8)): t.data(n, bytes(sz))

    # 전각 영숫자(저장 데이터 이름 «ＣＯＬＯＮＹ　ＷＡＲＳ：…», SJIS 0x81·0x82 + 0x40~0x9F) → ASCII 로 풀어 원래 글꼴로 (12-16 하스피 제보)
    SJ = bytearray(b' ' * 192)
    for c_ in range(0x21, 0x7F):
        e_ = chr(c_ + 0xFEE0).encode('cp932', 'ignore')
        if len(e_) == 2 and e_[0] in (0x81, 0x82) and 0x40 <= e_[1] < 0xA0: SJ[(e_[0] - 0x81) * 96 + e_[1] - 0x40] = c_
    t.data('SJ', SJ); t.data('SLOTOF', b'\xff' * NK); t.data('CODEOF', b'\xff\xff' * 256); t.data('BUF', bytes(BUFSZ * RING))
    for k, g in G.items(): assert not g['cut'], g['cut']; t.data('G_' + k, g['data']); t.data('A_' + k, g['advs'])
    rec = b''
    for (fb, ink, nm, top), ko in zip(K, koff):
        g = G[nm]; assert top + g['H'] <= CH; rec += struct.pack('<II4H8BI', V['G_' + nm], V['A_' + nm], ko, g['n'], fb if fb is not None else 0xFFFF, 0, ink, g['W'], g['H'], top, g['stride'], g['adv'], 0, 0, 0)
    assert len(rec) == 28 * len(K); t.data('REC', rec + struct.pack('<II4H8BI', 0, 0, 0, 0, 0xFFFE, 0, *[0] * 8, 0))
    sv = lambda R_, b=0: '\n'.join(f'sw ${r},{b + 4 * i}($sp)' for i, r in enumerate(R_)); ld = lambda R_, b=0: '\n'.join(f'lw ${r},{b + 4 * i}($sp)' for i, r in enumerate(R_))
    # --- SETKO: a0 = 문자열 → V_KO. 쓰는 레지스터 at·t0·t1 은 보존
    t.code('SETKO', f"""
    addiu $sp,$sp,-0x10
    sw $t0,0($sp)
    sw $t1,4($sp)
    sw $a0,8($sp)
    move $t1,$zero
ko_l:
    lbu $t0,0($a0)
    addiu $a0,$a0,1
    beqz $t0,ko_e
    sltiu $at,$t0,0xa0
    sltiu $t0,$t0,0x80
    xori $t0,$t0,1
    and $t0,$t0,$at
    beqz $t0,ko_l
    nop
    addiu $t1,$zero,1
ko_e:
    lui $at,{hi(V['KO'])}
    sw $t1,{lo(V['KO'])}($at)
    lw $t0,0($sp)
    lw $t1,4($sp)
    lw $a0,8($sp)
    jr $ra
    addiu $sp,$sp,0x10
    """)
    # 버튼 아이콘(원래 글꼴 항목 { } # ~ = 세로로 이어진 4워드×15줄 4개) → 캐시 페이지 한쪽에 통째로 복사. cfg['icons'] = (원본 x, y, 놓을 x, y, 팔레트 x, y)
    I = cfg.get('icons'); ICO = ICOB = MOV = ''
    if I:
        assert lib_name(0x8006EB94) == 'MoveImage' and cfg['page_x'] + cfg['ncol'] * 3 <= I[2] and I[2] + 4 <= cfg['page_x'] + 64
        t.data('IRECT', struct.pack('<4h', I[0], I[1], 4, 60))
        ICO = '\n'.join(f'addiu $t2,$zero,{ord(c)}\n beq $t0,$t2,h_ico\n addiu $t3,$zero,{I[3] + 15 * k}' for k, c in enumerate('{}#~')) + '\n nop'
        MOV = f'''
    addiu $sp,$sp,-0x18
    sw $ra,0x14($sp)
    lui $a0,{hi(V['IRECT'])}
    addiu $a0,$a0,{lo(V['IRECT'])}
    addiu $a1,$zero,{I[2]}
    jal 0x8006EB94
    addiu $a2,$zero,{I[3]}
    lw $ra,0x14($sp)
    addiu $sp,$sp,0x18
    '''
        ICOB = f'''
h_ico:
    sw $t3,0x10($sp)
    jal {{RR}}
    nop
    lw $t3,0x10($sp)
    lui $t8,{hi(V['SCR'])}
    addiu $t8,$t8,{lo(V['SCR'])}
    addiu $t0,$zero,{I[2]}
    sh $t0,0($t8)
    sh $t3,2($t8)
    addiu $t0,$zero,{I[4]}
    sh $t0,4($t8)
    addiu $t0,$zero,{I[5]}
    sh $t0,6($t8)
    addiu $t0,$zero,4
    sh $t0,8($t8)
    addiu $t0,$zero,15
    sh $t0,10($t8)
    sh $zero,12($t8)
    addiu $t0,$zero,16
    sh $t0,14($t8)
    lui $t6,{hi(cfg['fontbase'])}
    lw $t6,{lo(cfg['fontbase'])}($t6)
    ori $v0,$zero,{scr}
    subu $v0,$v0,$t6
    j h_done
    move $v1,$zero
    '''
    # --- R: 글꼴 표가 다시 읽혔으면 캐시 비움
    t.code('R', f"""
    lui $t0,{hi(TABLE + 30)}
    lhu $t1,{lo(TABLE + 30)}($t0)
    addiu $t2,$zero,{MARK}
    beq $t1,$t2,r_e
    addiu $t3,$zero,-1
    sh $t2,{lo(TABLE + 30)}($t0)
    lui $t4,{hi(V['SLOTOF'])}
    addiu $t4,$t4,{lo(V['SLOTOF'])}
    addiu $t5,$t4,{NK}
r_1:
    sw $t3,0($t4)
    addiu $t4,$t4,4
    bne $t4,$t5,r_1
    nop
    lui $t4,{hi(V['CODEOF'])}
    addiu $t4,$t4,{lo(V['CODEOF'])}
    addiu $t5,$t4,512
r_2:
    sw $t3,0($t4)
    addiu $t4,$t4,4
    bne $t4,$t5,r_2
    nop
    lui $t4,{hi(V['RR'])}
    sw $zero,{lo(V['RR'])}($t4)
    {MOV}
r_e:
    jr $ra
    nop
    """)
    # --- U: 글자 올리기 a0 = 그림 주소, a1 = 종류 기록, a2 = 칸 → 4비트로 펴서 LoadImage
    t.code('U', f"""
    addiu $sp,$sp,-0x28
    sw $ra,0x24($sp)
    sw $s0,0x20($sp)
    lui $t3,{hi(V['BUFI'])}
    lw $t4,{lo(V['BUFI'])}($t3)
    nop
    addiu $t5,$t4,1
    andi $t5,$t5,{RING - 1}
    sw $t5,{lo(V['BUFI'])}($t3)
    addiu $t5,$zero,{BUFSZ}
    multu $t4,$t5
    mflo $t5
    lui $s0,{hi(V['BUF'])}
    addiu $s0,$s0,{lo(V['BUF'])}
    addu $s0,$s0,$t5
    move $t7,$s0
    addiu $t8,$zero,{BUFSZ // 4 if BUFSZ % 4 == 0 else BUFSZ // 2}
u_z:
    {'sw' if BUFSZ % 4 == 0 else 'sh'} $zero,0($t7)
    addiu $t8,$t8,-1
    bnez $t8,u_z
    addiu $t7,$t7,{4 if BUFSZ % 4 == 0 else 2}
    lbu $t0,16($a1)
    lbu $t1,17($a1)
    lbu $t2,18($a1)
    lbu $t3,19($a1)
    nop
    sll $t4,$t3,1
    addu $t3,$t3,$t4
    sll $t3,$t3,1
    addu $t7,$s0,$t3
    move $t9,$zero
u_r:
    move $t3,$t7
    move $t5,$t1
    move $t6,$zero
u_p:
    bnez $t9,u_h
    nop
    lbu $t8,0($a0)
    addiu $a0,$a0,1
    addiu $t9,$zero,8
u_h:
    andi $t4,$t8,1
    srl $t8,$t8,1
    addiu $t9,$t9,-1
    beqz $t4,u_n
    nop
    lbu $v0,0($t3)
    sllv $v1,$t0,$t6
    or $v0,$v0,$v1
    sb $v0,0($t3)
u_n:
    beqz $t6,u_o
    addiu $t5,$t5,-1
    addiu $t3,$t3,1
    move $t6,$zero
    j u_c
    nop
u_o:
    addiu $t6,$zero,4
u_c:
    bnez $t5,u_p
    nop
    addiu $t2,$t2,-1
    bnez $t2,u_r
    addiu $t7,$t7,6
    addiu $t0,$zero,{cfg['ncol']}
    divu $zero,$a2,$t0
    mflo $t1
    mfhi $t2
    sll $t3,$t2,1
    addu $t3,$t3,$t2
    addiu $t3,$t3,{cfg['page_x']}
    addiu $t5,$zero,{CH}
    multu $t1,$t5
    mflo $t4
    addiu $t4,$t4,{cfg['page_y']}
    lui $a0,{hi(V['RECT'])}
    addiu $a0,$a0,{lo(V['RECT'])}
    sh $t3,0($a0)
    sh $t4,2($a0)
    addiu $t0,$zero,3
    sh $t0,4($a0)
    sh $t5,6($a0)
    jal {LOADIMAGE}
    move $a1,$s0
    lw $ra,0x24($sp)
    lw $s0,0x20($sp)
    jr $ra
    addiu $sp,$sp,0x28
    """)
    # --- H: (이름의 _ 는 원래대로 빈칸 · 버튼 아이콘 ~ ✕ # △ { ○ } □ 는 원래 글꼴 그림을 캐시 페이지로 복사해 씀: 12-16 «~확인» 제보) a0 = 글자 포인터 → v0 = 변환값(글꼴 시작 더하기 전, 음수 = 공백·없음), v1 = 더 넘길 바이트
    t.code('H', f"""
    addiu $sp,$sp,-0x40
    sw $ra,0x3c($sp)
    sw $s0,0x38($sp)
    sw $s1,0x34($sp)
    sw $s2,0x30($sp)
    sw $s3,0x2c($sp)
    lbu $t0,0($a0)
    move $s3,$zero
    sltiu $t1,$t0,0x80
    bnez $t1,h_asc
    sltiu $t1,$t0,0xa0
    beqz $t1,h_map
    nop
    lbu $t2,1($a0)
    nop
    sltiu $t1,$t2,0xa0
    bnez $t1,h_blank_sj
    nop
    addiu $t0,$t0,-0x80
    sll $t1,$t0,5
    sll $t0,$t0,6
    addu $t0,$t0,$t1
    addiu $t2,$t2,-0xa0
    addu $s0,$t0,$t2
    j h_key
    addiu $s3,$zero,1
h_asc:
    lui $t3,{hi(V['KO'])}
    lw $t3,{lo(V['KO'])}($t3)
    addiu $s0,$t0,-0x21
    beqz $t3,h_map
    sltiu $t1,$s0,94
    beqz $t1,h_map
    addiu $t2,$zero,0x5f
    beq $t0,$t2,h_map
    nop
    {ICO}
h_key:
    jal {t.C['R']}
    nop
    lui $t3,{hi(cfg['fontbase'])}
    lw $t3,{lo(cfg['fontbase'])}($t3)
    lui $t4,{hi(V['REC'])}
    addiu $t4,$t4,{lo(V['REC'])}
    move $s2,$t4
    addiu $t7,$zero,0xfffffffe
    andi $t7,$t7,0xffff
h_k:
    lhu $t5,12($t4)
    nop
    beq $t5,$t7,h_kd
    nop
    beq $t5,$t3,h_kf
    nop
    j h_k
    addiu $t4,$t4,28
h_kf:
    lhu $t6,10($t4)
    nop
    sltu $t6,$s0,$t6
    beqz $t6,h_kd
    nop
    move $s2,$t4
h_kd:
    lhu $t6,10($s2)
    lhu $t5,8($s2)
    sltu $t6,$s0,$t6
    beqz $t6,h_blank2
    addu $a3,$t5,$s0
    lui $t0,{hi(V['SLOTOF'])}
    addiu $t0,$t0,{lo(V['SLOTOF'])}
    addu $t0,$t0,$a3
    lbu $s1,0($t0)
    nop
    sltiu $t1,$s1,0xff
    bnez $t1,h_have
    nop
    lui $t3,{hi(V['RR'])}
    lw $s1,{lo(V['RR'])}($t3)
    nop
    addiu $t4,$s1,1
    sltiu $t5,$t4,{NS}
    bnez $t5,h_rr
    nop
    move $t4,$zero
h_rr:
    sw $t4,{lo(V['RR'])}($t3)
    lui $t5,{hi(V['CODEOF'])}
    addiu $t5,$t5,{lo(V['CODEOF'])}
    sll $t6,$s1,1
    addu $t5,$t5,$t6
    lhu $t6,0($t5)
    addiu $t8,$zero,0xff
    sltiu $t7,$t6,{NK}
    beqz $t7,h_old
    nop
    lui $t7,{hi(V['SLOTOF'])}
    addiu $t7,$t7,{lo(V['SLOTOF'])}
    addu $t7,$t7,$t6
    sb $t8,0($t7)
h_old:
    sh $a3,0($t5)
    sb $s1,0($t0)
    lbu $t1,20($s2)
    lw $a0,0($s2)
    multu $s0,$t1
    mflo $t1
    addu $a0,$a0,$t1
    move $a1,$s2
    jal {t.C['U']}
    move $a2,$s1
h_have:
    addiu $t0,$zero,{cfg['ncol']}
    divu $zero,$s1,$t0
    mflo $t1
    mfhi $t2
    sll $t3,$t2,1
    addu $t3,$t3,$t2
    addiu $t3,$t3,{cfg['page_x']}
    addiu $t5,$zero,{CH}
    multu $t1,$t5
    mflo $t4
    addiu $t4,$t4,{cfg['page_y']}
    lui $t6,{hi(cfg['fontbase'])}
    lw $t6,{lo(cfg['fontbase'])}($t6)
    lui $t7,{hi(TABLE)}
    addiu $t7,$t7,{lo(TABLE)}
    sll $t8,$t6,4
    addu $t8,$t8,$t7
    lh $t9,4($t8)
    lh $t0,6($t8)
    lui $t8,{hi(V['SCR'])}
    addiu $t8,$t8,{lo(V['SCR'])}
    sh $t3,0($t8)
    sh $t4,2($t8)
    sh $t9,4($t8)
    sh $t0,6($t8)
    sh $t5,10($t8)
    sh $zero,12($t8)
    sltiu $t1,$s0,94
    beqz $t1,h_kadv
    lbu $t9,21($s2)
    lw $t1,4($s2)
    nop
    addu $t1,$t1,$s0
    lbu $t9,0($t1)
h_kadv:
    addiu $t3,$zero,3
    sh $t3,8($t8)
    sh $t9,14($t8)
    ori $v0,$zero,{scr}
    subu $v0,$v0,$t6
    j h_done
    move $v1,$s3
{ICOB.replace('{RR}', hex(t.C['R']))}
h_blank2:
    move $v1,$s3
    j h_done
    addiu $v0,$zero,-1
h_blank_sj:
    sltiu $t1,$t2,0x40
    bnez $t1,h_blank
    addiu $t1,$t0,-0x81
    sltiu $t3,$t1,2
    beqz $t3,h_blank
    sll $t3,$t1,5
    sll $t1,$t1,6
    addu $t1,$t1,$t3
    addu $t1,$t1,$t2
    lui $t3,{hi(V['SJ'])}
    addu $t3,$t3,$t1
    lbu $t0,{lo(V['SJ'])}-0x40($t3)
    lui $t1,{hi(cfg['map'])}
    addiu $t1,$t1,{lo(cfg['map'])}
    sll $t0,$t0,{cfg['msh']}
    addu $t1,$t1,$t0
    {cfg['mld']} $v0,0($t1)
    j h_done
    addiu $v1,$zero,1
h_blank:
    move $v1,$zero
    j h_done
    addiu $v0,$zero,-1
h_map:
    lui $t1,{hi(cfg['map'])}
    addiu $t1,$t1,{lo(cfg['map'])}
    sll $t0,$t0,{cfg['msh']}
    addu $t1,$t1,$t0
    {cfg['mld']} $v0,0($t1)
    move $v1,$zero
h_done:
    lw $ra,0x3c($sp)
    lw $s0,0x38($sp)
    lw $s1,0x34($sp)
    lw $s2,0x30($sp)
    lw $s3,0x2c($sp)
    jr $ra
    addiu $sp,$sp,0x40
    """)
    return dict(scr=scr, nslot=NS, keys=NK)

def jstub(t, name, ptr, off, out, back, add_base=None, post='', end2=False, soff=None, peek=False):
    """구간 «j 스텁» 용 스텁: H(ptr+off) → out (add_base 면 글꼴 시작 더함, 음수는 -1), ptr += v1. ptr None 이면 포인터는 스택 soff 에만.
    soff = 호출자 sp 기준 포인터 사본 자리(같이 넘김). end2: 글자 0 이면 out = -2"""
    p = ptr or 'v1'; keep = [r for r in T if r not in (out, ptr)]; fr = 0x50
    sv = '\n'.join(f'sw ${r},{4 * i}($sp)' for i, r in enumerate(keep)); ld = '\n'.join(f'lw ${r},{4 * i}($sp)' for i, r in enumerate(keep))
    src = f"""
    addiu $sp,$sp,-{fr}
    sw $ra,0x4c($sp)
    {sv}
    """
    if ptr: src += f'sw ${ptr},0x48($sp)\n'
    if end2: src += f"""
    lbu $at,{off}(${ptr})
    nop
    bnez $at,{name}_go
    nop
    j {name}_ret
    addiu ${out},$zero,-2
{name}_go:
    """
    if ptr: src += f"""
    jal {t.C['H']}
    addiu $a0,${ptr},{off}
    lw ${ptr},0x48($sp)
    nop
    {'nop' if peek else f'addu ${ptr},${ptr},$v1'}
    """
    else: src += f"""
    lw $a0,{fr + soff}($sp)
    jal {t.C['H']}
    nop
    """
    if soff is not None: src += f"""
    lw $at,{fr + soff}($sp)
    nop
    addu $at,$at,$v1
    sw $at,{fr + soff}($sp)
    """
    if add_base: src += f"""
    bgez $v0,{name}_pos
    nop
    j {name}_ret
    addiu ${out},$zero,-1
{name}_pos:
    lui $at,{hi(add_base)}
    lw $at,{lo(add_base)}($at)
    nop
    addu ${out},$v0,$at
{name}_ret:
    """
    else: src += f'move ${out},$v0\n'
    src += f"""
    {ld}
    lw $ra,0x4c($sp)
    addiu $sp,$sp,{fr}
    {post}
    j {back}
    nop
    """
    return t.code(name, src)

def no_branch_into(code, base, regions):
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN); md.skipdata = True
    for ins in md.disasm(code, base):
        if ins.mnemonic.startswith('b') or ins.mnemonic == 'j':
            try: x = int(ins.op_str.split(',')[-1].strip(), 16)
            except ValueError: continue
            for a, z in regions:
                if a < x < z and not a <= ins.address < z: raise SystemExit(f'구간 안으로 들어오는 분기 {hex(ins.address)} → {hex(x)}')
    for a, z in regions:
        w = struct.unpack_from('<I', code, a - 4 - base)[0]; op = w >> 26
        if op in (1, 2, 3, 4, 5, 6, 7) or (op == 0 and (w & 0x3F) in (8, 9)): raise SystemExit(f'{hex(a)} 구간 시작이 지연 슬롯')
