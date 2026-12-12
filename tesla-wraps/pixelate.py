#!/usr/bin/env python3
"""Turn any pattern into 'digital camo': chunky square pixels snapped to a fixed palette.

Usage: python3 pixelate.py in.png out.png [--block 6] [--colors "#121a2c,#1e2d4a,..."]
"""
import argparse
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--block', type=int, default=6, help='pixel size in output pixels')
ap.add_argument('--colors', default='#121a2c,#1e2d4a,#2d4570,#4a6284,#7b8aa0,#b7c0cc')
a = ap.parse_args()

im = Image.open(a.src).convert('RGB'); W, H = im.size
small = im.resize((max(1, W // a.block), max(1, H // a.block)), Image.BOX)
pal = []
for c in a.colors.split(','):
    c = c.strip().lstrip('#'); pal += [int(c[i:i+2], 16) for i in (0, 2, 4)]
palimg = Image.new('P', (1, 1)); palimg.putpalette(pal + pal[:3] * (256 - len(pal)//3))
small = small.quantize(palette=palimg, dither=Image.Dither.NONE)   # snap each block to the nearest camo colour
small.convert('RGB').resize((W, H), Image.NEAREST).save(a.out); print('wrote', a.out)
