"""Blocky game-world renderer: pseudo-3D boxes with flat shading (cairo)."""
import math, random
import cairocffi as cairo

W, H = 1080, 1920

def rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

LIGHT = (-0.45, -0.55, 0.70)
_n = math.sqrt(sum(c * c for c in LIGHT)); LIGHT = tuple(c / _n for c in LIGHT)

class Cam:
    def __init__(self, x, y, z, pitch_deg, f=1150, hy=0.47):
        self.x, self.y, self.z = x, y, z
        p = math.radians(pitch_deg)
        self.fw = (0.0, math.cos(p), -math.sin(p)); self.up = (0.0, math.sin(p), math.cos(p))
        self.f = f; self.cy = H * hy
    def cam(self, P):
        d = (P[0] - self.x, P[1] - self.y, P[2] - self.z)
        return (d[0], d[0] * 0 + d[1] * self.up[1] + d[2] * self.up[2], d[1] * self.fw[1] + d[2] * self.fw[2])
    def proj(self, P):
        xc, yc, zc = self.cam(P)
        zc = max(zc, 0.05)
        return (W / 2 + self.f * xc / zc, self.cy - self.f * yc / zc)
    def depth(self, P): return self.cam(P)[2]
    def scale_at(self, P): return self.f / max(self.cam(P)[2], 0.05)

def lerp_(a, b, t): return a + (b - a) * t

def near_alpha(cam, P, near=1.4, full=2.4):
    """Opacity for something at world point P: 0 when it is closer than `near` metres to the camera
    (it would fill/clip the frame), fading up to 1 at `full` metres. Used by draw_chars."""
    d = cam.depth(P)
    if d <= near: return 0.0
    return min(1.0, (d - near) / (full - near))

def rot_x(p, a):
    c, s = math.cos(a), math.sin(a); return (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)
def rot_z(p, a):
    c, s = math.cos(a), math.sin(a); return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])
def rot_y(p, a):
    c, s = math.cos(a), math.sin(a); return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

class Poly:
    __slots__ = ('pts', 'color', 'depth', 'decal', 'alpha', 'group')
    def __init__(self, pts, color, decal=None, alpha=1.0, group=None):
        self.pts = pts; self.color = color; self.decal = decal; self.alpha = alpha; self.group = group; self.depth = 0

TINT = [1.0, 1.0, 1.0]
def shade(color, n):
    k = 0.66 + 0.40 * max(0.0, dot(n, LIGHT))
    return tuple(min(1, c * k * TINT[i]) for i, c in enumerate(color))

