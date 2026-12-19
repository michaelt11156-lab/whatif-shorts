"""Preview: In this town, everybody has super speed (blocky 3D town style)."""
import math, json, os, sys, subprocess, random
import cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town as TW
from town import *
from fx import *

OUT = os.path.dirname(os.path.abspath(__file__))
FPS = 30
META = json.load(open(os.path.join(OUT, 'meta.json')))
LEAD = 0.25
DUR = [round(m['dur'] + LEAD + 0.5, 2) for m in META]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def back(t):
    t = clamp(t); c1 = 2.2; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def lerp(a, b, t): return a + (b - a) * t

SKINS = ['#F2C29B', '#C68B5E', '#8D5B3E', '#F5D0B5', '#A86F4C', '#E8B48F']
LOOKS = [
    HERO,
    Look('#2B2B2B', '#F28DB2', '#3E64B8', style='bun', skin='#C68B5E'),
    Look('#E07A3A', '#3CC2A0', '#5B5F6B', style='swoop', skin='#F5D0B5'),
    Look('#1E1E1E', '#E53935', '#F5F5F5', style='spiky', skin='#8D5B3E'),
    Look('#7B4A2A', '#8BC34A', '#6D4C41', style='beanie', skin='#E8B48F'),
    Look('#F2D16B', '#5C9DFF', '#2E3B55', style='swoop', skin='#F2C29B'),
    Look('#3B2A20', '#FFB74D', '#455A64', style='cap', skin='#A86F4C'),
    Look('#C0C0C0', '#E1A1C6', '#7E6A8F', style='bun', skin='#F5D0B5'),
]
BAKER = Look('#3B2A20', '#FFFFFF', '#F5F5F5', style='chef', skin='#E8B48F')

# ------------------------------------------------ captions: one word at a time
SHOUT = {'whoosh!'}
def build_words():
    out = []
    for si, m in enumerate(META):
        for s in m['sents']:
            words = s['text'].split()
            letters = [max(2, len(w.strip('.,!?'))) + 1 for w in words]
            tot = sum(letters); acc = 0
            for w, L in zip(words, letters):
                out.append((si, s['start'] + (s['end'] - s['start']) * acc / tot + LEAD, w)); acc += L
    return out
WORDS = build_words()

def caption(ctx, si, t):
    cur = [w for w in WORDS if w[0] == si and w[1] <= t]
    if not cur: return
    st, w = cur[-1][1], cur[-1][2]
    shout = w.lower() in SHOUT
    caption_text(ctx, [w], W / 2, 1110, 130 if shout else 68, pop=back(prog(t, st, st + (0.2 if shout else 0.12))), outline=12 if shout else 8)

def sent_bounds(si):
    return [(s['start'] + LEAD, s['end'] + LEAD) for s in META[si]['sents']]

# ------------------------------------------------ world pieces
def sky(ctx, cam, top='#2F7FE0', bot='#9FD2FF', clouds=True, night=False, sunset=False):
    hz = cam.proj((0, cam.y + 500, 0))[1]
    g = cairo.LinearGradient(0, 0, 0, max(1, hz))
    if night: g.add_color_stop_rgb(0, *rgb('#0E1433')); g.add_color_stop_rgb(1, *rgb('#2A2E6A'))
    elif sunset: g.add_color_stop_rgb(0, *rgb('#5B6FD6')); g.add_color_stop_rgb(0.6, *rgb('#F59AAE')); g.add_color_stop_rgb(1, *rgb('#FFC98B'))
    else: g.add_color_stop_rgb(0, *rgb(top)); g.add_color_stop_rgb(1, *rgb(bot))
    ctx.set_source(g); ctx.rectangle(0, 0, W, H); ctx.fill()
    if night:
        rnd = random.Random(3)
        for _ in range(60):
            ctx.set_source_rgba(1, 1, 1, rnd.uniform(0.3, 0.9)); ctx.arc(rnd.uniform(0, W), rnd.uniform(0, hz * 0.9), rnd.uniform(1, 2.6), 0, 6.3); ctx.fill()
        ctx.set_source_rgb(1, 1, 0.95); ctx.arc(W * 0.72, hz * 0.25, 26, 0, 6.3); ctx.fill()
    elif clouds:
        rnd = random.Random(11)
        for k in range(5):
            cx = (rnd.uniform(-100, W + 100) + 6 * k) ; cy = rnd.uniform(hz * 0.1, hz * 0.7); s = rnd.uniform(0.7, 1.4)
            for dx, dy, r in ((-70, 10, 48), (-20, -14, 62), (40, -4, 56), (90, 12, 40)):
                ctx.set_source_rgba(0.85, 0.9, 1, 0.9); ctx.arc(cx + dx * s, cy + (dy + 10) * s, r * s, 0, 6.3); ctx.fill()
            for dx, dy, r in ((-70, 10, 48), (-20, -14, 62), (40, -4, 56), (90, 12, 40)):
                ctx.set_source_rgb(1, 1, 1); ctx.arc(cx + dx * s, cy + dy * s, r * s * 0.94, 0, 6.3); ctx.fill()
    return hz

