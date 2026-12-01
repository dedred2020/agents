#!/usr/bin/env python3
"""Generate an angular 'shard' camo pattern (layered random triangles/polygons).

Usage: python3 shard_camo.py out.png [--size 1024x768] [--seed 7]
       [--colors "#3a1478,#5320b8,#6a2bd9,#8a45f5,#a86bff,#c497ff"]
"""
import argparse, math, random
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--size', default='1024x768')
ap.add_argument('--seed', type=int, default=7)
ap.add_argument('--colors', default='#2b0a5e,#45129a,#5e1cc4,#7a2ee0,#9446f0,#b06cfa')
a = ap.parse_args()
W, H = map(int, a.size.lower().split('x'))
rnd = random.Random(a.seed)
cols = a.colors.split(',')
S = 2  # supersample for clean edges
img = Image.new('RGB', (W*S, H*S), cols[1]); d = ImageDraw.Draw(img)

def shard(cx, cy, r):
    n = rnd.choice([3, 3, 4])
    rot = rnd.uniform(0, 2*math.pi)
    angs = sorted(rnd.uniform(0, 2*math.pi) for _ in range(n))
    stretch = rnd.uniform(1.0, 1.6)
    pts = []
    for t in angs:
        rr = r * rnd.uniform(0.7, 1.0)
        x, y = math.cos(t)*rr*stretch, math.sin(t)*rr
        pts.append((cx + x*math.cos(rot) - y*math.sin(rot), cy + x*math.sin(rot) + y*math.cos(rot)))
    return pts

# big dark shards first, smaller lighter ones on top
for size, count, palette in [(120, 160, cols[:4]), (80, 260, cols[1:5]), (55, 260, cols[2:]), (38, 140, cols[3:])]:
    for _ in range(count):
        cx, cy = rnd.uniform(-50, W+50)*S, rnd.uniform(-50, H+50)*S
        d.polygon(shard(cx, cy, size*S*rnd.uniform(0.6, 1.3)), fill=rnd.choice(palette))
img.resize((W, H), Image.BOX).save(a.out)
print('wrote', a.out)
