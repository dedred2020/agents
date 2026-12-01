#!/usr/bin/env python3
"""Make a Tesla Paint Shop wrap from any image (or a built-in gradient).

Usage:
  python3 make_wrap.py TEMPLATE.png OUT_NAME [--image art.jpg] [--gradient "#ff0080,#3300ff"] [--keep-lines]

Clips your art to the template's panel shapes and enforces Tesla's rules:
PNG, 512-1024 px, <= 1 MB, filename alnum/_/-/space, <= 30 chars.
"""
import argparse, io, os, re, sys
from PIL import Image, ImageOps, ImageFilter

def hexrgb(h):
    h = h.strip().lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def gradient(size, colors):
    w, h = size
    cols = [hexrgb(c) for c in colors]
    img = Image.new('RGB', size)
    px = img.load()
    n = len(cols) - 1
    for y in range(h):
        t = y / (h - 1) * n; i = min(int(t), n - 1); f = t - i
        c = tuple(int(cols[i][k] + (cols[i+1][k] - cols[i][k]) * f) for k in range(3))
        for x in range(w): px[x, y] = c
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('template'); ap.add_argument('name')
    ap.add_argument('--image'); ap.add_argument('--gradient', default='#ff0080,#7a00ff,#00c8ff')
    ap.add_argument('--keep-lines', action='store_true', help='keep black panel outlines')
    ap.add_argument('--outdir', default='Wraps')
    ap.add_argument('--close-gaps', action='store_true', help='fill hairline gaps inside panels of the mask')
    a = ap.parse_args()

    if not re.fullmatch(r'[A-Za-z0-9_\- ]{1,30}', a.name):
        sys.exit('Name must be 1-30 chars of letters, digits, _, -, space (no extension).')

    tpl = Image.open(a.template).convert('RGBA')
    art = (ImageOps.fit(Image.open(a.image).convert('RGB'), tpl.size, Image.LANCZOS)
           if a.image else gradient(tpl.size, a.gradient.split(',')))
    out = art.convert('RGBA')
    mask = tpl.getchannel('A')
    if a.close_gaps:  # fill hairline gaps (e.g. when using an example wrap as the mask)
        mask = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    out.putalpha(mask)                           # clip to panel shapes
    out = Image.composite(out, Image.new('RGBA', tpl.size, (255, 255, 255, 0)), mask.point(lambda v: 255 if v else 0))
    if a.keep_lines:
        lines = tpl.convert('L').point(lambda v: 255 if v < 80 else 0)
        out.paste((0, 0, 0, 255), mask=Image.composite(lines, Image.new('L', tpl.size), tpl.getchannel('A')))

    os.makedirs(a.outdir, exist_ok=True)
    path = os.path.join(a.outdir, a.name + '.png')
    for colors in (None, 256, 128, 64):           # shrink until <= 1 MB
        buf = io.BytesIO()
        img = out if colors is None else out.quantize(colors, method=Image.FASTOCTREE)
        img.save(buf, 'PNG', optimize=True)
        if buf.tell() <= 1_000_000: break
    else:
        sys.exit('Could not get under 1 MB; try a simpler image.')
    open(path, 'wb').write(buf.getvalue())
    print(f'{path}: {out.size[0]}x{out.size[1]}, {buf.tell()/1024:.0f} KB  OK')

if __name__ == '__main__':
    main()