def hills_and_skyline(ctx, cam, hz, night=False):
    rnd = random.Random(5)
    # skyline: pastel towers drawn in screen space just above horizon
    cols = ['#F7B5C4', '#A7D8F0', '#FFE09A', '#C9B6F2', '#9FE3C8', '#F9C79B']
    x = -40
    while x < W + 40:
        w = rnd.uniform(40, 90); h = rnd.uniform(80, 260)
        c = rgb(rnd.choice(cols)); c = tuple(v * (0.45 if night else 1) for v in c)
        ctx.set_source_rgb(*c); ctx.rectangle(x, hz - h - 30, w, h + 40); ctx.fill()
        for yy in range(int(hz - h - 20), int(hz), 16):
            ctx.set_source_rgba(1, 1, 0.6 if night else 1, 0.5 if night else 0.35); ctx.rectangle(x + 6, yy, w - 12, 6); ctx.fill()
        x += w + rnd.uniform(4, 20)
    for k, (cx, r, col) in enumerate(((W * 0.2, 520, '#6FBF5B'), (W * 0.85, 600, '#5FAE4E'), (W * 0.5, 420, '#7FCC63'))):
        c = rgb(col); c = tuple(v * (0.4 if night else 1) for v in c)
        ctx.save(); ctx.translate(cx, hz + 40); ctx.scale(1, 0.22); ctx.arc(0, 0, r, math.pi, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(*c); ctx.fill()

def ground(ctx, cam, hz, night=False):
    c1, c2 = (rgb('#7BC86A'), rgb('#5DAF52'))
    if night: c1, c2 = tuple(v * 0.35 for v in c1), tuple(v * 0.35 for v in c2)
    g = cairo.LinearGradient(0, hz, 0, H); g.add_color_stop_rgb(0, *c1); g.add_color_stop_rgb(1, *c2)
    ctx.set_source(g); ctx.rectangle(0, hz, W, H - hz); ctx.fill()

def road(polys, cam, y0=-12, y1=90, night=False):
    flat(polys, [(-3.4, y0, 0), (3.4, y0, 0), (3.4, y1, 0), (-3.4, y1, 0)], '#3A3D44')
    for side in (-1, 1):
        box(polys, cam, (1.8, y1 - y0, 0.12), T((side * 4.3, (y0 + y1) / 2, 0)), '#C9CCD2')
        box(polys, cam, (0.2, y1 - y0, 0.16), T((side * 3.4, (y0 + y1) / 2, 0)), '#E6E7EA')
    y = y0
    while y < y1:
        flat(polys, [(-0.12, y, 0.01), (0.12, y, 0.01), (0.12, y + 1.6, 0.01), (-0.12, y + 1.6, 0.01)], '#FFFFFF')
        y += 3.6

def gable_house(polys, cam, x, y, w, d, h, color, roof='#5E6470', yaw=0.0, lit=False):
    xf = T((x, y, 0), yaw)
    box(polys, cam, (w, d, h), xf, color)
    rh = 1.6; o = 0.3
    P = lambda a, b, c: xf((a, b, c))
    flat(polys, [P(-w / 2 - o, -d / 2 - o, h), P(w / 2 + o, -d / 2 - o, h), P(w / 2 + o, 0, h + rh), P(-w / 2 - o, 0, h + rh)], roof)
    flat(polys, [P(w / 2 + o, d / 2 + o, h), P(-w / 2 - o, d / 2 + o, h), P(-w / 2 - o, 0, h + rh), P(w / 2 + o, 0, h + rh)], roof)
    for sx in (-1, 1):
        flat(polys, [P(sx * w / 2, -d / 2, h), P(sx * w / 2, d / 2, h), P(sx * w / 2, 0, h + rh)], color)
    # front details
    fy = -d / 2 - 0.05
    win = '#FFE58A' if lit else '#9ED1F0'
    box(polys, cam, (1.0, 0.1, 1.9), lambda p: xf(add(p, (-w * 0.22, fy, 0))), '#B5533C')
    for wx, wz in ((w * 0.2, 0.9), (w * 0.2, 2.6), (-w * 0.22, 2.6)):
        box(polys, cam, (1.1, 0.1, 1.0), lambda p, wx=wx, wz=wz: xf(add(p, (wx, fy, wz))), '#FFFFFF')
        box(polys, cam, (0.85, 0.12, 0.78), lambda p, wx=wx, wz=wz: xf(add(p, (wx, fy - 0.02, wz + 0.11))), win)
    box(polys, cam, (2.0, 1.0, 0.18), lambda p: xf(add(p, (-w * 0.22, fy - 0.5, 0))), '#E9E2D5')

def tree(polys, cam, x, y, s=1.0):
    box(polys, cam, (0.3 * s, 0.3 * s, 1.2 * s), T((x, y, 0)), '#8B5A3C')
    box(polys, cam, (1.6 * s, 1.6 * s, 1.4 * s), T((x, y, 1.0 * s), 0.785), '#4FAF4A')
    box(polys, cam, (1.1 * s, 1.1 * s, 0.9 * s), T((x, y, 2.3 * s), 0.3), '#62C25A')

STREET_HOUSES = [(-7.5, 3, '#F4A7B9', '#5E6470'), (-7.5, 11, '#9CCBEB', '#8E4A3A'), (-7.5, 19, '#F3E3C3', '#4F7A5A'),
                 (-7.5, 27, '#C8664E', '#5E6470'), (7.5, 6, '#F3E3C3', '#8E4A3A'), (7.5, 14, '#C8664E', '#4F7A5A'),
                 (7.5, 22, '#F4A7B9', '#5E6470'), (7.5, 30, '#9CCBEB', '#8E4A3A')]
def street(polys, cam, night=False):
    road(polys, cam, night=night)
    for (x, y, c, r) in STREET_HOUSES:
        gable_house(polys, cam, x, y, 5.0, 4.0, 4.2, c, r, yaw=(-math.pi / 2 if x < 0 else math.pi / 2), lit=night)
    for k, y in enumerate((0, 8, 16, 24, 32)):
        tree(polys, cam, -5.0, y + 1.5, 0.9); tree(polys, cam, 5.0, y + 5.5, 0.9)

def street_lamp(polys, cam, x, y):
    box(polys, cam, (0.14, 0.14, 3.0), T((x, y, 0)), '#3D4250')
    box(polys, cam, (0.6, 0.2, 0.1), T((x - 0.25 * (1 if x > 0 else -1), y, 3.0)), '#3D4250')

def lamp_glow(ctx, cam, x, y):
    px, py = cam.proj((x - 0.5 * (1 if x > 0 else -1), y, 2.95))
    r = cam.scale_at((x, y, 3)) * 1.6
    g = cairo.RadialGradient(px, py, 0, px, py, r); g.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.55); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    ctx.set_source(g); ctx.arc(px, py, r, 0, 6.3); ctx.fill()

