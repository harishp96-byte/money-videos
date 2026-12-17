"""Draws our own painted village (evening) with an exact depth map, pond mask and small sprites."""
import math, random, os
import numpy as np, cairocffi as cairo, cv2

W, H = 1080, 1920
rnd = random.Random(7)
os.makedirs("assets", exist_ok=True)

def surf(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)

plate, c = surf()
depth, d = surf()

def rgb(h, a=1.0):
    return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4)) + (a,)

def poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()

def shape(pts, col, dep):
    poly(c, pts); c.set_source_rgba(*rgb(col)); c.fill()
    if dep is not None:
        poly(d, pts); d.set_source_rgb(dep, dep, dep); d.fill()

def wash(x0, y0, x1, y1, cols, n, r, a):
    """soft watercolour blotches"""
    for _ in range(n):
        x, y, rr = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(r * .4, r)
        g = cairo.RadialGradient(x, y, 0, x, y, rr)
        col = rnd.choice(cols)
        g.add_color_stop_rgba(0, *rgb(col, a)); g.add_color_stop_rgba(1, *rgb(col, 0))
        c.set_source(g); c.arc(x, y, rr, 0, 7); c.fill()

# sky
g = cairo.LinearGradient(0, 0, 0, 1000)
for t, col in [(0, "2f4068"), (.45, "7a6c92"), (.72, "d98b7a"), (1, "f6c58a")]:
    g.add_color_stop_rgba(t, *rgb(col))
c.set_source(g); c.paint()
d.set_source_rgb(.02, .02, .02); d.paint()
wash(-100, 80, 1180, 700, ["f2a98c", "c98a9e", "5d5a86"], 90, 190, .22)
glow = cairo.RadialGradient(760, 800, 10, 760, 800, 330)
glow.add_color_stop_rgba(0, 1, .93, .72, .95); glow.add_color_stop_rgba(.2, 1, .8, .55, .55); glow.add_color_stop_rgba(1, 1, .7, .5, 0)
c.set_source(glow); c.paint()

def ridge(base, amp, col, dep, seed):
    r = random.Random(seed); ph = r.random() * 6
    pts = [(x, base + amp * math.sin(x / 210 + ph) + amp * .4 * math.sin(x / 73 + ph * 2)) for x in range(-20, 1121, 12)]
    shape(pts + [(1120, H), (-20, H)], col, dep)

ridge(880, 55, "6b668c", .07, 1)
ridge(960, 40, "55607a", .12, 2)
for _ in range(260):  # far tree line
    x, y, r = rnd.uniform(-20, 1100), rnd.uniform(990, 1040), rnd.uniform(12, 34)
    c.arc(x, y, r, 0, 7); c.set_source_rgba(*rgb(rnd.choice(["3f5a58", "476554", "35504f"]))); c.fill()
    d.arc(x, y, r, 0, 7); d.set_source_rgb(.17, .17, .17); d.fill()

# fields, depth rising smoothly towards the viewer
g = cairo.LinearGradient(0, 1030, 0, H)
for t, col in [(0, "7f9a5e"), (.35, "5f7f46"), (1, "2c4230")]:
    g.add_color_stop_rgba(t, *rgb(col))
c.rectangle(0, 1030, W, H - 1030); c.set_source(g); c.fill()
g = cairo.LinearGradient(0, 1030, 0, H)
g.add_color_stop_rgb(0, .18, .18, .18); g.add_color_stop_rgb(1, .8, .8, .8)
d.rectangle(0, 1030, W, H - 1030); d.set_source(g); d.fill()
wash(0, 1040, W, 1900, ["a8b86a", "466b3c", "8d9a52"], 220, 90, .25)

# mud path
c.move_to(520, 1045); c.curve_to(600, 1200, 330, 1330, 420, 1500); c.curve_to(520, 1700, 700, 1760, 640, H)
c.line_to(1010, H); c.curve_to(980, 1700, 640, 1620, 560, 1480); c.curve_to(480, 1330, 700, 1190, 545, 1045)
c.close_path(); c.set_source_rgba(*rgb("b98a62")); c.fill()

