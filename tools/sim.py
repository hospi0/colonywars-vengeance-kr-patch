# -*- coding: utf-8 -*-
r"""벤전스 훅 흉내 (2026-12-16): 스테이트 램에 원래/새 오버레이를 얹어 그리기 함수를 돌림 — 영어는 램 차이 0, 한글은 GPU 목록을 그려 확인
  새 코드는 «램이 원본과 같은 워드»에만 덮어 실행 중 바뀐 변수는 살림 (나중에 배포 바이트로도 돌리려고 build/ 파일을 읽음)"""
import os, sys, struct
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
from unicorn import *; from unicorn.mips_const import *
import hook
P = lambda a: a & 0x1FFFFF; END = 0x80000F00; BASE = hook.OVL_BASE
rd = lambda *p: open(os.path.join(R, *p), 'rb').read()
class Sim:
    def __init__(s, state, ovl, new=True):
        s.ram = bytearray(rd('work', 'state', state, 'ram.bin')); o = rd('work', 'rsc', ovl); n = rd('work', 'build', ovl) if new else o; s.vram = np.frombuffer(rd('work', 'state', state, 'vram.bin'), '<u2').reshape(512, 1024).copy()
        b = P(BASE)
        if new:
            for i in range(0, len(o), 4):
                if s.ram[b + i:b + i + 4] == o[i:i + 4] or o[i:i + 4] != n[i:i + 4]: s.ram[b + i:b + i + 4] = n[i:i + 4]
            s.ram[b + len(o):b + len(n)] = n[len(o):]
        s.tail = (b + len(o), b + len(n)); s.log = []; s.boot()
    def boot(s):
        mu = s.mu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_LITTLE_ENDIAN); mu.mem_map(0, 0x200000); mu.mem_write(0, bytes(s.ram)); mu.mem_map(0x1F800000, 0x1000); s.skip = {}; s.fmt = {0x8005E4F8}
        def h(uc, a, sz, _):
            a |= 0x80000000
            if a == END: uc.emu_stop(); return
            if a == hook.LOADIMAGE:
                x, y, w, hh = struct.unpack('<4h', uc.mem_read(P(uc.reg_read(UC_MIPS_REG_A0)), 8)); s.log.append((x, y, w, hh)); s.vram[y:y + hh, x:x + w] = np.frombuffer(bytes(uc.mem_read(P(uc.reg_read(UC_MIPS_REG_A1)), w * hh * 2)), '<u2').reshape(hh, w)
            if a & 0x1FFFFF == 0xA0:                                          # BIOS A 함수(문자열)
                g = uc.reg_read; f = g(UC_MIPS_REG_T1); a0, a1, a2 = g(UC_MIPS_REG_A0), g(UC_MIPS_REG_A1), g(UC_MIPS_REG_A2)
                cs = lambda q: bytes(uc.mem_read(P(q), 600)).split(b'\0')[0]; v = a0
                if f == 0x1B: v = len(cs(a0))
                elif f == 0x19: uc.mem_write(P(a0), cs(a1) + b'\0')
                elif f == 0x15: uc.mem_write(P(a0) + len(cs(a0)), cs(a1) + b'\0')
                elif f == 0x2A: uc.mem_write(P(a0), bytes(uc.mem_read(P(a1), a2)))
                elif f in (0x1E, 0x1C): i = cs(a0).find(bytes([a1 & 255])); v = a0 + i if i >= 0 else 0
                elif f == 0x17: v = 0 if cs(a0) == cs(a1) else 1
                elif f == 0x24: i = cs(a0).find(cs(a1)); v = a0 + i if i >= 0 else 0
                else: raise SystemExit('BIOS A %x' % f)
                uc.reg_write(UC_MIPS_REG_V0, v & 0xFFFFFFFF); uc.reg_write(UC_MIPS_REG_PC, g(UC_MIPS_REG_RA)); return
            if a in s.fmt:                                                       # sprintf(%s·%d)
                g = uc.reg_read; sp = g(UC_MIPS_REG_SP); cs = lambda q: bytes(uc.mem_read(P(q), 600)).split(b'\0')[0]; ar = [g(UC_MIPS_REG_A2), g(UC_MIPS_REG_A3)] + list(struct.unpack('<4I', uc.mem_read(P(sp + 16), 16)))
                import re; it = iter(ar); o = re.sub(rb'%[sd]', lambda q: cs(next(it)) if q.group() == b'%s' else b'%d' % next(it), cs(g(UC_MIPS_REG_A1))); uc.mem_write(P(g(UC_MIPS_REG_A0)), o + b'\0'); uc.reg_write(UC_MIPS_REG_V0, len(o)); uc.reg_write(UC_MIPS_REG_PC, g(UC_MIPS_REG_RA)); return
            if a == 0x8006EB94:
                x, y, w, hh = struct.unpack('<4h', uc.mem_read(P(uc.reg_read(UC_MIPS_REG_A0)), 8)); X, Y = uc.reg_read(UC_MIPS_REG_A1), uc.reg_read(UC_MIPS_REG_A2); s.vram[Y:Y + hh, X:X + w] = s.vram[y:y + hh, x:x + w].copy(); s.log.append(('move', X, Y, w, hh))
            if a == 0x8006EB94 or a == hook.LOADIMAGE or a in s.skip: uc.reg_write(UC_MIPS_REG_PC, uc.reg_read(UC_MIPS_REG_RA))
        mu.hook_add(UC_HOOK_CODE, h)
    def w(s, a, v): s.mu.mem_write(P(a), struct.pack('<I', v & 0xFFFFFFFF))
    def r(s, a): return struct.unpack('<I', s.mu.mem_read(P(a), 4))[0]
    def call(s, fn, *a, sp=0x801F0000, n=3000000):
        for i, v in enumerate(a[4:]): s.w(sp + 0x10 + 4 * i, v)
        regs = [UC_MIPS_REG_S0 + i for i in range(8)]; [s.mu.reg_write(q, 0x7770000 + i) for i, q in enumerate(regs)]
        for q, v in zip((UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3), a): s.mu.reg_write(q, v & 0xFFFFFFFF)
        s.mu.reg_write(UC_MIPS_REG_SP, sp); s.mu.reg_write(UC_MIPS_REG_RA, END); s.mu.emu_start(fn, END, count=n)
        assert s.mu.reg_read(UC_MIPS_REG_PC) & 0x1FFFFFFF == END & 0x1FFFFFFF, '끝까지 못 돎 ' + hex(s.mu.reg_read(UC_MIPS_REG_PC))
        assert s.mu.reg_read(UC_MIPS_REG_SP) == sp and [s.mu.reg_read(q) for q in regs] == [0x7770000 + i for i in range(8)], '레지스터 보존'
        return s.mu.reg_read(UC_MIPS_REG_V0)
    def mem(s): return bytes(s.mu.mem_read(0, 0x200000))
    def prims(s, start):
        m = s.mem(); w = lambda a: struct.unpack_from('<I', m, a)[0]; a = P(start); out = []
        while a != 0xFFFFFF and len(out) < 9000:
            t = w(a & 0x1FFFFF); n = t >> 24
            if n: out.append([w((a & 0x1FFFFF) + 4 + 4 * i) for i in range(n)])
            a = t & 0xFFFFFF
        return out
    def render(s, pr, size, tp=0):
        W, H = size; fb = np.zeros((H, W, 3), int); v = s.vram; c5 = lambda c: np.array([c & 31, c >> 5 & 31, c >> 10 & 31])
        sx = lambda x: (x & 0x7FF) - ((x & 0x400) << 1)
        for q in pr:
            i = 0
            while i < len(q):
                op = q[i] >> 24
                if op == 0xE1: tp = q[i] & 0x1FF; i += 1
                elif op in (0x60, 0x62):
                    x, y, w, h = sx(q[i + 1]), sx(q[i + 1] >> 16), q[i + 2] & 0xFFFF, q[i + 2] >> 16; c = np.array([q[i] & 255, q[i] >> 8 & 255, q[i] >> 16 & 255]) >> 3; a = fb[max(0, y):y + h, max(0, x):x + w]
                    a[:] = np.clip(a // 2 + c // 2 if op == 0x62 else c, 0, 31); i += 3
                elif op in (0x64, 0x65, 0x66, 0x67, 0x2C, 0x2D, 0x2E, 0x2F):
                    if op >= 0x60:
                        x, y, u, vv, cl, w, h, t_ = sx(q[i + 1]), sx(q[i + 1] >> 16), q[i + 2] & 255, q[i + 2] >> 8 & 255, q[i + 2] >> 16, q[i + 3] & 0xFFFF, q[i + 3] >> 16, tp; i0 = i; i += 4
                    else:
                        xs = [sx(q[i + k]) for k in (1, 3, 5, 7)]; ys = [sx(q[i + k] >> 16) for k in (1, 3, 5, 7)]; x, y = min(xs), min(ys); w, h = max(xs) - x, max(ys) - y; u, vv, cl, t_ = q[i + 2] & 255, q[i + 2] >> 8 & 255, q[i + 2] >> 16, q[i + 4] >> 16; i0 = i; i += 9
                    if t_ >> 7 & 3 or w > 256 or h > 256: continue
                    tint = np.array([q[i0] & 255, q[i0] >> 8 & 255, q[i0] >> 16 & 255])
                    for r in range(h):
                        for k in range(w):
                            X, Y = x + k, y + r
                            if 0 <= X < W and 0 <= Y < H:
                                t = int(v[(t_ >> 4 & 1) * 256 + (vv + r & 255), ((t_ & 15) * 64 + (u + k) // 4) & 1023]) >> 4 * ((u + k) & 3) & 15; c = int(v[cl >> 6 & 511, (cl & 63) * 16 + t])
                                if c:
                                    f = np.clip(c5(c) * (tint if not op & 1 else 128) // 128, 0, 31); fb[Y, X] = np.clip(fb[Y, X] + f, 0, 31) if op & 2 and c >> 15 else f
                else: i += 1 if op not in (0x20, 0x28, 0x30, 0x38, 0x40, 0x48, 0x50) else len(q)
        return (fb * 8).astype('u1')