def crowd_chars(cam, t, n=12, speed=3.0, y_far=16, y_near=-1.0, seed=2, trail=False, mood='determined', hero_front=True):
    rnd = random.Random(seed); out = []
    for i in range(n):
        lane = rnd.uniform(-2.6, 2.6); off = rnd.uniform(0, y_far - y_near)
        y = y_far - ((off + t * speed) % (y_far - y_near))
        look = LOOKS[1 + i % (len(LOOKS) - 1)]
        out.append((lane, y, look, rnd.uniform(0, 6)))
    if hero_front: out.append((0.2, lerp(3.0, 1.2, clamp(t / 3)), HERO, 0))
    chars = []
    for (x, y, lk, ph) in out:
        def fn(p, x=x, y=y, lk=lk, ph=ph): character(p, cam, lk, (x, y, 0), yaw=0, phase=t * 12 + ph, walk=1, mood=mood)
        chars.append((1.0, fn, (x, y, 0)))
    return chars

def draw_chars(ctx, cam, chars, near=1.4, full=2.4):
    """Draw (alpha, fn, pos) entries back to front. Anyone closer than `near` m to the camera is skipped and
    fades in up to `full` m, so crowds rushing at the lens never fill the frame with a giant clipped body."""
    for alpha, fn, pos in sorted(chars, key=lambda c: -cam.depth(c[2])):
        alpha = alpha * near_alpha(cam, pos, near, full)
        if alpha <= 0.01: continue
        cp = []; fn(cp)
        if alpha >= 0.999: draw_polys(ctx, cam, cp)
        else:
            ctx.push_group(); draw_polys(ctx, cam, cp); ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

def char_shadows(ctx, cam, chars, night=False):
    for _, _, (x, y, z) in chars: ground_shadow(ctx, cam, x, y, 0.45, 0.3, 0.12 if night else 0.22)

