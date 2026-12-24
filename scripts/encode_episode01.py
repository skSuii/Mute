# -*- coding: utf-8 -*-
"""《空区间》第 1 集 成片编码：ffmpeg (imageio-ffmpeg) 把 final/f%04d.png + 音频 WAV 编码为 MP4"""
import os, sys, subprocess, argparse, shutil, time
sys.path.insert(0, r'C:\Users\14853\Documents\Mute\scripts\_pylib')


def find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    p = r'C:\Users\14853\Documents\Mute\scripts\_pylib\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe'
    if os.path.exists(p):
        return p
    return shutil.which('ffmpeg')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--final', required=True)
    ap.add_argument('--audio', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--crf', type=int, default=17)
    ap.add_argument('--preset', default='medium')
    ap.add_argument('--fps', type=int, default=24)
    a = ap.parse_args()
    ff = find_ffmpeg()
    if not ff or not os.path.exists(ff):
        print('[encode] ffmpeg not found'); sys.exit(2)
    # 检查帧完整性
    missing = []
    n_ok = 0
    for f in range(1, 1561):
        if os.path.exists(os.path.join(a.final, 'f%04d.png' % f)):
            n_ok += 1
        else:
            missing.append(f)
    print('[encode] frames present:', n_ok, 'missing:', len(missing), missing[:10])
    if missing:
        print('[encode] ABORT: missing frames'); sys.exit(3)
    cmd = [ff, '-y', '-hide_banner', '-loglevel', 'warning',
           '-framerate', str(a.fps), '-start_number', '1',
           '-i', os.path.join(a.final, 'f%04d.png'),
           '-i', a.audio,
           '-c:v', 'libx264', '-preset', a.preset, '-crf', str(a.crf),
           '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1',
           '-x264-params', 'keyint=48:min-keyint=24:scenecut=0',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
           '-movflags', '+faststart', '-shortest', a.out]
    print('[encode] cmd:', ' '.join(cmd))
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = r.stdout.decode('utf-8', 'replace')
    print(out[-2000:])
    print('[encode] exit', r.returncode, 'in %.1fs' % (time.time() - t0))
    if r.returncode == 0 and os.path.exists(a.out):
        print('[encode] OK', a.out, os.path.getsize(a.out), 'bytes')
    else:
        sys.exit(4)


if __name__ == '__main__':
    main()