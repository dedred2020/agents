#!/usr/bin/env python3
"""Cyberpunk purple pattern: angular hard-surface panels, glowing circuit traces,
data nodes, barcode strips and glitch bars.

Usage: python3 cyberpunk.py out.png [--size 1024x1024] [--seed 3]
"""
import argparse, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--size', default='1024x1024'); ap.add_argument('--seed', type=int, default=3)
ap.add_argument('--glitch', type=int, default=26, help='number of glitch bars')
a = ap.parse_args()
W, H = map(int, a.size.lower().split('x')); rnd = random.Random(a.seed)
DARK = ['#1a0640', '#240a55', '#2e0d6b', '#3a1286']
MID = ['#5e1cc4', '#7a2ee0', '#9446f0']
NEON = ['#c48bff', '#e0b8ff', '#ff4fd8', '#b06cfa']

S = 2; W2, H2 = W*S, H*S
base = Image.new('RGB', (W2, H2), DARK[1]); d = ImageDraw.Draw(base)
glow = Image.new('RGB', (W2, H2), 'black'); g = ImageDraw.Draw(glow)

# 1) hard-surface panels (angular plates with chamfered corners)
for _ in range(70):
    x, y = rnd.uniform(-100, W+100)*S, rnd.uniform(-100, H+100)*S
    w, h, c = rnd.uniform(80, 300)*S, rnd.uniform(60, 240)*S, rnd.uniform(10, 50)*S
    d.polygon([(x+c, y), (x+w, y), (x+w, y+h-c), (x+w-c, y+h), (x, y+h), (x, y+c)], fill=rnd.choice(DARK),
              outline=rnd.choice(MID[:2]), width=2*S)

# 2) circuit traces: random walks on a grid with 45/90 degree turns, node pads at the ends
G = 12*S
dirs = [(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)]
for i in range(260):
    x, y = rnd.randrange(0, W2, G), rnd.randrange(0, H2, G); di = rnd.randrange(8)
    pts = [(x, y)]
    for _ in range(rnd.randint(4, 14)):
        if rnd.random() < 0.35: di = (di + rnd.choice([-1, 1])) % 8
        n = rnd.randint(1, 5); x += dirs[di][0]*G*n; y += dirs[di][1]*G*n; pts.append((x, y))
    neon = i % 5 == 0
    col = rnd.choice(NEON) if neon else rnd.choice(MID)
    wdt = (3 if neon else rnd.choice([2, 3, 4]))*S
    d.line(pts, fill=col, width=wdt, joint='curve')
    r = 5*S
    for px, py in (pts[0], pts[-1]):
        d.ellipse([px-r, py-r, px+r, py+r], fill=DARK[0], outline=col, width=2*S)
    if neon:
        g.line(pts, fill=col, width=wdt*3)

# 3) data chips: rectangles with pin rows
for _ in range(18):
    x, y = rnd.uniform(0, W)*S, rnd.uniform(0, H)*S; w, h = rnd.uniform(40, 90)*S, rnd.uniform(30, 70)*S
    d.rectangle([x, y, x+w, y+h], fill=DARK[0], outline=MID[2], width=2*S)
    for k in range(int(w // (10*S))):
        px = x + 6*S + k*10*S
        d.rectangle([px, y-8*S, px+4*S, y], fill=MID[1]); d.rectangle([px, y+h, px+4*S, y+h+8*S], fill=MID[1])

# 4) barcode / hazard strips
for _ in range(12):
    x, y = rnd.uniform(0, W)*S, rnd.uniform(0, H)*S; h = rnd.uniform(14, 30)*S
    for _ in range(rnd.randint(10, 30)):
        bw = rnd.choice([2, 3, 5, 8])*S
        if rnd.random() < 0.6: d.rectangle([x, y, x+bw, y+h], fill=rnd.choice(NEON[:2] + MID))
        x += bw + rnd.choice([2, 3, 5])*S
for _ in range(8):
    x, y = rnd.uniform(0, W)*S, rnd.uniform(0, H)*S
    for k in range(rnd.randint(4, 9)):
        xx = x + k*18*S
        d.polygon([(xx, y), (xx+10*S, y), (xx+20*S, y+14*S), (xx+10*S, y+14*S)], fill=NEON[2] if k % 2 else MID[2])

# 5) glow pass
glow = glow.filter(ImageFilter.GaussianBlur(9*S))
img = ImageChops.add(base, glow.point(lambda v: v*0.55))

# 6) glitch bars: shifted horizontal slices + neon scanlines
for _ in range(a.glitch):
    y = rnd.randrange(0, H2); h = rnd.randint(3, 22)*S; dx = rnd.randint(-60, 60)*S
    band = img.crop((0, y, W2, min(H2, y+h))); img.paste(band, (dx, y))
dd = ImageDraw.Draw(img)
for _ in range(a.glitch // 2):
    y = rnd.randrange(0, H2); x = rnd.uniform(0, W2*0.7)
    dd.rectangle([x, y, x + rnd.uniform(60, 400)*S, y + rnd.choice([1, 2, 3])*S], fill=rnd.choice(NEON))

img.resize((W, H), Image.BOX).save(a.out); print('wrote', a.out)