def hut(x, y, w, dep, wall, lit=True):
    h = w * .55
    shape([(x, y), (x + w, y), (x + w, y - h), (x, y - h)], wall, dep)
    shape([(x - w * .14, y - h + 8), (x + w * .16, y - h - w * .46), (x + w * .84, y - h - w * .46), (x + w * 1.14, y - h + 8)], "8a5a35", dep)
    c.set_line_width(max(1.5, w * .008))
    for i in range(46):  # thatch strokes
        t = i / 45
        c.move_to(x + w * (.16 + .68 * t), y - h - w * .45); c.line_to(x + w * (-.12 + 1.24 * t), y - h + 6)
        c.set_source_rgba(*rgb(rnd.choice(["6e4527", "b07c48", "9a6a3c"]), .8)); c.stroke()
    dx, dw, dh = x + w * .42, w * .18, h * .68
    shape([(dx, y), (dx + dw, y), (dx + dw, y - dh), (dx, y - dh)], "3b2620", dep)
    if lit:
        for wx in (x + w * .12, x + w * .72):
            cx, cy = wx + w * .08, y - h * .52
            g = cairo.RadialGradient(cx, cy, 2, cx, cy, w * .32)
            g.add_color_stop_rgba(0, 1, .78, .35, .6); g.add_color_stop_rgba(1, 1, .7, .3, 0)
            c.set_source(g); c.arc(cx, cy, w * .32, 0, 7); c.fill()
            c.rectangle(wx, y - h * .68, w * .16, h * .32); c.set_source_rgba(*rgb("ffd27a")); c.fill()
            c.move_to(cx, y - h * .68); c.line_to(cx, y - h * .36); c.set_source_rgba(*rgb("6e4527")); c.stroke()

def palm(x, y, ht, dep, lean):
    tx, ty = x + lean, y - ht
    for ctx, col in ((c, rgb("3d2c28")), (d, (dep, dep, dep, 1))):
        ctx.move_to(x - ht * .022, y); ctx.curve_to(x, y - ht * .5, tx - lean * .2, ty + ht * .3, tx - ht * .008, ty)
        ctx.line_to(tx + ht * .008, ty); ctx.curve_to(tx - lean * .2 + ht * .02, ty + ht * .3, x + ht * .03, y - ht * .5, x + ht * .022, y)
        ctx.close_path(); ctx.set_source_rgba(*col); ctx.fill()
    for a in (-175, -140, -105, -65, -30, 5, 40, 150):
        ex, ey = tx + math.cos(math.radians(a)) * ht * .34, ty + math.sin(math.radians(a)) * ht * .2 + ht * .08
        mx, my = (tx + ex) / 2, min(ty, ey) - ht * .09
        for ctx, col in ((c, rgb(rnd.choice(["24413a", "2f5243", "1d362f"]))), (d, (dep, dep, dep, 1))):
            ctx.move_to(tx, ty); ctx.curve_to(mx, my, ex, ey - ht * .05, ex, ey)
            ctx.curve_to(ex - (ex - tx) * .25, ey - ht * .01, mx, my + ht * .09, tx, ty)
            ctx.set_source_rgba(*col); ctx.fill()

palm(150, 1130, 470, .08, 40); palm(930, 1110, 420, .08, -50)
hut(590, 1130, 150, .26, "c9a27a"); hut(300, 1150, 175, .28, "d6b48c")
hut(690, 1320, 300, .46, "e0bd92"); hut(40, 1420, 330, .52, "d2a67c")
palm(1010, 1420, 760, .12, -90)

# pond
water, wc = surf()
wc.set_source_rgb(0, 0, 0); wc.paint()
def pond(ctx):
    ctx.save(); ctx.translate(230, 1690); ctx.scale(330, 120); ctx.arc(0, 0, 1, 0, 7); ctx.restore()
pond(c)
g = cairo.LinearGradient(0, 1570, 0, 1810)
g.add_color_stop_rgba(0, *rgb("e3a184")); g.add_color_stop_rgba(.5, *rgb("78739a")); g.add_color_stop_rgba(1, *rgb("34486a"))
c.set_source(g); c.fill_preserve(); c.set_source_rgba(*rgb("5c4630")); c.set_line_width(10); c.stroke()
pond(wc); wc.set_source_rgb(1, 1, 1); wc.fill()

