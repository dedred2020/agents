#!/usr/bin/env python3
"""'Neon Flight': glowing neon aircraft outlines riding a swirl over a circuit-board base.

Usage: python3 neon_flight.py base.png out.png [--seed 4]
  base.png: a background, e.g. from: python3 cyberpunk.py base.png --glitch 8
"""
import argparse, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance
from flyers import SHAPES, WEIGHTS

ap = argparse.ArgumentParser()
ap.add_argument('base'); ap.add_argument('out'); ap.add_argument('--seed', type=int, default=4)
a = ap.parse_args()
rnd = random.Random(a.seed)
base = ImageEnhance.Brightness(Image.open(a.base).convert('RGB')).enhance(0.6)  # dim so neon pops
W, H = base.size; S = 2
img = base.resize((W*S, H*S), Image.NEAREST)
d = ImageDraw.Draw(img)
glow = Image.new('RGB', img.size, 'black'); g = ImageDraw.Draw(glow)
NEON = ['#c48bff', '#e0b8ff', '#ff4fd8', '#b06cfa', '#9d5cff']
DARK = '#14042f'

vort = [(rnd.uniform(0.2*W, 0.8*W), rnd.uniform(0.2*H, 0.8*H), rnd.choice([-1, 1])) for _ in range(3)]
def heading(x, y):
    vx = vy = 0
    for cx, cy, s in vort:
        dx, dy = x-cx, y-cy; r2 = dx*dx + dy*dy + 6000; vx += -dy*s/r2; vy += dx*s/r2
    return math.atan2(vy, vx)

# glowing contrails along the swirl
for _ in range(int(30 * W*H/1024**2)):
    x, y = rnd.uniform(0, W), rnd.uniform(0, H); pts = []
    for _ in range(rnd.randint(50, 130)):
        pts.append((x*S, y*S)); h = heading(x, y); x += 4*math.cos(h); y += 4*math.sin(h)
    col = rnd.choice(NEON)
    g.line(pts, fill=col, width=6*S, joint='curve'); d.line(pts, fill=col, width=1*S)

names = list(WEIGHTS); wts = [WEIGHTS[n] for n in names]
placed = []
for _ in range(int(95 * W*H/1024**2)):
    for _try in range(25):  # keep aircraft from piling up so each one reads clearly
        x, y = rnd.uniform(-20, W+20), rnd.uniform(-20, H+20); size = rnd.uniform(38, 85)
        if all(math.hypot(x-px, y-py) > (size+ps)*0.9 for px, py, ps in placed): break
    placed.append((x, y, size))
    ang = heading(x, y) + math.pi/2 + rnd.uniform(-0.15, 0.15)
    c, s_ = math.cos(ang), math.sin(ang); col = rnd.choice(NEON); solid = rnd.random() < 0.25
    for poly in SHAPES[rnd.choices(names, wts)[0]]:
        pts = [(x*S + (px*c - py*s_)*size*S, y*S + (px*s_ + py*c)*size*S) for px, py in poly]
        g.polygon(pts, fill=(col if not solid else '#5a2a8a'))
        d.polygon(pts, fill=col if solid else DARK, outline=col, width=3*S)

glow = glow.filter(ImageFilter.GaussianBlur(10*S)).point(lambda v: v*0.6)
img = ImageChops.add(img, glow)
img.resize((W, H), Image.BOX).save(a.out); print('wrote', a.out)
