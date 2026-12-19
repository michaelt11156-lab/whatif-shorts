"""Reusable effects for What If Shorts episodes (import after town: `from fx import *`).

Power effects:  flyer, fly_glow, air_shadows, wind_lines, dust_puff, burst, ghost
Pop-ups/facts:  popup, counter, thermometer, hook_text (the on-screen hook for the first seconds)
Places/moods:   cloud_puff, high_sky, frost
Each one is plain cairo on top of town.py, so it keeps the approved blocky look.
"""
import math, random
import cairocffi as cairo
from town import W, H, rgb, character, caption_text, caption_block, sparkle, ground_shadow, wrap_words

def _clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def _prog(t, a, b): return _clamp((t - a) / (b - a))
def _ease(t): t = _clamp(t); return t * t * (3 - 2 * t)
def _back(t):
    t = _clamp(t); c1 = 2.2; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def _lerp(a, b, t): return a + (b - a) * t

# ------------------------------------------------ characters with powers
def flyer(cam, look, pos, t, yaw=0.0, mood='grin', fly=1.0, ph=0.0, alpha=1.0, wave=0.0, arms_up=0.0, bob=0.12, fly_arm=1):
    """A character entry for draw_chars, hovering/flying at pos=(x, y, height). Bobs gently.
    fly=1 full flying pose (lean, legs trail, one arm up); fly=0.3 casual hover; arms_up=1 for a cheer.
    fly_arm picks the raised arm (1 right, -1 left): in side views raise the one away from the camera.
    The returned pos carries the body's middle height, so depth sorting and near-fade work in the air."""
    x, y, z = pos; zz = z + bob * math.sin(t * 3.2 + ph)
    def fn(p):
        character(p, cam, look, (x, y, 0), yaw=yaw, lift=zz, phase=t * 6 + ph, mood=mood, fly=fly, wave=wave, arms_up=arms_up, fly_arm=fly_arm)
    return (alpha, fn, (x, y, zz + 1.0))

def ghost(entry, alpha):
    """Same character entry, see-through (invisibility fades, after-images, teleport in/out)."""
    return (alpha, entry[1], entry[2])

def fly_glow(ctx, cam, chars, a=0.5, col=(1.0, 0.95, 0.6), min_height=1.3):
    """Soft power glow under everyone in the air (pos z above min_height)."""
    for _, _, (x, y, z) in chars:
        if z < min_height: continue
        P = (x, y, z - 1.0); px, py = cam.proj(P); r = cam.scale_at(P) * 0.7
        g = cairo.RadialGradient(px, py, 0, px, py, r)
        g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
        ctx.set_source(g); ctx.arc(px, py, r, 0, 6.3); ctx.fill()

def air_shadows(ctx, cam, chars, night=False):
    """Ground shadows that shrink and fade the higher someone floats."""
    for _, _, (x, y, z) in chars:
        h = max(0.0, z - 1.0); s = 1 / (1 + 0.25 * h)
        ground_shadow(ctx, cam, x, y, 0.45 * s, 0.3 * s, (0.12 if night else 0.2) * s)