def box(polys, cam, size, xf, color, decal_front=None, alpha=1.0, group=None, colors=None):
    """size=(sx,sy,sz) box with local origin at bottom-centre; xf: function local->world."""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2]
    c = [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    wc = [xf(p) for p in c]
    faces = {'front': (0, 1, 5, 4), 'back': (2, 3, 7, 6), 'left': (3, 0, 4, 7), 'right': (1, 2, 6, 5), 'top': (4, 5, 6, 7), 'bottom': (3, 2, 1, 0)}
    camp = (cam.x, cam.y, cam.z)
    for name, idx in faces.items():
        P = [wc[i] for i in idx]
        n = cross(sub(P[1], P[0]), sub(P[3], P[0]))
        ln = math.sqrt(dot(n, n)) or 1; n = (n[0] / ln, n[1] / ln, n[2] / ln)
        ctr = tuple(sum(p[k] for p in P) / 4 for k in range(3))
        if dot(n, sub(camp, ctr)) <= 0: continue
        base = rgb(colors[name]) if colors and name in colors else rgb(color)
        poly = Poly(P, shade(base, n), decal_front if name == 'front' else None, alpha, group)
        polys.append(poly)

def flat(polys, pts, color, alpha=1.0, group=None, light=True):
    n = cross(sub(pts[1], pts[0]), sub(pts[-1], pts[0]))
    ln = math.sqrt(dot(n, n)) or 1; n = tuple(x / ln for x in n)
    if n[2] < 0: n = tuple(-x for x in n)
    polys.append(Poly(pts, shade(rgb(color), n) if light else rgb(color), None, alpha, group))

def T(pos, yaw=0.0, tilt=0.0, lift=0.0):
    """character root transform: rotate yaw about z, tilt (fall back) about x at feet."""
    def f(p):
        q = rot_x(p, tilt); q = rot_z(q, yaw); return (q[0] + pos[0], q[1] + pos[1], q[2] + pos[2] + lift)
    return f

def chain(outer, pivot, rot=None):
    def f(p):
        q = p
        if rot: q = rot(q)
        return outer(add(q, pivot))
    return f

def draw_polys(ctx, cam, polys):
    for p in polys: p.depth = sum(cam.depth(q) for q in p.pts) / len(p.pts)
    polys.sort(key=lambda p: -p.depth)
    for p in polys:
        pts = [cam.proj(q) for q in p.pts]
        ctx.move_to(*pts[0])
        for q in pts[1:]: ctx.line_to(*q)
        ctx.close_path()
        if p.alpha < 1: ctx.set_source_rgba(*p.color, p.alpha)
        else: ctx.set_source_rgb(*p.color)
        ctx.set_line_width(0.8); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.fill_preserve(); ctx.stroke()
        if p.decal: p.decal(ctx, cam, p)

# ------------------------------------------------------------- environment
SAND = '#EED9A8'
def sky_ground(ctx, cam):
    g = cairo.LinearGradient(0, 0, 0, H)
    hz = cam.proj((0, cam.y + 400, 0))[1]
    g.add_color_stop_rgb(0, *rgb('#A9D8EE')); g.add_color_stop_rgb(max(0.01, min(0.99, hz / H)), *rgb('#E9F4F7'))
    g.add_color_stop_rgb(1, *rgb('#E9F4F7'))
    ctx.set_source(g); ctx.rectangle(0, 0, W, max(0, hz)); ctx.fill()
    g2 = cairo.LinearGradient(0, hz, 0, H)
    g2.add_color_stop_rgb(0, *rgb('#E8D6AE')); g2.add_color_stop_rgb(1, *rgb('#F2DCA9'))
    ctx.set_source(g2); ctx.rectangle(0, hz, W, H - hz); ctx.fill()
    rnd = random.Random(7)
    for _ in range(420):
        x, y = rnd.uniform(-12, 12), rnd.uniform(-6, 30)
        if cam.depth((x, y, 0)) < 0.5: continue
        sx, sy = cam.proj((x, y, 0)); s = cam.scale_at((x, y, 0)) * 0.035
        if -20 < sx < W + 20 and hz < sy < H + 20:
            ctx.set_source_rgba(0.72, 0.6, 0.4, 0.35); ctx.save(); ctx.translate(sx, sy); ctx.scale(1, 0.45)
            ctx.arc(0, 0, max(0.6, s), 0, 2 * math.pi); ctx.fill(); ctx.restore()

def ground_shadow(ctx, cam, x, y, rx, ry, a=0.22):
    pts = []
    for k in range(20):
        t = k / 20 * 2 * math.pi
        pts.append(cam.proj((x + 0.25 + rx * math.cos(t), y + 0.35 + ry * math.sin(t), 0.005)))
    ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()
    ctx.set_source_rgba(0.45, 0.32, 0.18, a); ctx.fill()

def window_decal(color='#7FB3D5'):
    return None

def house(polys, cam, x, y, w, d, h, color, door='#8A5A3C', awning=('#C0392B', '#F5E6D3')):
    xf = T((x, y, 0))
    box(polys, cam, (w, d, h), xf, color)
    box(polys, cam, (w + 0.3, d + 0.3, 0.25), T((x, y, h - 0.02)), color, colors={'top': '#F3D2C8'} if color == '#E8A6A6' else {'top': '#E8B496'})
    fy = y - d / 2 - 0.04
    box(polys, cam, (0.9, 0.08, 1.7), T((x - w * 0.18, fy, 0)), door)
    # windows + flower boxes
    for wx in (x + w * 0.22,):
        box(polys, cam, (1.0, 0.08, 0.9), T((wx, fy, 1.2)), '#F8F1E7')
        box(polys, cam, (0.8, 0.1, 0.7), T((wx, fy - 0.02, 1.3)), '#7FB3D5')
        box(polys, cam, (1.1, 0.25, 0.22), T((wx, fy - 0.1, 1.0)), '#9C6B44')
        for k in range(4):
            box(polys, cam, (0.16, 0.16, 0.16), T((wx - 0.38 + k * 0.25, fy - 0.12, 1.2)), ['#F48FB1', '#FFD54F', '#E57373', '#CE93D8'][k])
    # striped awning over door
    ax = x - w * 0.18; top = 2.2
    for k in range(6):
        x0 = ax - 0.75 + k * 0.25
        pts = [(x0, fy, top), (x0 + 0.25, fy, top), (x0 + 0.25, fy - 0.8, top - 0.45), (x0, fy - 0.8, top - 0.45)]
        flat(polys, pts, awning[k % 2])

def palm(polys, cam, x, y, h=4.2, lean=0.5, t=0.0):
    segs = 7
    for k in range(segs):
        f = k / segs
        cx = x + lean * f * f; sz = 0.42 - 0.12 * f
        box(polys, cam, (sz, sz, h / segs + 0.02), T((cx, y, k * h / segs)), '#C9955E' if k % 2 else '#B98250')
    tx, tz = x + lean, h
    for k in range(7):
        a = k / 7 * 2 * math.pi + 0.3 + 0.05 * math.sin(t * 1.5 + k)
        L = 1.8; droop = -0.9
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy * 0.28, dx * 0.28
        mid = (tx + dx * L * 0.5, y + dy * L * 0.5, tz + 0.25)
        tip = (tx + dx * L, y + dy * L, tz + droop)
        flat(polys, [(tx, y, tz), (mid[0] + px, mid[1] + py, mid[2]), tip, (mid[0] - px, mid[1] - py, mid[2])], '#6CBF4E' if k % 2 else '#58A83F')

def lamp(polys, cam, x, y):
    box(polys, cam, (0.22, 0.22, 1.1), T((x, y, 0)), '#2F7D5B')
    box(polys, cam, (0.3, 0.3, 0.18), T((x, y, 1.1)), '#F4F4EE')
    box(polys, cam, (0.24, 0.24, 0.08), T((x, y, 1.28)), '#2F7D5B')

def stall(polys, cam, x, y):
    box(polys, cam, (2.2, 0.9, 1.0), T((x, y, 0)), '#B07B4F')
    for k, c in enumerate(['#E74C3C', '#F1C40F', '#2ECC71', '#E67E22']):
        box(polys, cam, (0.3, 0.3, 0.3), T((x - 0.75 + k * 0.5, y, 1.0)), c)
    for sx in (-1.0, 1.0):
        box(polys, cam, (0.12, 0.12, 1.5), T((x + sx, y - 0.35, 1.0)), '#8A5A3C')
    for k in range(8):
        x0 = x - 1.2 + k * 0.3
        flat(polys, [(x0, y - 0.6, 2.5), (x0 + 0.3, y - 0.6, 2.5), (x0 + 0.3, y + 0.5, 2.7), (x0, y + 0.5, 2.7)], '#2E86C1' if k % 2 else '#F5E6D3')

# ------------------------------------------------------------- characters
class Look:
    def __init__(self, hair, shirt, pants, skin='#F2C29B', style='swoop', shoes='#3B3B3B', print_dots=False):
        self.hair, self.shirt, self.pants, self.skin, self.style, self.shoes, self.print_dots = hair, shirt, pants, skin, style, shoes, print_dots

HERO = Look('#6B3E26', '#FF8A3D', '#3E64B8', style='swoop')

def face_decal(mood='happy', blink=0.0, eyes_only=False):
    def d(ctx, cam, poly):
        P = poly.pts  # 0:bl 1:br 2:tr 3:tl (front face: 0,1,5,4)
        def at(u, v):
            # u 0..1 left->right, v 0..1 bottom->top
            a = tuple(P[0][k] + (P[1][k] - P[0][k]) * u for k in range(3))
            b = tuple(P[3][k] + (P[2][k] - P[3][k]) * u for k in range(3))
            return cam.proj(tuple(a[k] + (b[k] - a[k]) * v for k in range(3)))
        s = math.dist(at(0, 0.5), at(1, 0.5))
        ink = (0.12, 0.09, 0.12, poly.alpha)
        if mood == 'grin':
            ctx.set_source_rgba(*ink); ctx.set_line_width(max(2, s * 0.04)); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for u in (0.33, 0.67):
                x0, y0 = at(u - 0.08, 0.55); x1, y1 = at(u, 0.64); x2, y2 = at(u + 0.08, 0.55)
                ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke()
            pts = [at(0.32, 0.38), at(0.68, 0.38), at(0.6, 0.2), at(0.4, 0.2)]
            ctx.move_to(*pts[0]); ctx.line_to(*pts[1]); ctx.curve_to(*at(0.66, 0.24), *at(0.6, 0.18), *pts[2]); ctx.line_to(*pts[3])
            ctx.curve_to(*at(0.4, 0.18), *at(0.34, 0.24), *pts[0]); ctx.close_path()
            ctx.set_source_rgba(0.85, 0.12, 0.15, poly.alpha); ctx.fill()
            return
        for u in (0.33, 0.67):
            x, y = at(u, 0.55)
            ctx.save(); ctx.translate(x, y); ctx.scale(1, max(0.12, 1 - blink))
            ctx.set_source_rgba(*ink); ctx.arc(0, 0, s * 0.065, 0, 2 * math.pi); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.9 * poly.alpha); ctx.arc(s * 0.02, -s * 0.025, s * 0.022, 0, 2 * math.pi); ctx.fill()
            ctx.restore()
        if eyes_only: return
        ctx.set_source_rgba(*ink); ctx.set_line_width(max(2, s * 0.035)); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        bro = ((0.22, 0.42, 0.78, 0.70), (0.58, 0.78, 0.70, 0.78)) if mood in ('determined', 'flat') else ((0.24, 0.42, 0.73, 0.70), (0.58, 0.76, 0.70, 0.73))
        for u0, u1, v0, v1 in bro:
            ctx.move_to(*at(u0, v0)); ctx.line_to(*at(u1, v1)); ctx.stroke()
        if mood == 'happy':
            x0, y0 = at(0.38, 0.33); x1, y1 = at(0.62, 0.33); xm, ym = at(0.5, 0.24)
            ctx.move_to(x0, y0); ctx.curve_to(x0, ym, x1, ym, x1, y1); ctx.stroke()
        elif mood == 'shock':
            x, y = at(0.5, 0.28); ctx.arc(x, y, s * 0.07, 0, 2 * math.pi); ctx.fill()
        else:
            ctx.move_to(*at(0.4, 0.3)); ctx.line_to(*at(0.6, 0.3)); ctx.stroke()
    return d

