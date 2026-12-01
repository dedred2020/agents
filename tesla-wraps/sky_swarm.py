#!/usr/bin/env python3
"""'Sky Swarm' pattern: a whirling collage of flying-thing silhouettes
(jets, rockets, hang gliders, paragliders, paper planes, helicopters, birds,
UFOs, drones, balloons) in layered purples - reads as camo from a distance.

Usage: python3 sky_swarm.py out.png [--size 1024x1024] [--seed 5]
"""
import argparse, math, random
from PIL import Image, ImageDraw

from flyers import SHAPES, WEIGHTS

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--size', default='1024x1024'); ap.add_argument('--seed', type=int, default=5)
ap.add_argument('--colors', default='#2b0a5e,#45129a,#5e1cc4,#7a2ee0,#9446f0,#b06cfa')
a = ap.parse_args()
W, H = map(int, a.size.lower().split('x')); rnd = random.Random(a.seed); cols = a.colors.split(',')
S = 2; img = Image.new('RGB', (W*S, H*S), cols[1]); d = ImageDraw.Draw(img)

# swirl field: a few vortices, objects fly tangentially around them
vort = [(rnd.uniform(0.15*W, 0.85*W), rnd.uniform(0.15*H, 0.85*H), rnd.choice([-1, 1])) for _ in range(3)]
def heading(x, y):
    vx = vy = 0
    for cx, cy, s in vort:
        dx, dy = x-cx, y-cy; r2 = dx*dx + dy*dy + 6000
        vx += -dy*s/r2; vy += dx*s/r2
    return math.atan2(vy, vx)

def stamp(x, y, ang, sc, col, name):
    c, s_ = math.cos(ang), math.sin(ang)
    for poly in SHAPES[name]:
        d.polygon([(x*S + (px*c - py*s_)*sc, y*S + (px*s_ + py*c)*sc) for px, py in poly], fill=col)

names = list(WEIGHTS); wts = [WEIGHTS[n] for n in names]
area = W * H / (1024*1024)
# 1) big background shapes for the camo-like blotches
for _ in range(int(120*area)):
    x, y = rnd.uniform(-60, W+60), rnd.uniform(-60, H+60)
    stamp(x, y, heading(x, y)+math.pi/2, 120*rnd.uniform(0.8, 1.4)*S, rnd.choice(cols[:3]), rnd.choices(names, wts)[0])
# 2) contrails: streamlines of the swirl
for _ in range(int(70*area)):
    x, y = rnd.uniform(0, W), rnd.uniform(0, H); pts = []
    for _ in range(rnd.randint(60, 160)):
        pts.append((x*S, y*S)); h = heading(x, y); x += 4*math.cos(h); y += 4*math.sin(h)
    d.line(pts, fill=rnd.choice(cols[2:5]), width=rnd.choice([2, 3, 5])*S, joint='curve')
# 3) flyers riding the swirl, mid -> small, lighter on top
for size, count, pal in [(75, 170, cols[1:4]), (55, 220, cols[2:5]), (40, 220, cols[3:]), (28, 160, cols[4:])]:
    for _ in range(int(count*area)):
        x, y = rnd.uniform(-40, W+40), rnd.uniform(-40, H+40)
        stamp(x, y, heading(x, y) + math.pi/2 + rnd.uniform(-0.15, 0.15), size*rnd.uniform(0.8, 1.25)*S,
              rnd.choice(pal), rnd.choices(names, wts)[0])
img.resize((W, H), Image.BOX).save(a.out); print('wrote', a.out)
