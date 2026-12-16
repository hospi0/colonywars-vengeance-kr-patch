# -*- coding: utf-8 -*-
r"""미션 음성 MISSIONS.PAK·브리핑 BRIEFING.PAK → 클립 wav (2026-12-16, 1편 db_dump.py 옮김)
  목차 «STDT»: u32 수 + 24B (시작 섹터, 마지막 섹터, …, 번호, 섹터 수 n, 길이 1/300초). 교차 간격 = (마지막−시작)/(n−1), n·64 = 모노 18.9k, n·16 = 스테레오 37.8k(음악)
  python tools/vo_dump.py → work/voice/{mis,brf}/NNN.wav + work/voice/*.tsv"""
import os, sys, struct, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); sys.path.insert(0, HERE)
import disc
FF = r'C:\claude\utils\ps1\ffmpeg.exe'
def main():
    p = disc.bin_path(0); F = {n: (l, s) for n, l, s in disc.files(p)}; f = open(p, 'rb')
    for tag, nm in (('mis', 'MISSIONS'), ('brf', 'BRIEFING')):
        l, s = F[f'/{nm}.PAK']; b = open(os.path.join(R, 'work', 'rsc', nm + '.INF'), 'rb').read(); n_ = struct.unpack_from('<I', b, 4)[0]
        od = os.path.join(R, 'work', 'voice', tag); os.makedirs(od, exist_ok=True); rows = []; q = os.path.join(tempfile.mkdtemp(), 'c.str')
        for i in range(n_):
            st, en, msf, no, n, t = struct.unpack_from('<6I', b, 8 + 24 * i); step = (en - st) // (n - 1) if n > 1 else 0
            secs = []
            for k in range(n): f.seek((l + st + k * step) * 2352); secs.append(f.read(2352))
            ch = {x[17] for x in secs}; cod = {x[19] for x in secs}
            rows.append((i, st, step, n, t // n, round(t / 300, 2), sorted(ch), sorted(cod)))
            if t // n == 16: continue                                  # 음악
            open(q, 'wb').write(b''.join(x[:17] + b'\0' + x[18:21] + b'\0' + x[22:] for x in secs))
            subprocess.run([FF, '-v', 'error', '-y', '-f', 'psxstr', '-i', q, os.path.join(od, f'{i:03d}.wav')], check=True)
        open(os.path.join(R, 'work', 'voice', tag + '.tsv'), 'w').write('\n'.join('\t'.join(map(str, r)) for r in rows)); print(nm, len(rows), '말', sum(r[4] != 16 for r in rows), '섞임', [r for r in rows if len(r[6]) > 1][:4])
if __name__ == '__main__': main()