def character(polys, cam, look, pos, yaw=0.0, phase=0.0, walk=0.0, tilt=0.0, wave=0.0, mood='happy', blink=0.0,
              alpha=1.0, group=None, lift=0.0, arms_up=0.0, fly=0.0, fly_arm=1):
    """fly (0..1): flying pose. Leans forward, legs trail behind, right arm reaches straight up.
    Combine with lift (height in metres) and a small phase for a gentle leg flutter.
    fly_arm: which arm is raised, 1 = the character's right, -1 = left. In side views raise the arm on the
    side away from the camera, or it covers the face."""
    if fly > 0: tilt = tilt + 0.3 * fly
    R = T(pos, yaw, tilt, lift)
    sw = math.sin(phase) * 0.7 * walk
    # legs
    legs = ((-1, sw), (1, -sw))
    if fly > 0:
        fl = math.sin(phase) * 0.12
        legs = ((-1, lerp_(sw, 0.5 + fl, fly)), (1, lerp_(-sw, 0.35 - fl, fly)))
    for side, a in legs:
        piv = (side * 0.13, 0, 0.62)
        f = chain(R, piv, lambda p, a=a: rot_x(add(p, (0, 0, -0.62)), a))
        box(polys, cam, (0.24, 0.26, 0.62), f, look.pants, alpha=alpha, group=group, colors={'bottom': look.shoes})
        box(polys, cam, (0.26, 0.32, 0.1), chain(R, piv, lambda p, a=a: rot_x(add(p, (0, -0.03, -0.62)), a)), look.shoes, alpha=alpha, group=group)
    # torso
    box(polys, cam, (0.56, 0.3, 0.62), chain(R, (0, 0, 0.62)), look.shirt, alpha=alpha, group=group)
    if look.print_dots:
        pass
    # arms
    for side, a in ((-1, -sw), (1, sw)):
        piv = (side * 0.39, 0, 1.2)
        ang = a
        roll = 0.0
        if side == 1 and wave > 0: ang = 0; roll = -2.6 + 0.35 * math.sin(wave)
        if arms_up > 0: ang = 0; roll = side * 2.8 * arms_up * -1 if side == 1 else 2.8 * arms_up
        if fly > 0 and arms_up <= 0 and not (side == 1 and wave > 0):
            ang = lerp_(ang, -3.0 if side == fly_arm else 0.35, fly); roll = 0.0
        def fa(p, ang=ang, roll=roll):
            q = add(p, (0, 0, -0.56)); q = rot_x(q, ang); q = rot_y(q, roll); return q
        box(polys, cam, (0.2, 0.24, 0.56), chain(R, piv, fa), look.shirt, alpha=alpha, group=group)
        def fh(p, ang=ang, roll=roll):
            q = add(p, (0, 0, -0.66)); q = rot_x(q, ang); q = rot_y(q, roll); return q
        box(polys, cam, (0.2, 0.22, 0.12), chain(R, piv, fh), look.skin, alpha=alpha, group=group)
    # head
    box(polys, cam, (0.46, 0.44, 0.46), chain(R, (0, 0, 1.26)), look.skin, decal_front=face_decal(mood, blink), alpha=alpha, group=group)
    # hair
    hc = look.hair
    if look.style not in ('chef', 'bald'):
        box(polys, cam, (0.52, 0.5, 0.14), chain(R, (0, 0.01, 1.68)), hc, alpha=alpha, group=group)
        box(polys, cam, (0.52, 0.1, 0.36), chain(R, (0, 0.24, 1.36)), hc, alpha=alpha, group=group)
    if look.style == 'swoop':
        box(polys, cam, (0.34, 0.1, 0.14), chain(R, (-0.08, -0.25, 1.6)), hc, alpha=alpha, group=group)
        box(polys, cam, (0.1, 0.48, 0.26), chain(R, (-0.27, 0.0, 1.45)), hc, alpha=alpha, group=group)
        box(polys, cam, (0.1, 0.48, 0.2), chain(R, (0.27, 0.0, 1.5)), hc, alpha=alpha, group=group)
    elif look.style == 'spiky':
        for k, (dx, dy) in enumerate(((-0.15, -0.1), (0.1, -0.12), (0.0, 0.1), (0.17, 0.12), (-0.17, 0.12))):
            box(polys, cam, (0.16, 0.16, 0.2 + 0.05 * (k % 2)), chain(R, (dx, dy, 1.8)), hc, alpha=alpha, group=group)
    elif look.style == 'bun':
        box(polys, cam, (0.24, 0.24, 0.22), chain(R, (0, 0.12, 1.8)), hc, alpha=alpha, group=group)
        box(polys, cam, (0.1, 0.48, 0.3), chain(R, (-0.27, 0.0, 1.4)), hc, alpha=alpha, group=group)
        box(polys, cam, (0.1, 0.48, 0.3), chain(R, (0.27, 0.0, 1.4)), hc, alpha=alpha, group=group)
    elif look.style == 'chef':
        box(polys, cam, (0.5, 0.48, 0.12), chain(R, (0, 0.0, 1.68)), '#FFFFFF', alpha=alpha, group=group)
        box(polys, cam, (0.44, 0.42, 0.34), chain(R, (0, 0.0, 1.8)), '#FFFFFF', alpha=alpha, group=group)
    elif look.style == 'beanie':
        box(polys, cam, (0.52, 0.5, 0.26), chain(R, (0, 0.0, 1.6)), hc, alpha=alpha, group=group)
    elif look.style == 'bald':
        pass
    elif look.style == 'cap':
        box(polys, cam, (0.54, 0.52, 0.18), chain(R, (0, 0.0, 1.68)), hc, alpha=alpha, group=group)
        box(polys, cam, (0.5, 0.3, 0.05), chain(R, (0, -0.36, 1.68)), hc, alpha=alpha, group=group)