def speed_streaks(ctx, cam, pts, t, dirx=-1, diry=-0.15, a=1.0):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    rnd = random.Random(int(t * 15))
    for (x, y, z) in pts:
        px, py = cam.proj((x, y, z)); s = cam.scale_at((x, y, z))
        for k in range(6):
            oy = rnd.uniform(-0.9, 0.9) * s * 0.6
            L = rnd.uniform(1.5, 3.5) * s * 0.5
            ctx.set_source_rgba(1, 1, 1, 0.75 * a); ctx.set_line_width(rnd.uniform(4, 10))
            ctx.move_to(px - dirx * s * 0.35, py + oy); ctx.line_to(px - dirx * s * 0.35 + dirx * L, py + oy + diry * L); ctx.stroke()

def sign_text(ctx, cam, P, text, size_m, color='#FFFFFF', outline='#2B2B2B', plate=False):
    """Text on a sign at world point P. Call it AFTER draw_chars so passers-by never hide it;
    plate=True adds a dark rounded backing so it reads over people, sky or busy walls."""
    x, y = cam.proj(P); sz = cam.scale_at(P) * size_m
    if plate:
        ctx.save(); ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(sz)
        tw = min(960, ctx.text_extents(text)[4]); ctx.restore()
        pw, ph, r = tw + sz * 0.8, sz * 1.35, sz * 0.3; x0, y0 = x - pw / 2, y - ph / 2 + sz * 0.05
        ctx.new_sub_path(); ctx.arc(x0 + pw - r, y0 + r, r, -math.pi / 2, 0); ctx.arc(x0 + pw - r, y0 + ph - r, r, 0, math.pi / 2)
        ctx.arc(x0 + r, y0 + ph - r, r, math.pi / 2, math.pi); ctx.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi); ctx.close_path()
        ctx.set_source_rgba(0.1, 0.1, 0.14, 0.72); ctx.fill()
    caption_text(ctx, text.split(), x, y, sz, outline=max(2, sz * 0.08))

# ------------------------------------------------ shots
def shot_street_wide(ctx, t):
    cam = Cam(0.0, lerp(-9, -7.5, t / 3), lerp(6.5, 6.0, t / 3), 16, f=1100, hy=0.42)
    hz = sky(ctx, cam); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    chars = crowd_chars(cam, t * 0.4, n=16, speed=1.4, y_far=22, y_near=2, hero_front=False, mood='happy')
    char_shadows(ctx, cam, chars)
    polys = []; street(polys, cam); draw_polys(ctx, cam, polys); draw_chars(ctx, cam, chars)

def shot_crowd_rush(ctx, t):
    cam = Cam(0.0, lerp(-3.4, -3.0, t), 1.2, -2, f=1050, hy=0.46)
    hz = sky(ctx, cam); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    chars = crowd_chars(cam, t, n=14, speed=9.0, y_far=20, y_near=-2.5, seed=4, hero_front=False)
    char_shadows(ctx, cam, chars)
    polys = []; street(polys, cam); draw_polys(ctx, cam, polys); draw_chars(ctx, cam, chars)
    speed_streaks(ctx, cam, [(x, y, 1.0) for _, _, (x, y, z) in chars if y > 0], t, dirx=0, diry=-1, a=0.8)

def shot_mail(ctx, t):
    cam = Cam(-0.5, lerp(-5.2, -4.6, t / 2.5), 2.0, 6, f=1100, hy=0.45)
    hz = sky(ctx, cam); ground(ctx, cam, hz)
    polys = []
    gable_house(polys, cam, 0.5, 4.0, 7.0, 4.0, 4.2, '#9CCBEB', '#8E4A3A')
    box(polys, cam, (0.14, 0.14, 1.1), T((-2.2, 0.6, 0)), '#6D4C41')
    box(polys, cam, (0.5, 0.8, 0.45), T((-2.2, 0.6, 1.1)), '#D84343')
    tree(polys, cam, 4.2, 1.5, 1.0)
    draw_polys(ctx, cam, polys)
    chars = [(1.0, lambda p: character(p, cam, LOOKS[2], (0.4, 0.4, 0), yaw=-0.5, mood='shock' if t > 0.6 else 'happy'), (0.4, 0.4, 0))]
    char_shadows(ctx, cam, chars); draw_chars(ctx, cam, chars)
    # letters zipping in
    for k in range(4):
        tt = prog(t, 0.2 + k * 0.12, 0.5 + k * 0.12)
        if tt <= 0: continue
        P = (lerp(-8, -2.2, ease(tt)), 0.6 - 0.05 * k, 1.75 + 0.12 * k)
        x, y = cam.proj(P); s = cam.scale_at(P) * 0.35
        ctx.save(); ctx.translate(x, y); ctx.rotate(-0.2 + 0.1 * k)
        ctx.set_source_rgb(1, 1, 1); ctx.rectangle(-s, -s * 0.6, 2 * s, 1.2 * s); ctx.fill()
        ctx.set_source_rgb(0.85, 0.3, 0.3); ctx.set_line_width(3); ctx.move_to(-s, -s * 0.6); ctx.line_to(0, 0); ctx.line_to(s, -s * 0.6); ctx.stroke()
        ctx.restore()
        if tt < 1: speed_streaks(ctx, cam, [P], t + k, dirx=-1, diry=0, a=0.7)

