#!/usr/bin/env python3
"""Scale the saturation of a palette while keeping each colour's luminance fixed.
k<1 greys it out, k>1 makes it more vivid. Prints the new comma-separated palette.

Usage: python3 resaturate.py "#121a2c,#1e2d4a,..." 1.6
"""
import sys
def lin(v): v /= 255; return v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4
def srgb(v): v = min(max(v, 0), 1); v = 12.92*v if v <= 0.0031308 else 1.055*v**(1/2.4)-0.055; return round(v*255)
def resat(h, k):
    h = h.strip().lstrip('#'); rgb = [lin(int(h[i:i+2], 16)) for i in (0, 2, 4)]
    Y = 0.2126*rgb[0] + 0.7152*rgb[1] + 0.0722*rgb[2]
    new = [Y + k*(c - Y) for c in rgb]
    # if a channel would clip, shrink k for this colour so luminance stays exact
    if min(new) < 0 or max(new) > 1:
        lim = min([(0 - Y)/(c - Y) if c < Y else (1 - Y)/(c - Y) for c in rgb if c != Y] + [k])
        new = [Y + lim*(c - Y) for c in rgb]
    return '#%02x%02x%02x' % tuple(srgb(c) for c in new)
pal, k = sys.argv[1].split(','), float(sys.argv[2])
print(','.join(resat(c, k) for c in pal))
