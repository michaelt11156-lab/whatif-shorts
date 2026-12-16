"""Audio toolkit for What If Shorts: narrator voice, music bed, sound-effect cues and the approved final mix.

Usage (from an episode folder):
    from audio import narrate, music, SfxTrack, final_mix
    meta = narrate(LINES)                       # writes vo0.wav.. + meta.json; returns meta
    music(total_seconds, 'music.wav')           # original plucked bed, no pops
    sfx = SfxTrack(total_seconds); sfx.cue('whoosh', 2.6); sfx.save('sfx.wav')
    final_mix('video.mp4', meta, offsets, total_seconds, 'music.wav', 'sfx.wav', 'out.mp4')

Shout words (a sentence that is ONLY an all-caps word ending in "!", e.g. "WHOOSH!") are NOT spoken:
narrate() leaves a 0.6 s gap there so the caption can pop and a sound effect plays instead.
"""
import os, re, json, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
VOICE_FX = ("highpass=f=70,equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=2600:t=q:w=1.4:g=1.5,highshelf=f=9000:g=-1.5,"
            "deesser=i=0.35,acompressor=threshold=-22dB:ratio=2:attack=12:release=180:makeup=2,aecho=0.9:0.7:18:0.04,"
            "aresample=44100,loudnorm=I=-16:TP=-1.5")
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SHOUT = re.compile(r"^[A-Z][A-Z\-']*!+$")

def _ensure_model(d):
    os.makedirs(d, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(d, f)
        if not os.path.exists(p):
            subprocess.run(["curl", "-sL", "-o", p, MODEL_URL + f], check=True)
    return os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")

def narrate(lines, outdir=".", model_dir=os.path.expanduser("~/kokoro"), speed=1.0):
    """Approved voice: 50% am_michael + 25% am_adam + 25% am_fenrir, en-us, sentence-by-sentence."""
    import soundfile as sf
    from kokoro_onnx import Kokoro
    m, v = _ensure_model(model_dir)
    k = Kokoro(m, v); g = k.get_voice_style
    st = g("am_michael") * 0.5 + g("am_adam") * 0.25 + g("am_fenrir") * 0.25
    meta = []
    for i, line in enumerate(lines):
        parts = [p for p in re.split(r'(?<=[.?!])\s+(?=[A-Z])', line.strip()) if p]
        out, t, sents = [], 0.0, []
        for j, p in enumerate(parts):
            if SHOUT.match(p):
                sr = 24000; s = np.zeros(int(0.6 * sr)); shout = True  # match Kokoro rate
            else:
                s, sr = k.create(p, voice=st, speed=speed, lang="en-us"); shout = False
                nz = np.where(np.abs(s) > 0.01)[0]; s = s[max(0, nz[0] - 220): nz[-1] + 1500]
            sents.append({"text": p, "start": round(t, 3), "end": round(t + len(s) / sr, 3), "shout": shout})
            out.append(s); t += len(s) / sr
            if j < len(parts) - 1:
                gap = 0.38 if p.endswith('?') else 0.25
                out.append(np.zeros(int(sr * gap))); t += gap
        audio = np.concatenate(out)
        raw = os.path.join(outdir, f"raw{i}.wav"); sf.write(raw, audio, sr)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", VOICE_FX, "-ar", "44100", "-ac", "1",
                        os.path.join(outdir, f"vo{i}.wav")], check=True)
        meta.append({"dur": round(len(audio) / sr, 2), "sents": sents})
    json.dump(meta, open(os.path.join(outdir, "meta.json"), "w"), indent=1)
    return meta

def word_times(meta, lead=0.25):
    """[(scene_index, scene_time, word, is_shout)] spread by letter count inside each sentence."""
    out = []
    for si, m in enumerate(meta):
        for s in m['sents']:
            words = s['text'].split(); letters = [max(2, len(w.strip('.,!?'))) + 1 for w in words]
            tot = sum(letters); acc = 0
            for w, L in zip(words, letters):
                out.append((si, s['start'] + (s['end'] - s['start']) * acc / tot + lead, w, s.get('shout', False))); acc += L
    return out

