#!/usr/bin/env python3
"""'Sky Swarm' pattern: a whirling collage of flying-thing silhouettes
(jets, rockets, hang gliders, paragliders, paper planes, helicopters, birds,
UFOs, drones, balloons) in layered purples - reads as camo from a distance.

Usage: python3 sky_swarm.py out.png [--size 1024x1024] [--seed 5]
"""
import argparse, math, random
from PIL import Image, ImageDraw

def circle(cx, cy, r, n=18):
    return [(cx + r*math.cos(2*math.pi*i/n), cy + r*math.sin(2*math.pi*i/n)) for i in range(n)]

def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def arc_band(r0, r1, a0, a1, cy, n=16):
    outer = [(r1*math.cos(a), cy - r1*math.sin(a)) for a in [a0 + (a1-a0)*i/n for i in range(n+1)]]
    inner = [(r0*math.cos(a), cy - r0*math.sin(a)) for a in [a1 - (a1-a0)*i/n for i in range(n+1)]]
    return outer + inner

def line(x0, y0, x1, y1, w=0.03):
    dx, dy = x1-x0, y1-y0; L = math.hypot(dx, dy) or 1; nx, ny = -dy/L*w, dx/L*w
    return [(x0+nx, y0+ny), (x1+nx, y1+ny), (x1-nx, y1-ny), (x0-nx, y0-ny)]

# All shapes in unit space, nose pointing -y (up), roughly within [-1,1].
SHAPES = {
 'jet': [[(0,-1),(0.09,-0.75),(0.1,-0.2),(0.95,0.2),(0.95,0.32),(0.1,0.15),(0.08,0.62),(0.38,0.85),(0.38,0.95),
          (0,0.88),(-0.38,0.95),(-0.38,0.85),(-0.08,0.62),(-0.1,0.15),(-0.95,0.32),(-0.95,0.2),(-0.1,-0.2),(-0.09,-0.75)]],
 'rocket': [[(0,-1),(0.14,-0.72),(0.2,-0.4),(0.2,0.45),(0.48,0.8),(0.48,0.95),(0.2,0.8),(0.12,0.95),(-0.12,0.95),
             (-0.2,0.8),(-0.48,0.95),(-0.48,0.8),(-0.2,0.45),(-0.2,-0.4),(-0.14,-0.72)],
            [(0.08,0.97),(0,1.25),(-0.08,0.97)]],
 'hang_glider': [[(0,-0.75),(1,0.5),(0.75,0.55),(0,0.25),(-0.75,0.55),(-1,0.5)],
                 line(0,0.25,0,0.75,0.025), rect(-0.1,0.72,0.1,0.9)],
 'paraglider': [arc_band(0.85,1.0,math.radians(20),math.radians(160),0.55),
                line(0.8,0.3,0,0.9,0.015), line(-0.8,0.3,0,0.9,0.015), line(0.35,-0.25,0,0.9,0.015),
                line(-0.35,-0.25,0,0.9,0.015), circle(0,0.97,0.09,10)],
 'paper_plane': [[(0,-1),(0.65,0.8),(0.08,0.5),(0,0.95),(-0.08,0.5),(-0.65,0.8)]],
 'helicopter': [circle(0,0,0.32,16), rect(-0.06,0.25,0.06,1.0), rect(-0.25,0.9,0.25,0.98),
                line(-0.95,-0.95,0.95,0.95,0.05), line(-0.95,0.95,0.95,-0.95,0.05)],
 'bird': [[(-1,-0.1),(-0.55,-0.45),(-0.2,-0.2),(0,0.1),(0.2,-0.2),(0.55,-0.45),(1,-0.1),(0.55,-0.28),(0.2,0.02),
           (0.04,0.35),(-0.04,0.35),(-0.2,0.02),(-0.55,-0.28)]],
 'ufo': [[(x*1.0, y*0.22+0.1) for x, y in circle(0,0,1,22)], circle(0,-0.12,0.38,14)],
 'drone': [line(-0.7,-0.7,0.7,0.7,0.07), line(-0.7,0.7,0.7,-0.7,0.07), rect(-0.2,-0.2,0.2,0.2)]
          + [circle(sx*0.7, sy*0.7, 0.28, 14) for sx in (-1,1) for sy in (-1,1)],
 'balloon': [circle(0,-0.3,0.65,22), [(-0.45,0.15),(0.45,0.15),(0.12,0.6),(-0.12,0.6)], rect(-0.15,0.7,0.15,0.95),
             line(-0.12,0.6,-0.12,0.72,0.02), line(0.12,0.6,0.12,0.72,0.02)],
 'prop_plane': [[(0,-0.9),(0.1,-0.75),(0.1,-0.4),(1,-0.3),(1,-0.12),(0.1,-0.05),(0.07,0.6),(0.4,0.7),(0.4,0.82),
                 (0,0.8),(-0.4,0.82),(-0.4,0.7),(-0.07,0.6),(-0.1,-0.05),(-1,-0.12),(-1,-0.3),(-0.1,-0.4),(-0.1,-0.75)],
                rect(-0.35,-0.98,0.35,-0.92)],
}
WEIGHTS = {'jet':3,'rocket':3,'hang_glider':2,'paraglider':2,'paper_plane':2,'helicopter':1.5,'bird':2,
           'ufo':1,'drone':1,'balloon':1,'prop_plane':2}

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
