"""Trim the white margins of the Rhino captures in ../images (keeps a small border); the part numbers of
guide_labels.json (capture_guide.py) move with the crop.
Run after the capture scripts:  python crop_images.py [pattern]"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")
LBL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide_labels.json")
labels = json.load(open(LBL, encoding="utf-8")) if os.path.exists(LBL) else {}
pattern = sys.argv[1] if len(sys.argv) > 1 else "*.png"
for fn in sorted(glob.glob(os.path.join(IMG, pattern))):
    im = Image.open(fn).convert("RGB")
    a = np.asarray(im).astype(int)
    ink = (np.abs(a - a[0, 0]).sum(axis=2) > 24)          # differs from the corner (background) colour
    ys, xs = np.nonzero(ink)
    if len(xs) == 0:
        continue
    pad = int(0.035 * max(xs.max() - xs.min(), ys.max() - ys.min()))   # from the content: re-runs change nothing
    box = tuple(int(v) for v in (max(0, xs.min() - pad), max(0, ys.min() - pad), min(im.width, xs.max() + pad + 1),
                                 min(im.height, ys.max() + pad + 1)))
    if box != (0, 0, im.width, im.height):
        im.crop(box).save(fn)
        print(os.path.basename(fn), im.size, "->", (box[2] - box[0], box[3] - box[1]))
        e = labels.get(os.path.splitext(os.path.basename(fn))[0])
        if e:
            assert e["size"] == list(im.size), "labels and image differ in size: capture the image again"
            e["size"] = [box[2] - box[0], box[3] - box[1]]
            for lab in e["labels"]:
                lab[1], lab[2] = round(lab[1] - box[0], 1), round(lab[2] - box[1], 1)
if labels:
    txt = json.dumps(labels, indent=1)          # serialise first, so a failure cannot leave half a file
    open(LBL, "w", encoding="utf-8").write(txt)
