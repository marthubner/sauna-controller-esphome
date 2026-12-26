# Makes copies of Inter with tabular (equal-width) digits as the default glyphs, so changing numbers
# (clock, temperatures, times) do not shift the text around them. LVGL fonts cannot switch on the OpenType
# 'tnum' feature, so the substitution is baked into the character map.
# Source: the Google Fonts Inter files that ESPHome downloaded to its font cache.
import os
import sys
from fontTools.ttLib import TTFont
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/.esb/font')
for w in (300, 500, 600, 700, 800):
    f = TTFont(f'{SRC}/Inter@{w}@False@v1.ttf')
    gsub = f['GSUB'].table; sub = {}
    for fr in gsub.FeatureList.FeatureRecord:
        if fr.FeatureTag != 'tnum': continue
        for li in fr.Feature.LookupListIndex:
            for st in gsub.LookupList.Lookup[li].SubTable:
                st = getattr(st, 'ExtSubTable', st)
                sub.update(getattr(st, 'mapping', {}) or {})
    for t in f['cmap'].tables:
        for cp, g in list(t.cmap.items()):
            if g in sub: t.cmap[cp] = sub[g]
    f.save(f'Inter-{w}-tnum.ttf')
    hm = f['hmtx']; cm = f.getBestCmap()
    print(w, len(sub), sorted({hm[cm[ord(c)]][0] for c in '0123456789'}))