def shot_bakery(ctx, t):
    cam = Cam(0, lerp(-4.6, -4.0, t / 2.5), 1.9, 3, f=1050, hy=0.42)
    ctx.set_source_rgb(*rgb('#F6E7C8')); ctx.paint()
    polys = []
    flat(polys, [(-6, 3.5, 0), (6, 3.5, 0), (6, 3.5, 5), (-6, 3.5, 5)], '#F6E3BD')
    for i in range(-6, 6):
        for j in range(-4, 4):
            c = '#F3D9A6' if (i + j) % 2 else '#FBEFD6'
            flat(polys, [(i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0)], c)
    box(polys, cam, (1.8, 0.9, 1.6), T((1.8, 3.0, 0)), '#8E949C')
    box(polys, cam, (1.2, 0.1, 0.6), T((1.8, 2.52, 0.6)), '#FFB347')
    box(polys, cam, (4.0, 0.9, 1.0), T((-1.2, 1.6, 0)), '#C68B5E', colors={'top': '#E7D3B0'})
    box(polys, cam, (3.0, 0.4, 0.1), T((-1.6, 3.3, 2.0)), '#9C6B44')
    draw_polys(ctx, cam, polys)
    sign_text(ctx, cam, (0, 3.45, 3.9), 'BUN RUSH BAKERY', 0.55)
    empty = t > 1.2
    if not empty:
        for k in range(6):
            P = (-2.9 + k * 0.5, 3.3, 2.25); x, y = cam.proj(P); r = cam.scale_at(P) * 0.17
            ctx.set_source_rgb(*rgb('#D9913F')); ctx.arc(x, y, r, 0, 6.3); ctx.fill()
    else:
        sign_text(ctx, cam, (-1.6, 3.2, 2.6), 'SOLD OUT', 0.35)
    chars = [(1.0, lambda p: character(p, cam, BAKER, (-1.2, 2.4, 0), mood='shock' if empty else 'happy'), (-1.2, 2.4, 0))]
    draw_chars(ctx, cam, chars)
    if 0.7 < t < 1.3:
        speed_streaks(ctx, cam, [(-2.0, 1.0, 1.2), (0.0, 1.0, 1.0), (1.0, 0.8, 1.4)], t, dirx=1, diry=0)

def shot_classroom(ctx, t):
    cam = Cam(0, lerp(-4.4, -3.8, t / 2.5), 2.1, 6, f=1050, hy=0.4)
    ctx.set_source_rgb(*rgb('#EFE4CF')); ctx.paint()
    polys = []
    flat(polys, [(-6, 4, 0), (6, 4, 0), (6, 4, 5), (-6, 4, 5)], '#EADBC0')
    for i in range(-6, 6):
        flat(polys, [(i, -4, 0), (i + 1, -4, 0), (i + 1, 4, 0), (i, 4, 0)], '#C99A62' if i % 2 else '#BE8D57')
    box(polys, cam, (4.2, 0.1, 2.0), T((0, 3.94, 1.4)), '#2F5D46')
    for r in range(2):
        for c in range(3):
            box(polys, cam, (1.0, 0.7, 0.75), T((-2.2 + c * 2.2, 0.6 + r * 1.6, 0)), '#D7A86E', colors={'top': '#E9C28C'})
    draw_polys(ctx, cam, polys)
    sign_text(ctx, cam, (0, 3.88, 2.9), 'TEST: 0.01 SEC', 0.35)
    if t > 0.8: sign_text(ctx, cam, (0, 3.88, 2.2), 'A+ A+ A+', 0.35)
    chars = []
    for r in range(2):
        for c in range(3):
            lk = LOOKS[1 + (r * 3 + c) % 7]
            x, y = -2.2 + c * 2.2, 1.15 + r * 1.6
            chars.append((1.0, lambda p, lk=lk, x=x, y=y: character(p, cam, lk, (x, y, 0), yaw=math.pi, mood='happy'), (x, y, 0)))
    draw_chars(ctx, cam, chars)
    rnd = random.Random(int(t * 20))
    for k in range(10):
        x, y = rnd.uniform(100, W - 100), rnd.uniform(700, 1300); sparkle(ctx, x, y, rnd.uniform(10, 24), 0.7)

