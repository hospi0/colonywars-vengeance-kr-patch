# -*- coding: utf-8 -*-
r"""벤전스 디스크 빌드 (2026-12-16, 1편 build_disc 옮김) — 원본 트랙 1(읽기만) → work/build/<이름> (Track 1).bin
  실행 파일 SLUS_007.22 도 바꿈(안에 FRONT.OVL 과 같은 메뉴 사본이 있음)
  GAME.RSC = 원본 + 글 파일(build_text) + GAME.OVL·FRONT.OVL(한글 훅·화면 글) → 커지면 데이터 끝으로 옮기고 디렉터리·볼륨 크기·ZZZ.ZZZ(음악 트랙 더미) 고침
  write_image 는 뉴클리어 스트라이크 tools/build_poc.py 에서 옮김(cdecc.py 도). 트랙 2(음악)는 그대로 쓰면 됨(트랙마다 따로 bin).
  python tools/build_disc.py          → 미리보기(메모리 안 조립·묶음 검산만, 파일 안 씀)
  python tools/build_disc.py --write       → work/build/ 에 이미지 쓰기(★하스피 허락 받고)"""
import os, sys, struct, hashlib
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import cdecc, disc, rsc, build_text, build_game, build_front
os.makedirs(os.path.join(R, 'work', 'build'), exist_ok=True)
SEC = 2352
DUMMY = '/ZZZ.ZZZ'