def _write(path, x, peak=None):
    if peak: x = x / (np.max(np.abs(x)) + 1e-9) * peak
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def music(total, path='music.wav', seed=0):
    """Original upbeat plucked bed, ~104 bpm, C-G-Am-F, bass, shaker, light melody from bar 3, 1.5 s fade-out."""
    rng = np.random.default_rng(seed)
    n = int(SR * total); mix = np.zeros(n); beat = 60 / 104
    def note(f): return 440 * 2 ** ((f - 69) / 12)
    def pluck(t0, midi, length=0.6, vol=0.18, bright=3):
        i0 = int(t0 * SR); m = int(length * SR)
        if i0 >= n: return
        m = min(m, n - i0); t = np.arange(m) / SR; f = note(midi)
        sig = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.6 for k in range(1, bright + 1))
        mix[i0:i0 + m] += vol * sig * np.exp(-t * 7) * np.minimum(1, t * 400)
    chords = [[60, 64, 67, 72], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]]
    bass = [36, 43, 45, 41]
    melody = [72, 74, 76, 79, 76, 74, 72, 74, 71, 72, 74, 76, 69, 72, 71, 69]
    t = 0.0; bar = 0
    while t < total - 1.0:
        ch = chords[bar % 4]
        for s in range(8): pluck(t + s * beat / 2, ch[[0, 2, 1, 3, 2, 1, 3, 2][s]], 0.5, 0.07)
        pluck(t, bass[bar % 4], 1.6, 0.22, 2); pluck(t + 2 * beat, bass[bar % 4], 1.2, 0.18, 2)
        if bar >= 2:
            for s in range(4): pluck(t + s * beat, melody[(bar * 4 + s) % 16], 0.45, 0.06, 4)
        for s in range(8):
            i0 = int((t + s * beat / 2) * SR); m = int(0.05 * SR)
            if i0 + m < n: mix[i0:i0 + m] += 0.02 * rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 80)
        t += 4 * beat; bar += 1
    fo = int(1.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
    _write(path, mix, peak=0.7)

class SfxTrack:
    """Place sound effects from toolkit/sfx/*.wav on a timeline.
    Available: whoosh, whoosh_short, pop, zip, ding, school_bell, impact, scratch, thud, tick, munch, sparkle, crowd, boing
    (plus any real recorded effects the user adds to toolkit/sfx/)."""
    def __init__(self, total):
        self.N = int(total * SR); self.buf = np.zeros(self.N); self.total = total
    def load(self, name):
        import soundfile as sf
        x, sr = sf.read(os.path.join(HERE, 'sfx', name + '.wav'))
        if x.ndim > 1: x = x.mean(axis=1)
        if sr != SR:
            idx = np.linspace(0, len(x) - 1, int(len(x) * SR / sr)); x = np.interp(idx, np.arange(len(x)), x)
        return x
    def cue(self, name, t, vol=0.5):
        x = self.load(name) * vol; s = int(max(0, t) * SR); e = min(self.N, s + len(x))
        if e > s: self.buf[s:e] += x[:e - s]
    def save(self, path='sfx.wav'): _write(path, self.buf)

def final_mix(video, meta, offsets, total, music_wav, sfx_wav, out, lead=0.25):
    """Approved levels: voice -2 dB, music (x0.32, ducked under voice) -3 dB, SFX -4 dB, then +2.8 dB and limiter."""
    import soundfile as sf
    N = int(total * SR); voice = np.zeros(N)
    for i in range(len(meta)):
        v, _ = sf.read(f'vo{i}.wav'); s = int((offsets[i] + lead) * SR); voice[s:s + len(v)] += v[:max(0, N - s)]
    _write('voice_track.wav', voice)
    fc = ("[0:a]asplit[v1][v2];[1:a]volume=0.32[m];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];"
          "[v1]volume=-2dB[v];[md]volume=-3dB[mm];[2:a]volume=-4dB[s];"
          f"[v][mm][s]amix=inputs=3:normalize=0:duration=longest,volume=2.8dB,alimiter=limit=0.84:level=false,atrim=0:{total}[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "voice_track.wav", "-i", music_wav, "-i", sfx_wav,
                    "-filter_complex", fc, "-map", "[a]", "-ar", "44100", "mix.wav"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", "mix.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