def shot_hero_zoom(ctx, t):
    cam = Cam(lerp(-1, 1, t / 2), -4.0, 1.4, 0, f=1050, hy=0.46)
    hz = sky(ctx, cam); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    polys = []; street(polys, cam); draw_polys(ctx, cam, polys)
    hx = lerp(-6, 6, prog(t, 0.0, 1.7))
    ghosts = [(0.18, hx - 1.6), (0.32, hx - 1.0), (0.5, hx - 0.5), (1.0, hx)]
    chars = [(a, lambda p, gx=gx: character(p, cam, HERO, (gx, 0.6, 0), yaw=-math.pi / 2, phase=t * 30, walk=1.3, mood='grin'), (gx, 0.6, 0)) for a, gx in ghosts]
    for alpha, fn, pos in chars:
        cp = []; fn(cp); ctx.push_group(); draw_polys(ctx, cam, cp); ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    speed_streaks(ctx, cam, [(hx - 0.4, 0.6, 1.0), (hx - 0.4, 0.6, 1.6)], t, dirx=-1, diry=0)

def shot_closeup(ctx, t, mood='determined'):
    cam = Cam(0, lerp(-2.2, -1.9, t / 3), 1.55, -2, f=1100, hy=0.42)
    hz = sky(ctx, cam); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    polys = []; street(polys, cam); draw_polys(ctx, cam, polys)
    b = prog(t, 0.0, 0.2) * (1 - prog(t, 1.6, 1.9))
    if b > 0:
        for i in range(30):
            a0 = i / 30 * 2 * math.pi + t * 0.3; a1 = a0 + math.pi / 30 * 0.9
            ctx.move_to(W / 2 + math.cos(a0) * 320, 780 + math.sin(a0) * 320)
            ctx.line_to(W / 2 + math.cos(a0) * 1500, 780 + math.sin(a0) * 1500)
            ctx.line_to(W / 2 + math.cos(a1) * 1500, 780 + math.sin(a1) * 1500); ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.5 * b); ctx.fill()
    chars = [(1.0, lambda p: character(p, cam, HERO, (0, 0, 0), mood=mood), (0, 0, 0))]
    draw_chars(ctx, cam, chars)

def shot_run_sign(ctx, t):
    cam = Cam(0.8, lerp(-6, -5.4, t / 3), 1.6, 1, f=1050, hy=0.46)
    hz = sky(ctx, cam); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    polys = []; road(polys, cam)
    for k in range(6): tree(polys, cam, -5.5, k * 7 + 3, 1.0); tree(polys, cam, 6.0, k * 7 + 6, 1.0)
    for sx in (3.2, 6.8): box(polys, cam, (0.2, 0.2, 3.2), T((sx, 6, 0)), '#8E949C')
    box(polys, cam, (4.4, 0.15, 1.8), T((5.0, 5.9, 3.0)), '#1F7A4C')
    draw_polys(ctx, cam, polys)
    sign_text(ctx, cam, (5.0, 5.8, 4.2), 'COAST TO COAST', 0.42)
    sign_text(ctx, cam, (5.0, 5.8, 3.55), '2,800 MI', 0.5)
    hy = lerp(-1.0, 14.0, prog(t, 0.0, 3.5))
    chars = [(1.0, lambda p: character(p, cam, HERO, (0.4, hy, 0), yaw=math.pi, phase=t * 30, walk=1.3), (0.4, hy, 0))]
    char_shadows(ctx, cam, chars); draw_chars(ctx, cam, chars)
    speed_streaks(ctx, cam, [(0.4, hy - 0.6, 1.0)], t, dirx=0, diry=1, a=0.8)
    cal = int(280000 * ease(prog(t, 1.6, 4.6)))
    if t > 1.4:
        caption_text(ctx, [f'{cal:,}', 'CAL'], W / 2, 380, 110, pop=back(prog(t, 1.4, 1.7)), outline=10)

