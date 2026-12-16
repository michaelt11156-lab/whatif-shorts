"""Original synthesized sound effects (numpy/scipy). Writes sfx/*.wav at 44.1 kHz mono."""
import numpy as np, os, wave
from scipy import signal

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sfx')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def save(name, x, peak=0.9):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    pcm = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def t_(d): return np.arange(int(d * SR)) / SR
def env_ad(n, a, d_curve=4.0):
    na = max(1, int(a * SR)); e = np.ones(n)
    e[:na] = np.linspace(0, 1, na); e[na:] = np.exp(-d_curve * np.linspace(0, 1, n - na))
    return e

def swept_band(noise, f_start, f_end, q=2.5, block=256):
    """Time-varying band-pass by processing blocks with a moving centre frequency."""
    out = np.zeros_like(noise); zi = None; n = len(noise)
    for i in range(0, n, block):
        f = f_start * (f_end / f_start) ** (i / n)
        bw = f / q
        lo, hi = max(30, f - bw / 2), min(SR / 2 - 100, f + bw / 2)
        b, a = signal.butter(2, [lo / (SR / 2), hi / (SR / 2)], btype='band')
        if zi is None or len(zi) != max(len(a), len(b)) - 1: zi = signal.lfilter_zi(b, a) * 0
        out[i:i + block], zi = signal.lfilter(b, a, noise[i:i + block], zi=zi)
    return out

# 1. WHOOSH: swelling, sweeping filtered noise with a doppler-like rise then fall
def whoosh(d=0.75):
    n = int(d * SR); x = rng.normal(size=n)
    up = swept_band(x[:n // 2], 300, 2600); down = swept_band(x[n // 2:], 2600, 500)
    y = np.concatenate([up, down])
    env = np.sin(np.linspace(0, np.pi, n)) ** 1.6
    air = signal.lfilter(*signal.butter(2, 6000 / (SR / 2), 'high'), x) * 0.08 * env
    return y * env + air
save('whoosh', whoosh())
save('whoosh_short', whoosh(0.45))

# 2. POP: short pitched bubble pop
def pop():
    t = t_(0.12); f = 900 * np.exp(-t * 28) + 380
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38)
save('pop', pop())

# 3. ZIP: quick rising whistle-zip for flying letters
def zip_():
    t = t_(0.22); f = 600 + 4200 * (t / t[-1]) ** 1.5
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5
    nz = swept_band(rng.normal(size=len(t)), 1200, 6000) * 0.6
    return (tone + nz) * np.sin(np.linspace(0, np.pi, len(t)))
save('zip', zip_())

# 4. DING: bright bell (inharmonic partials)
def ding(f0=1320, d=1.2):
    t = t_(d); y = np.zeros_like(t)
    for ratio, amp, dec in ((1, 1, 3.0), (2.76, 0.5, 5), (5.4, 0.25, 8), (8.9, 0.12, 12)):
        y += amp * np.sin(2 * np.pi * f0 * ratio * t) * np.exp(-dec * t)
    return y * np.minimum(1, t * 800)
save('ding', ding())

# 5. SCHOOL BELL: fast ringing electric bell
def school_bell(d=1.0):
    t = t_(d); y = np.zeros_like(t)
    for k in range(int(d * 22)):
        s = int(k / 22 * SR); seg = ding(2100, 0.25) * 0.6
        e = min(len(y), s + len(seg)); y[s:e] += seg[:e - s]
    return y * np.minimum(1, (d - t) * 10)
save('school_bell', school_bell())

# 6. IMPACT: dramatic low hit for the plot twist
def impact():
    t = t_(1.4); f = 120 * np.exp(-t * 3) + 40
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5)
    crack = signal.lfilter(*signal.butter(2, 3000 / (SR / 2), 'low'), rng.normal(size=len(t))) * np.exp(-t * 25) * 0.8
    return boom + crack
save('impact', impact())

# 7. RECORD SCRATCH-ish: comedic stop (pitched noise sweep down then up)
def scratch():
    n = int(0.42 * SR); x = rng.normal(size=n)
    a = swept_band(x[:n // 2], 3000, 400, q=4); b = swept_band(x[n // 2:], 600, 2500, q=4)
    return np.concatenate([a, b]) * np.sin(np.linspace(0, np.pi, n)) ** 0.7
save('scratch', scratch())

# 8. THUD: soft cardboard box drop
def thud():
    t = t_(0.18); body = np.sin(2 * np.pi * (180 * np.exp(-t * 20) + 70) * t) * np.exp(-t * 30)
    tap = signal.lfilter(*signal.butter(2, [800 / (SR / 2), 2500 / (SR / 2)], 'band'), rng.normal(size=len(t))) * np.exp(-t * 60) * 0.5
    return body + tap
save('thud', thud())

# 9. TICK: counter click
def tick():
    t = t_(0.03); return signal.lfilter(*signal.butter(2, 4000 / (SR / 2), 'high'), rng.normal(size=len(t))) * np.exp(-t * 300)
save('tick', tick())

# 10. MUNCH: crunchy bite
def munch():
    t = t_(0.16); x = rng.normal(size=len(t))
    g = (rng.random(len(t)) < 0.06).astype(float)  # grainy crackles
    y = signal.lfilter(*signal.butter(2, [900 / (SR / 2), 5000 / (SR / 2)], 'band'), x * (0.3 + g * 3))
    return y * np.exp(-t * 18)
save('munch', munch())

# 11. SPARKLE: twinkly rising chime arpeggio
def sparkle():
    y = np.zeros(int(1.0 * SR))
    for k, f in enumerate((1568, 2093, 2637, 3136, 4186)):
        s = int(k * 0.07 * SR); d = ding(f, 0.6) * (0.7 - k * 0.08)
        y[s:s + len(d)] += d[:len(y) - s]
    return y
save('sparkle', sparkle())

# 12. CROWD: town murmur bed
def crowd(d=3.0):
    t = t_(d); x = rng.normal(size=len(t))
    y = signal.lfilter(*signal.butter(2, [250 / (SR / 2), 1800 / (SR / 2)], 'band'), x)
    mod = 1 + 0.35 * np.sin(2 * np.pi * 3.1 * t) * np.sin(2 * np.pi * 0.7 * t)
    fade = np.minimum(1, np.minimum(t / 0.4, (d - t) / 0.6))
    return y * mod * fade
save('crowd', crowd(), peak=0.5)

# 13. BOING: cartoon spring for the shocked reaction
def boing():
    t = t_(0.6); f = 180 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4) + 200 * np.exp(-t * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
save('boing', boing())
print(sorted(os.listdir(OUT)))
