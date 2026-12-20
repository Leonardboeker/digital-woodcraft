# Writes the ArUco DICT_4X4_50 bit patterns (6 x 6 cells incl. the black border) to marker_bits.json,
# so the Rhino scripts (no OpenCV there) can draw real, detectable markers. Needs opencv-contrib-python < 5.
import json
import os

import cv2

d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
bits = {}
for mid in range(50):
    img = cv2.aruco.generateImageMarker(d, mid, 6)          # 6 px = 6 cells: 1 border + 4 data + 1 border
    bits[mid] = [[1 if img[r, c] > 127 else 0 for c in range(6)] for r in range(6)]   # 1 = white cell
    assert all(bits[mid][0][c] == 0 and bits[mid][5][c] == 0 and bits[mid][c][0] == 0 and bits[mid][c][5] == 0
               for c in range(6)), "border must be black"
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "marker_bits.json")
json.dump(bits, open(out, "w"), indent=0)
print("ok", len(bits), out)