def shot_pizza(ctx, t):
    cam = Cam(0, lerp(-6.5, -7.5, t / 3), lerp(2.6, 4.2, t / 3), lerp(4, 14, t / 3), f=1050, hy=0.5)
    hz = sky(ctx, cam); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    polys = []; street(polys, cam)
    n = int(lerp(1, 40, ease(prog(t, 0.0, 2.2))))
    for k in range(n):
        box(polys, cam, (1.5, 1.5, 0.22), T((1.4, 1.0, k * 0.23), 0.04 * math.sin(k * 1.7)), '#FFFFFF', colors={'top': '#F2F2F2', 'front': '#E53935' if k % 3 == 0 else '#FFFFFF'})
    draw_polys(ctx, cam, polys)
    chars = [(1.0, lambda p: character(p, cam, HERO, (-0.6, 0.2, 0), yaw=0.2, mood='shock'), (-0.6, 0.2, 0))]
    char_shadows(ctx, cam, chars); draw_chars(ctx, cam, chars)
    if t > 0.5:
        caption_text(ctx, ['1,000+', 'SLICES'], W / 2, 360, 104, pop=back(prog(t, 0.5, 0.8)), outline=10)

def shot_night(ctx, t, whoosh=False):
    TW.TINT[:] = [0.45, 0.5, 0.78]
    cam = Cam(0, lerp(-6.0, -5.2, t / 3), 2.0, 4, f=1050, hy=0.44)
    hz = sky(ctx, cam, night=True); hills_and_skyline(ctx, cam, hz, night=True); ground(ctx, cam, hz, night=True)
    polys = []; street(polys, cam, night=True)
    for y in (2, 10, 18): street_lamp(polys, cam, 3.8, y); street_lamp(polys, cam, -3.8, y + 4)
    draw_polys(ctx, cam, polys)
    for y in (2, 10, 18): lamp_glow(ctx, cam, 3.8, y); lamp_glow(ctx, cam, -3.8, y + 4)
    rnd = random.Random(9); chars = []
    for i in range(9):
        x, y = rnd.uniform(-2.6, 2.6), rnd.uniform(0.5, 8)
        lk = LOOKS[i % len(LOOKS)]
        if whoosh: y = y - ((t * 12 + i) % 9)
        chars.append((1.0, lambda p, x=x, y=y, lk=lk: character(p, cam, lk, (x, y, 0), yaw=0, phase=t * 14 + x, walk=1 if whoosh else 0, mood='grin'), (x, y, 0)))
    char_shadows(ctx, cam, chars, night=True); draw_chars(ctx, cam, chars)
    if not whoosh:
        for _, _, (x, y, z) in chars:
            P = (x + 0.35, y - 0.3, 1.05); px, py = cam.proj(P); s = cam.scale_at(P) * 0.28
            ctx.move_to(px, py - s); ctx.line_to(px + s * 0.8, py + s * 0.6); ctx.line_to(px - s * 0.8, py + s * 0.6); ctx.close_path()
            ctx.set_source_rgb(1, 0.8, 0.35); ctx.fill_preserve(); ctx.set_source_rgb(0.85, 0.25, 0.2); ctx.set_line_width(4); ctx.stroke()
    else:
        speed_streaks(ctx, cam, [(x, y, 1.0) for _, _, (x, y, z) in chars], t, dirx=0, diry=-1, a=0.6)
    TW.TINT[:] = [1, 1, 1]

def shot_outro(ctx, t):
    TW.TINT[:] = [1.05, 0.88, 0.8]
    cam = Cam(0, -3.6, 1.9, 4, f=1050, hy=0.44)
    hz = sky(ctx, cam, sunset=True); hills_and_skyline(ctx, cam, hz); ground(ctx, cam, hz)
    polys = []; street(polys, cam); draw_polys(ctx, cam, polys)
    chars = [(1.0, lambda p: character(p, cam, HERO, (0, 0, 0), mood='grin', wave=t * 10 if t > 0.2 else 0), (0, 0, 0))]
    char_shadows(ctx, cam, chars); draw_chars(ctx, cam, chars)
    TW.TINT[:] = [1, 1, 1]

# scene -> list of shots. Cuts land on sentence boundaries; if a scene lists more shots than it has
# sentences, scene_cuts() splits the longest stretch at the word nearest its middle (pacing: a cut every 2-3 s).
# Listing the same shot function twice in a row continues it across the cut (its clock keeps running).
PLAN = [
    [shot_street_wide, shot_crowd_rush],
    [shot_mail, shot_bakery],
    [shot_classroom, shot_hero_zoom],
    [lambda c, t: shot_closeup(c, t, 'determined'), lambda c, t: shot_closeup(c, t, 'shock')],
    [shot_run_sign],
    [shot_pizza, shot_pizza],
    [shot_night, lambda c, t: shot_night(c, t, True)],
    [shot_outro],
]

# The old spoken 'Follow for a new what if' closer gets its own captions; a loop-back question ending uses normal captions.
OUTRO = len(PLAN) - 1 if META[-1]['sents'][0]['text'].startswith('Follow') else -1
OUTRO_WORDS = [('Follow', 0.25), ('for', 0.55), ('a', 0.7), ('new', 0.85), ('WHAT', 1.05), ('IF', 1.3), ('every', 1.55), ('day!', 1.8)]

