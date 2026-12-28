import os, tempfile
"""Contact sheet of chosen frames, to check poses before the long render."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, bpy
from lib import *
from wizard import Wizard
from anims import ANIMS, sample
names, d, out = sys.argv[1].split(','), int(sys.argv[2]), sys.argv[3]
sc = reset(samples=8, size=160, denoise=True, threads=2)
camera(sc, 4.6, 1.60); std_lights(sc)
w = Wizard()
rows = []
for name in names:
    n = ANIMS[name][1]
    cells = []
    for i in range(10):
        if i < n:
            w.apply(sample(name, i), d)
            render(os.path.join(tempfile.gettempdir(), 't.png'))
            im = cv2.imread(os.path.join(tempfile.gettempdir(), 't.png'), cv2.IMREAD_UNCHANGED)
        else:
            im = np.zeros((160, 160, 4), np.uint8)
        a = im[..., 3:].astype(np.float32) / 255
        cell = (im[..., :3] * a + np.array((70, 55, 50)) * (1 - a)).astype(np.uint8)
        cv2.rectangle(cell, (0, 0), (159, 159), (100, 80, 70), 1)
        cv2.putText(cell, f'{name} {i}', (4, 154), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (220, 220, 220), 1, cv2.LINE_AA)
        cells.append(cell)
    rows.append(np.hstack(cells))
cv2.imwrite(out, np.vstack(rows))