def wind_lines(ctx, cam, pts, t, diry=1, a=0.7, n=5):
    """Short parallel trail lines starting at each world point and running down (diry=1) or up (-1) the screen.
    Put the point at someone's feet (z) so the lines trail behind instead of crossing the body."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    rnd = random.Random(int(t * 15))
    for (x, y, z) in pts:
        px, py = cam.proj((x, y, z)); s = cam.scale_at((x, y, z))
        for k in range(n):
            ox = (k - (n - 1) / 2) * s * 0.14 + rnd.uniform(-0.04, 0.04) * s
            L = rnd.uniform(0.6, 1.6) * s; st = rnd.uniform(0.05, 0.25) * s
            ctx.set_source_rgba(1, 1, 1, 0.7 * a); ctx.set_line_width(max(2, s * 0.03))
            ctx.move_to(px + ox, py + diry * st); ctx.line_to(px + ox, py + diry * (st + L)); ctx.stroke()

def dust_puff(ctx, cam, x, y, t, t0=0.0, dur=0.8, col=(0.92, 0.88, 0.8)):
    """Ring of dust clouds bursting out along the ground at (x, y), from time t0 (take-offs, landings, stomps)."""
    k = _prog(t, t0, t0 + dur)
    if k <= 0 or k >= 1: return
    for i in range(9):
        ang = i / 9 * 2 * math.pi
        P = (x + math.cos(ang) * (0.3 + 1.4 * _ease(k)), y + math.sin(ang) * (0.3 + 1.0 * _ease(k)), 0.25)
        px, py = cam.proj(P); r = cam.scale_at(P) * (0.25 + 0.35 * k)
        ctx.set_source_rgba(*col, 0.8 * (1 - k)); ctx.arc(px, py, r, 0, 6.3); ctx.fill()

def burst(ctx, cx, cy, t, a=0.5, col=(1, 1, 1), rays=30, inner=320):
    """Comic-style ray burst behind a dramatic close-up (the plot twist)."""
    for i in range(rays):
        a0 = i / rays * 2 * math.pi + t * 0.3; a1 = a0 + math.pi / rays * 0.9
        ctx.move_to(cx + math.cos(a0) * inner, cy + math.sin(a0) * inner)
        ctx.line_to(cx + math.cos(a0) * 1500, cy + math.sin(a0) * 1500)
        ctx.line_to(cx + math.cos(a1) * 1500, cy + math.sin(a1) * 1500); ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.fill()

# ------------------------------------------------ on-screen facts
def popup(ctx, text, x, y, t, t0, size=96, max_w=900):
    """A fact or label that springs in at t0 (screen space, drawn last so nothing covers it).
    Long text wraps onto more lines instead of shrinking. Returns its height."""
    p = _back(_prog(t, t0, t0 + 0.25))
    if p <= 0.01: return 0
    return caption_block(ctx, text, x, y, size, max_w=max_w, pop=p, outline=max(4, size * 0.1))

def counter(ctx, t, t0, t1, v0, v1, fmt, x, y, size=130, step=None, sub=None):
    """A number counting from v0 to v1 between t0 and t1, e.g. fmt='{:,} FT' or '{}°F'.
    step snaps to round values so a 'tick' sound effect can follow each change.
    sub: optional function of the shown value giving a smaller second line that counts along with it, so a
    metric conversion always matches, e.g. sub=lambda v: f'[{round((v - 32) * 5 / 9)}°C]'."""
    if t < t0: return None
    v = _lerp(v0, v1, _ease(_prog(t, t0, t1)))
    v = round(v / step) * step if step else round(v)
    p = _back(_prog(t, t0, t0 + 0.25))
    caption_text(ctx, [fmt.format(v)], x, y, size, pop=p, outline=size * 0.09)
    if sub: caption_text(ctx, [sub(v)], x, y + size * 1.0, size * 0.55, pop=p, outline=size * 0.06)
    return v

def thermometer(ctx, x, y, level, h=360, scale=1.0):
    """Cartoon thermometer at screen (x, y) = bulb centre; level 0 (cold, blue) .. 1 (hot, red)."""
    ctx.save(); ctx.translate(x, y); ctx.scale(scale, scale)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.rectangle(-34, -h - 6, 68, h + 40); ctx.fill(); ctx.arc(0, 40, 62, 0, 6.3); ctx.fill()
    ctx.set_source_rgb(1, 1, 1); ctx.rectangle(-24, -h, 48, h + 40); ctx.fill(); ctx.arc(0, 40, 52, 0, 6.3); ctx.fill()
    col = (_lerp(0.3, 0.92, level), _lerp(0.6, 0.2, level), _lerp(1.0, 0.2, level))
    ctx.set_source_rgb(*col); ctx.arc(0, 40, 40, 0, 6.3); ctx.fill(); fh = (h - 20) * _clamp(level)
    ctx.rectangle(-13, 20 - fh, 26, fh + 20); ctx.fill()
    ctx.restore()

# ------------------------------------------------ places and moods
def cloud_puff(ctx, cx, cy, s, a=1.0, shade=(0.85, 0.9, 1)):
    for dx, dy, r in ((-70, 10, 48), (-20, -14, 62), (40, -4, 56), (90, 12, 40)):
        ctx.set_source_rgba(*shade, 0.9 * a); ctx.arc(cx + dx * s, cy + (dy + 10) * s, r * s, 0, 6.3); ctx.fill()
    for dx, dy, r in ((-70, 10, 48), (-20, -14, 62), (40, -4, 56), (90, 12, 40)):
        ctx.set_source_rgba(1, 1, 1, a); ctx.arc(cx + dx * s, cy + dy * s, r * s * 0.94, 0, 6.3); ctx.fill()

def high_sky(ctx, t, drift=0.0, dark=0.0):
    """Above-the-clouds backdrop: sky that darkens with dark (0..1, stars from 0.3) over a drifting cloud sea."""
    g = cairo.LinearGradient(0, 0, 0, H)
    top = tuple(_lerp(a, b, dark) for a, b in zip(rgb('#2F7FE0'), rgb('#0B1E52')))
    mid = tuple(_lerp(a, b, dark) for a, b in zip(rgb('#9FD2FF'), rgb('#3E6FC2')))
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(0.7, *mid); g.add_color_stop_rgb(1, 1, 1, 1)
    ctx.set_source(g); ctx.paint()
    if dark > 0.3:
        rnd = random.Random(4)
        for _ in range(40):
            ctx.set_source_rgba(1, 1, 1, (dark - 0.3) * rnd.uniform(0.4, 1)); ctx.arc(rnd.uniform(0, W), rnd.uniform(0, 700), rnd.uniform(1, 2.5), 0, 6.3); ctx.fill()
    rnd = random.Random(21)
    for row in range(4):
        y0 = 1350 + row * 150
        for k in range(7):
            x = (rnd.uniform(-150, W + 150) - drift * (60 + row * 40)) % (W + 400) - 200
            cloud_puff(ctx, x, y0 + rnd.uniform(-30, 30), 1.4 + row * 0.5)

def frost(ctx, k):
    """Icy vignette and frost sparkles around the frame edges, k 0..1."""
    if k <= 0: return
    g = cairo.RadialGradient(W / 2, H * 0.45, 300, W / 2, H * 0.45, 1150)
    g.add_color_stop_rgba(0, 0.8, 0.92, 1, 0); g.add_color_stop_rgba(1, 0.85, 0.95, 1, 0.75 * k)
    ctx.set_source(g); ctx.paint()
    rnd = random.Random(8)
    for _ in range(50):
        x, y = rnd.choice([(rnd.uniform(0, 150), rnd.uniform(0, H)), (rnd.uniform(W - 150, W), rnd.uniform(0, H)), (rnd.uniform(0, W), rnd.uniform(0, 140))])
        sparkle(ctx, x, y, rnd.uniform(10, 26) * k, 0.8 * k, color=(1, 1, 1))

def hook_text(ctx, text, t, dur=2.8, y=300, size=92, max_w=940):
    """The on-screen text hook: full size on the very FIRST frame (no pop-in, frame 0 is what the feed shows),
    a gentle pulse, gone by `dur`. 3-6 words that ADD to the narration (a stake or a number), e.g.
    'HIS LEGS WOULD SNAP' over 'What if everybody piloted a giant robot?'. Draw it last, above everything."""
    if t >= dur: return
    a = 1.0 - _prog(t, dur - 0.25, dur)
    lines = wrap_words(ctx, text.split(), size, max_w)
    pad = 26; lh = size * 1.12; bh = len(lines) * lh + pad
    ctx.set_source_rgba(0.98, 0.83, 0.15, 0.95 * a)
    ctx.rectangle(W / 2 - max_w / 2 - pad, y - size * 0.75, max_w + 2 * pad, bh); ctx.fill()
    s = 1.0 + 0.03 * math.sin(t * 9)
    for i, ln in enumerate(lines):
        caption_text(ctx, ln, W / 2, y + i * lh, size * s, alpha=a, outline=size * 0.1)

# ------------------------------------------------ versus episodes (fictional-character power scaling)
# The fighters are ORIGINAL corner stand-ins (red vs blue sparring gear). Never draw a real character's
# look (hair, outfit, colors, marks, weapons, signature poses): names live only in narration, captions and cards.
from town import Look
CORNER_A = Look('#B71C1C', '#E53935', '#2B2B2B', style='beanie', skin='#E8B48F', shoes='#1E1E1E')   # red corner
CORNER_B = Look('#0D47A1', '#1E88E5', '#2B2B2B', style='beanie', skin='#C68B5E', shoes='#1E1E1E')   # blue corner

def _panel(ctx, x, y, w, h, r=28, col=(0.08, 0.09, 0.14), a=0.88):
    ctx.new_sub_path(); ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.fill()

def vs_title(ctx, name_a, name_b, t, t0=0.0, y=300):
    """'NAME A  VS  NAME B' slam-in banner (red left, blue right). Works as the frame-0 hook too (t0=0 shows it fully at once)."""
    p = 1.0 if t0 <= 0 else _back(_prog(t, t0, t0 + 0.25))
    if p <= 0.01: return
    for col, x0 in (((0.85, 0.15, 0.15), 0), ((0.12, 0.45, 0.9), W / 2)):
        ctx.set_source_rgba(*col, 0.92); ctx.move_to(x0, y - 90); ctx.line_to(x0 + W / 2 + 30, y - 90); ctx.line_to(x0 + W / 2 - 30, y + 90); ctx.line_to(x0 - 60, y + 90); ctx.close_path(); ctx.fill()
    caption_block(ctx, name_a, W * 0.22, y - (30 if len(name_a) > 9 else 0), 60, max_w=380, pop=p, outline=7)
    caption_block(ctx, name_b, W * 0.78, y - (30 if len(name_b) > 9 else 0), 60, max_w=380, pop=p, outline=7)
    caption_text(ctx, ['VS'], W / 2, y, 120 * p, pop=1.0, outline=12)

def tale_of_tape(ctx, t, t0, name_a, name_b, rows, y=230, row_h=118):
    """Stat card. rows: [(label, value_a, value_b, edge)] with edge 'a', 'b' or '=' (who wins that stat, per the research).
    Rows reveal one by one (0.35 s apart) so a 'tick' can follow each. Values are short strings like 'MOUNTAIN+' or 'MACH 5'."""
    k = _prog(t, t0, t0 + 0.2)
    if k <= 0: return
    h = 150 + row_h * len(rows); _panel(ctx, 50, y - 70, W - 100, h, a=0.88 * k)
    caption_text(ctx, [name_a], W * 0.3, y, 54, outline=6, red=None); caption_text(ctx, [name_b], W * 0.7, y, 54, outline=6)
    for i, (lab, va, vb, edge) in enumerate(rows):
        p = _back(_prog(t, t0 + 0.3 + 0.35 * i, t0 + 0.55 + 0.35 * i))
        if p <= 0.01: continue
        yy = y + 120 + i * row_h
        caption_text(ctx, [lab], W / 2, yy - 34, 38, pop=p, outline=4)
        for v, xx, side in ((va, W * 0.27, 'a'), (vb, W * 0.73, 'b')):
            win = edge == side
            if win:
                ctx.set_source_rgba(0.98, 0.83, 0.15, 0.9 * p); ctx.rectangle(xx - 190, yy - 4, 380, 66); ctx.fill()
            caption_text(ctx, [v], xx, yy + 30, 50, pop=p, outline=5)

def power_ladder(ctx, t, t0, tiers, ia, ib, name_a, name_b, x=W / 2, y_top=330, y_bot=1500):
    """Vertical power-scale ladder. tiers: bottom->top labels (e.g. ['BUILDING', 'CITY', 'MOUNTAIN', 'CONTINENT', 'PLANET']).
    ia/ib: index (float ok, e.g. 2.5 = between) where each fighter's best canon feat lands. Markers climb into place."""
    k = _prog(t, t0, t0 + 0.2)
    if k <= 0: return
    n = len(tiers); step = (y_bot - y_top) / max(1, n - 1)
    _panel(ctx, x - 190, y_top - 70, 380, y_bot - y_top + 140, a=0.85 * k)
    for i, lab in enumerate(tiers):
        yy = y_bot - i * step
        ctx.set_source_rgba(1, 1, 1, 0.35 * k); ctx.rectangle(x - 150, yy - 2, 300, 4); ctx.fill()
        caption_text(ctx, [lab], x, yy - 26, 44, alpha=k, outline=5)
    for idx, nm, col, side in ((ia, name_a, (0.9, 0.2, 0.2), -1), (ib, name_b, (0.15, 0.5, 0.95), 1)):
        c = _ease(_prog(t, t0 + 0.3, t0 + 1.6)); yy = y_bot - idx * step * c
        mx = x + side * 300
        ctx.set_source_rgba(*col, 1); ctx.move_to(x + side * 170, yy); ctx.line_to(x + side * 215, yy - 34); ctx.line_to(x + side * 215, yy + 34); ctx.close_path(); ctx.fill()
        caption_block(ctx, nm, mx, yy - 10, 44, max_w=230, outline=5)

def health_bars(ctx, name_a, name_b, ha, hb, y=170):
    """Fighting-game style bars (ha/hb 0..1) to show the fight swinging as the feats are compared."""
    for side, nm, h, col in ((-1, name_a, ha, (0.9, 0.2, 0.2)), (1, name_b, hb, (0.15, 0.5, 0.95))):
        x0 = W / 2 + side * 40; w = 420
        ctx.set_source_rgba(0, 0, 0, 0.7); ctx.rectangle(x0 if side > 0 else x0 - w, y, w, 46); ctx.fill()
        ctx.set_source_rgba(*col, 1); ww = w * _clamp(h); ctx.rectangle(x0 if side > 0 else x0 - ww, y + 6, ww, 34); ctx.fill()
        caption_text(ctx, [nm], x0 + side * w / 2, y + 90, 40, outline=5)