def scene_cuts(si):
    sb = sent_bounds(si)
    cuts = [0.0] + [sb[k][1] + 0.12 for k in range(len(sb) - 1)]
    words = [w for w in WORDS if w[0] == si]
    while len(cuts) < len(PLAN[si]):
        bounds = cuts + [DUR[si]]
        k = max(range(len(cuts)), key=lambda i: bounds[i + 1] - bounds[i])
        mid = (bounds[k] + bounds[k + 1]) / 2
        cand = [w[1] for w in words if bounds[k] + 0.8 < w[1] < bounds[k + 1] - 0.8]
        if not cand: break
        cuts.insert(k + 1, round(min(cand, key=lambda x: abs(x - mid)) - 0.05, 3))
    return cuts[:len(PLAN[si])]

def make_scene(si):
    cuts = scene_cuts(si); shots = PLAN[si]
    def fn(ctx, t):
        k = 0
        for i, c in enumerate(cuts):
            if t >= c: k = i
        j = k
        while j > 0 and shots[j - 1] is shots[k]: j -= 1
        shots[k](ctx, t - cuts[j])
        if si == OUTRO:
            cur = [s for s in OUTRO_WORDS if s[1] <= t]
            if cur: caption_text(ctx, [cur[-1][0]], W / 2, 1110, 90 if cur[-1][0] in ('WHAT', 'IF') else 68, pop=back(prog(t, cur[-1][1], cur[-1][1] + 0.12)), outline=8)
        else:
            caption(ctx, si, t)
    return fn

SCENES = [(make_scene(i), DUR[i]) for i in range(len(META))]
OFFSETS, CUT_TIMES, SHOT_SPANS = [], [], []   # SHOT_SPANS: (scene, shot, start, end) in video time
_off = 0
for si in range(len(META)):
    OFFSETS.append(round(_off, 3)); cs = scene_cuts(si)
    for k, c in enumerate(cs):
        CUT_TIMES.append(round(_off + c, 3))
        SHOT_SPANS.append((si, k, round(_off + c, 3), round(_off + (cs[k + 1] if k + 1 < len(cs) else DUR[si]), 3)))
    _off += DUR[si]
TOTAL = round(_off, 3)

def render_scene(i):
    fn, dur = SCENES[i]; n = int(round(dur * FPS))
    tmp = os.path.join(OUT, f'q{i}.tmp.mp4'); final = os.path.join(OUT, f'q{i}.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast',
                          '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(n):
        ctx = cairo.Context(surf); fn(ctx, f / FPS); surf.flush(); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, final)
    else: sys.exit(f'scene {i} failed')

def still(i, t, path):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf); SCENES[i][0](ctx, t); surf.write_to_png(path)

def frame(i, t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf); SCENES[i][0](ctx, t); return surf

def still(i, t, path): frame(i, t).write_to_png(path)

def sheet(path, cols=6, scale=0.25):
    """Contact sheet of every shot at its start, middle and end, labelled, for checking before the full render."""
    picks = []
    for si, k, a, b in SHOT_SPANS:
        o = OFFSETS[si]
        for tt in (a + 0.3, (a + b) / 2, b - 0.15): picks.append((si, k, tt - o))
    cw, ch = int(W * scale), int(H * scale); rows = (len(picks) + cols - 1) // cols
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols * cw, rows * ch); oc = cairo.Context(out)
    oc.set_source_rgb(0, 0, 0); oc.paint()
    for n, (si, k, t) in enumerate(picks):
        oc.save(); oc.translate((n % cols) * cw, (n // cols) * ch); oc.scale(scale, scale)
        oc.set_source_surface(frame(si, t), 0, 0); oc.paint(); oc.restore()
        oc.set_source_rgba(0, 0, 0, 0.6); oc.rectangle((n % cols) * cw, (n // cols) * ch, 120, 26); oc.fill()
        oc.set_source_rgb(1, 1, 0); oc.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); oc.set_font_size(18)
        oc.move_to((n % cols) * cw + 6, (n // cols) * ch + 20); oc.show_text(f's{si}.{k} t{t:.1f}')
    out.write_to_png(path)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'still': still(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
    elif cmd == 'sheet': sheet(sys.argv[2] if len(sys.argv) > 2 else 'sheet.png')
    elif cmd == 'cuts': print(json.dumps({'cuts': CUT_TIMES, 'offsets': OFFSETS, 'total': TOTAL, 'shots': SHOT_SPANS}))
    else: render_scene(int(cmd))