def write_image(src, dst, files, new):
    img = bytearray(open(src, 'rb').read())
    nsec = len(img) // SEC
    last_end = max(l + (s + 2047) // 2048 for n, (l, s) in files.items() if l < nsec)
    assert nsec - last_end == 150
    post = img[last_end * SEC:]
    img = img[:last_end * SEC]
    cur = last_end
    place = {}
    for n, b in new.items():
        l, s = files[n]
        if (len(b) + 2047) // 2048 <= (s + 2047) // 2048:
            place[n] = l
            for k in range(0, len(b), 2048):
                p = (l + k // 2048) * SEC; sec = bytearray(img[p:p + SEC])
                ch = b[k:k + 2048]; sec[24:24 + 2048] = ch + b'\0' * (2048 - len(ch))
                cdecc.fix_any(sec, l + k // 2048); img[p:p + SEC] = sec
        else:
            place[n] = cur; ns = (len(b) + 2047) // 2048
            for k in range(ns):
                sec = bytearray(SEC); sec[1:11] = b'\xff' * 10
                sub = bytes([0, 0, 0x89 if k == ns - 1 else 0x08, 0]); sec[16:20] = sub; sec[20:24] = sub
                ch = b[k * 2048:k * 2048 + 2048]; sec[24:24 + len(ch)] = ch
                cdecc.set_header(sec, cur + k); cdecc.fix_sector(sec); img += sec
            cur += ns
    grow = cur - last_end
    for k in range(150):
        sec = bytearray(post[k * SEC:(k + 1) * SEC]); cdecc.fix_any(sec, cur + k); img += sec

    def fix_rec(name, lba=None, size=None):
        parts = name.strip('/').split('/')
        pvd_p = 16 * SEC + 24
        root = struct.unpack_from('<I', img, pvd_p + 158)[0]; rsz = struct.unpack_from('<I', img, pvd_p + 166)[0]
        dl, dsz = root, rsz
        for i, part in enumerate(parts):
            found = None
            for sn in range((dsz + 2047) // 2048):
                base = (dl + sn) * SEC + 24; j = 0
                while j < 2048:
                    L = img[base + j]
                    if L == 0: break
                    nm = bytes(img[base + j + 33:base + j + 33 + img[base + j + 32]]).decode('latin1').split(';')[0]
                    if nm == part: found = (base + j, dl + sn); break
                    j += L
                if found: break
            assert found, name
            p, secl = found
            if i < len(parts) - 1:
                dl = struct.unpack_from('<I', img, p + 2)[0]; dsz = struct.unpack_from('<I', img, p + 10)[0]; continue
            if lba is not None: struct.pack_into('<I', img, p + 2, lba); struct.pack_into('>I', img, p + 6, lba)
            if size is not None: struct.pack_into('<I', img, p + 10, size); struct.pack_into('>I', img, p + 14, size)
            sec = bytearray(img[secl * SEC:(secl + 1) * SEC]); cdecc.fix_any(sec); img[secl * SEC:(secl + 1) * SEC] = sec
    for n, b in new.items(): fix_rec(n, place[n], len(b))
    if grow:
        l, s = files[DUMMY]; fix_rec(DUMMY, l + grow)
        p = 16 * SEC + 24; v = struct.unpack_from('<I', img, p + 80)[0] + grow
        struct.pack_into('<I', img, p + 80, v); struct.pack_into('>I', img, p + 84, v)
        sec = bytearray(img[16 * SEC:17 * SEC]); cdecc.fix_any(sec); img[16 * SEC:17 * SEC] = sec
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(img)
    print('옮김', {n: place[n] for n in new if place[n] != files[n][0]}, '늘어난 섹터', grow)



def make():
    orig = open(os.path.join(R, 'work', 'disc0', 'GAME.RSC'), 'rb').read(); assert rsc.build(orig, 20, {}) == orig, '무변경 재조립 ≠ 원본'
    new, _ = build_text.build(); pad = lambda b: b + b'\0' * (-len(b) % 4)
    g, gi, _ = build_game.build(); f, fi, _ = build_front.build(); new['GAME.OVL'], new['FRONT.OVL'] = pad(g), pad(f); exe = build_front.build_exe(f)
    out = rsc.build(orig, 20, new); E0 = {n: orig[o:o + s] for n, o, s in rsc.entries(orig, 20)}
    for n, o, s in rsc.entries(out, 20): assert out[o:o + s] == pad(new.get(n, E0[n])), ('묶음 검산 실패', n)
    open(os.path.join(R, 'work', 'build', 'GAME.OVL'), 'wb').write(g); open(os.path.join(R, 'work', 'build', 'FRONT.OVL'), 'wb').write(f)
    return orig, out, exe, sorted(new)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); WRITE = '--write' in sys.argv; n = 0
    src = disc.bin_path(n); files = {nm: (l, s) for nm, l, s in disc.files(src)}; orig, new_rsc, exe, changed = make(); assert disc.read('/GAME.RSC', src) == orig
    NEW = {'/GAME.RSC': new_rsc, '/SLUS_007.22': exe}; o = sorted((l, nm) for nm, (l, s) in files.items())
    for nm, b in NEW.items():
        l, s = files[nm]; nx = min(x for x, _ in o if x > l); ns, os_ = (len(b) + 2047) // 2048, (s + 2047) // 2048
        print(nm, s, '→', len(b), '섹터', os_, '→', ns, '다음 파일까지', nx - l, '(옮김)' if ns > os_ else '(제자리)')
    print('바꾼 묶음 항목', len(changed))
    if WRITE:
        fin = os.path.join(R, 'work', 'build', disc.NAMES[n] + ' (Track 1).bin'); dst = fin + '.part'      # 끝까지 검산한 뒤에만 정식 이름으로(중간 실패본이 설치되지 않게)
        if os.path.exists(fin): os.remove(fin)
        write_image(src, dst, files, NEW)
        import mv_sub
        want = sorted(x.split('/')[1] for x in mv_sub.load()); mv = mv_sub.put_movies(dst, n, files); assert sorted(x[0] for x in mv) == want, set(want) ^ {x[0] for x in mv}
        f = open(dst, 'rb')
        for nm, l, cnt in mv:
            kr = open(os.path.join(mv_sub.OUT, f'disc{n}', nm + '.str'), 'rb').read(); f.seek(l * SEC); raw = f.read(cnt * SEC); k = len(kr) // SEC; assert all(raw[i * SEC + 16:i * SEC + 2072] == kr[i * SEC + 16:i * SEC + 2072] for i in range(k - 1)) and raw[-SEC + 24:-SEC + 2072] == kr[-SEC + 24:-SEC + 2072] and raw[-SEC + 18] & 0x80, nm
        f.close(); print('동영상 자막', len(mv), '편')
        for nm, l, s in disc.files(src):                                          # 안 바꾼 파일은 원본과 같은지(작은 파일 전부 + PAK 은 앞부분)
            if nm in NEW or nm.endswith('.STX') or nm == DUMMY: continue
            a = disc.sec(open(src, 'rb'), l, min(2000, (s + 2047) // 2048)); l2 = {x: y for x, y, _ in disc.files(dst)}[nm]; assert disc.sec(open(dst, 'rb'), l2, min(2000, (s + 2047) // 2048)) == a, nm
        for nm, b in NEW.items(): assert disc.read(nm, dst) == b, nm
        import gc; gc.collect(); os.replace(dst, fin); dst = fin
        print('→', dst, os.path.getsize(dst), 'md5', hashlib.md5(open(dst, 'rb').read()).hexdigest())