# villager with a water pot, and a child, on the path
def person(x, y, s, sari, pot):
    dep = .66
    shape([(x - 34*s, y), (x + 34*s, y), (x + 18*s, y - 92*s), (x - 18*s, y - 92*s)], sari, dep)
    shape([(x - 18*s, y - 90*s), (x + 18*s, y - 90*s), (x + 15*s, y - 130*s), (x - 15*s, y - 130*s)], "c4513f" if pot else "e8b04a", dep)
    for ctx, col in ((c, rgb("8a5638")), (d, (dep, dep, dep, 1))):
        ctx.arc(x, y - 148*s, 17*s, 0, 7); ctx.set_source_rgba(*col); ctx.fill()
    c.arc(x - 3*s, y - 153*s, 17*s, 2.4, 6.0); c.set_source_rgba(*rgb("1d1512")); c.fill()
    if pot:
        for ctx, col in ((c, rgb("b5622f")), (d, (dep, dep, dep, 1))):
            ctx.arc(x + 4*s, y - 184*s, 22*s, 0, 7); ctx.set_source_rgba(*col); ctx.fill()
person(560, 1600, 1.25, "a83f55", True); person(635, 1610, .8, "3f6a8a", False)

# near grass
c.set_line_cap(cairo.LINE_CAP_ROUND); d.set_line_cap(cairo.LINE_CAP_ROUND)
for _ in range(900):
    x = rnd.uniform(-20, 1100); y = rnd.uniform(1790, 1960)
    if 380 < x < 1000 and y < 1880: continue
    ex, ey = x + rnd.uniform(-35, 35), y - rnd.uniform(50, 150)
    for ctx, col, lw in ((c, rgb(rnd.choice(["1f3526", "33502f", "5c7a3a", "263f2a"])), 6), (d, (.95, .95, .95, 1), 8)):
        ctx.set_line_width(lw); ctx.move_to(x, y); ctx.curve_to(x, y - 40, ex, ey + 30, ex, ey); ctx.set_source_rgba(*col); ctx.stroke()

def arr(s):
    s.flush()
    return np.frombuffer(s.get_data(), np.uint8).reshape(s.get_height(), s.get_width(), 4).copy()

img = arr(plate)[:, :, :3].astype(np.float32)
noise = np.random.default_rng(3).normal(0, 1, (H, W)).astype(np.float32)
paper = cv2.GaussianBlur(noise, (0, 0), 1.1) * 9 + cv2.resize(cv2.GaussianBlur(noise, (0, 0), 3), (W, H)) * 14
cv2.imwrite("assets/plate.jpg", np.clip(img + paper[..., None], 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
dm = cv2.dilate(arr(depth)[:, :, 0], np.ones((5, 5), np.uint8))
cv2.imwrite("assets/depth.png", cv2.GaussianBlur(dm, (0, 0), 2.5))
cv2.imwrite("assets/water.png", cv2.GaussianBlur(arr(water)[:, :, 0], (0, 0), 3))

def sprite(name, w, h, draw):
    s, x = surf(w, h); draw(x); s.write_to_png(f"assets/{name}.png")

def puff(x):
    g = cairo.RadialGradient(64, 64, 4, 64, 64, 62)
    g.add_color_stop_rgba(0, .86, .84, .88, .55); g.add_color_stop_rgba(1, .86, .84, .88, 0)
    x.set_source(g); x.paint()
def bird(x):
    x.set_source_rgba(*rgb("2a2438")); x.set_line_width(7); x.set_line_cap(cairo.LINE_CAP_ROUND)
    x.move_to(8, 30); x.curve_to(30, 6, 46, 14, 60, 34); x.curve_to(74, 14, 90, 6, 112, 30); x.stroke()
def fly(x):
    g = cairo.RadialGradient(32, 32, 1, 32, 32, 30)
    g.add_color_stop_rgba(0, 1, .97, .6, 1); g.add_color_stop_rgba(.2, 1, .85, .35, .7); g.add_color_stop_rgba(1, 1, .8, .3, 0)
    x.set_source(g); x.paint()
sprite("puff", 128, 128, puff); sprite("bird", 120, 48, bird); sprite("fly", 64, 64, fly)
print("ok")
