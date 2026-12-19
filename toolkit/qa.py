"""Full-video check for a finished What If Short. Run it on final.mp4 BEFORE committing or uploading:

    python3 qa.py final.mp4            # (from the episode folder, so it can read `episode.py cuts`)

It prints PASS/FAIL lines and writes qa_sheet_1.png, qa_sheet_2.png, ... : a frame every 0.5 s of the
finished video, labelled with its time. Look at every sheet with the Read tool. Watch for: a frame that is blank,
black or garbled; a character filling or clipped by the frame; captions or facts covered up or cut off; a
shot that holds too long; text that is too small to read on a phone. Exit code 1 if any check FAILs.
"""
import json, os, re, subprocess, sys
import cairocffi as cairo

def sh(*a): return subprocess.run(a, capture_output=True, text=True)

def main(video):
    fails = []
    def check(ok, msg):
        print(('PASS ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)

    pr = json.loads(sh('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video).stdout)
    v = next(s for s in pr['streams'] if s['codec_type'] == 'video')
    a = [s for s in pr['streams'] if s['codec_type'] == 'audio']
    dur = float(pr['format']['duration'])
    check(v['codec_name'] == 'h264' and (v['width'], v['height']) == (1080, 1920), f"video h264 1080x1920 (got {v['codec_name']} {v['width']}x{v['height']})")
    check(v['r_frame_rate'] == '30/1', f"30 fps (got {v['r_frame_rate']})")
    check(bool(a) and a[0]['codec_name'] == 'aac', 'AAC audio track present')
    check(24 <= dur <= 46, f'duration {dur:.1f} s is within 24-46 s (target 28-38 s)')

    # loudness: approved mix lands near -16 LUFS integrated with peaks under -1 dBTP
    lo = sh('ffmpeg', '-hide_banner', '-nostats', '-i', video, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', lo); TP = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', lo)
    if I: check(-19 <= float(I[-1]) <= -12, f'loudness {I[-1]} LUFS is within -19..-12')
    if TP: check(float(TP[-1]) <= -0.5, f'true peak {TP[-1]} dBFS is at most -0.5')

    # silence longer than 1.5 s (voice or music dropped out)
    si = sh('ffmpeg', '-hide_banner', '-nostats', '-i', video, '-af', 'silencedetect=n=-45dB:d=1.5', '-f', 'null', '-').stderr
    gaps = re.findall(r'silence_start: ([\d.]+)', si)
    gaps = [g for g in gaps if float(g) < dur - 2.0]   # the music fades out at the very end
    check(not gaps, 'no silent stretch over 1.5 s' + (f' (starts at {", ".join(gaps)} s)' if gaps else ''))

    # black or frozen video
    bd = sh('ffmpeg', '-hide_banner', '-nostats', '-i', video, '-vf', 'blackdetect=d=0.3:pix_th=0.08', '-an', '-f', 'null', '-').stderr
    bl = re.findall(r'black_start:([\d.]+)', bd)
    check(not bl, 'no black frames' + (f' (at {", ".join(bl)} s)' if bl else ''))
    fz = sh('ffmpeg', '-hide_banner', '-nostats', '-i', video, '-vf', 'freezedetect=n=0.001:d=2.5', '-an', '-f', 'null', '-').stderr
    fr = re.findall(r'freeze_start: ([\d.]+)', fz)
    check(not fr, 'no frozen picture over 2.5 s' + (f' (at {", ".join(fr)} s)' if fr else ''))

    # pacing: needs the episode's cut list
    if os.path.exists('episode.py'):
        c = json.loads(sh(sys.executable, 'episode.py', 'cuts').stdout)
        cuts = c['cuts'] + [c['total']]
        long = [(round(cuts[i], 1), round(cuts[i + 1] - cuts[i], 1)) for i in range(len(cuts) - 1) if cuts[i + 1] - cuts[i] > 3.6]
        check(not long, 'every shot is at most 3.6 s' + (f' (too long: ' + ', '.join(f'{l} s shot at {s} s' for s, l in long) + ')' if long else ''))
        check(abs(c['total'] - dur) < 0.3, f"video length matches the plan ({c['total']} s)")

    # contact sheets: a frame every 0.5 s
    os.makedirs('qa_frames', exist_ok=True)
    for f in os.listdir('qa_frames'): os.remove(os.path.join('qa_frames', f))
    sh('ffmpeg', '-loglevel', 'error', '-i', video, '-vf', 'fps=2,scale=216:384', 'qa_frames/f%04d.png')
    frames = sorted(os.listdir('qa_frames')); per = 32; cols = 8
    for n in range(0, len(frames), per):
        chunk = frames[n:n + per]; rows = (len(chunk) + cols - 1) // cols
        out = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols * 216, rows * 384); ctx = cairo.Context(out)
        for i, f in enumerate(chunk):
            img = cairo.ImageSurface.create_from_png(os.path.join('qa_frames', f))
            x, y = (i % cols) * 216, (i // cols) * 384
            ctx.set_source_surface(img, x, y); ctx.paint()
            ctx.set_source_rgba(0, 0, 0, 0.6); ctx.rectangle(x, y, 64, 22); ctx.fill()
            ctx.set_source_rgb(1, 1, 0); ctx.set_font_size(16); ctx.move_to(x + 5, y + 16); ctx.show_text(f'{(n + i) * 0.5:.1f}s')
        p = f'qa_sheet_{n // per + 1}.png'; out.write_to_png(p); print('sheet', p)
    print('RESULT', 'FAIL' if fails else 'PASS (now look at every qa_sheet_*.png before uploading)')
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'final.mp4'))