def eyeballs(ctx, cam, pos, t, look_dir=1.0):
    for side in (-1, 1):
        P = (pos[0] + side * 0.12, pos[1] - 0.22, pos[2] + 0.04 * math.sin(t * 3 + side))
        x, y = cam.proj(P); r = cam.scale_at(P) * 0.15
        g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r)
        g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, 0.82, 0.84, 0.9)
        ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(0.25, 0.45, 0.75); ctx.arc(x + r * 0.35 * look_dir, y, r * 0.48, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(0.08, 0.06, 0.1); ctx.arc(x + r * 0.4 * look_dir, y, r * 0.25, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(x + r * 0.25 * look_dir, y - r * 0.2, r * 0.1, 0, 2 * math.pi); ctx.fill()

# ------------------------------------------------------------- captions
def caption_text(ctx, words, x, y, size, pop=1.0, red=None, alpha=1.0, outline=None):
    if pop <= 0.01 or alpha <= 0: return
    ctx.save()
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    space = ctx.text_extents(' ')[4]
    widths = [ctx.text_extents(w)[4] for w in words]
    total = sum(widths) + space * (len(words) - 1)
    fit = min(1.0, 960 / max(1, total))
    ctx.translate(x, y); ctx.scale(pop * fit, pop * fit)
    ol = outline or size * 0.14
    # shadow
    cx = -total / 2
    ctx.push_group()
    for layer in ('shadow', 'outline', 'fill'):
        cx = -total / 2
        for w, wd in zip(words, widths):
            ctx.move_to(cx + (6 if layer == 'shadow' else 0), size * 0.35 + (8 if layer == 'shadow' else 0))
            ctx.text_path(w)
            if layer == 'shadow':
                ctx.set_source_rgba(0, 0, 0, 0.35); ctx.set_line_width(ol * 2); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve(); ctx.fill()
            elif layer == 'outline':
                ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(ol * 2); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
            else:
                isred = red is not None and w.strip('.,!?…').lower() in red
                ctx.set_source_rgb(*(rgb('#FF3B30') if isred else (1, 1, 1))); ctx.fill()
            cx += wd + space
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()

def wrap_words(ctx, words, size, max_w):
    """Split words into lines no wider than max_w px at this font size (Poppins Bold)."""
    ctx.save(); ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    space = ctx.text_extents(' ')[4]; lines, cur, w = [], [], 0.0
    for wd in words:
        ww = ctx.text_extents(wd)[4]
        if cur and w + space + ww > max_w: lines.append(cur); cur, w = [wd], ww
        else: w = w + (space if cur else 0) + ww; cur.append(wd)
    if cur: lines.append(cur)
    ctx.restore(); return lines

def caption_block(ctx, text, x, y, size, max_w=900, pop=1.0, alpha=1.0, outline=None, red=None, line_gap=1.12):
    """Multi-line caption: wraps `text` to max_w instead of shrinking it, centred on (x, y) as the first line.
    Use for pop-up signs and on-screen facts so long text stays big and readable. Returns the block height."""
    lines = wrap_words(ctx, text.split(), size, max_w)
    for i, ln in enumerate(lines):
        caption_text(ctx, ln, x, y + i * size * line_gap, size, pop=pop, alpha=alpha, outline=outline, red=red)
    return len(lines) * size * line_gap

def sparkle(ctx, x, y, r, a=1.0, color=(1, 0.97, 0.7)):
    if a <= 0 or r <= 0: return
    ctx.save(); ctx.translate(x, y)
    for k in range(4):
        ang = -math.pi / 2 + k * math.pi / 2; nx, ny = math.cos(ang) * r, math.sin(ang) * r
        mx, my = math.cos(ang + math.pi / 4) * r * 0.2, math.sin(ang + math.pi / 4) * r * 0.2
        if k == 0: ctx.move_to(nx, ny)
        else: ctx.line_to(nx, ny)
        ctx.line_to(mx, my)
    ctx.close_path(); ctx.set_source_rgba(*color, a); ctx.fill(); ctx.restore()
