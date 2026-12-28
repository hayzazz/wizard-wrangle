import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recolor import p2, outline
d, out = sys.argv[1], sys.argv[2]
def over(dst, src, x, y):
    h, w = src.shape[:2]
    a = src[..., 3:].astype(np.float32) / 255
    roi = dst[y:y+h, x:x+w]
    roi[:] = (src[..., :3] * a + roi * (1 - a)).astype(np.uint8)
names = ['right', '', '', '', 'front', '', '', '', 'left', '', '', '', 'back', '', '', '']
C, W = 224, 224 * 4
sheet = np.zeros((C * 8 + 80, W, 3), np.uint8); sheet[:] = (58, 42, 40)
y0 = 40
for row, (title, fn) in enumerate((('Player 1', lambda im: im), ('Player 2', p2))):
    cv2.putText(sheet, title, (12, y0 - 12), cv2.FONT_HERSHEY_DUPLEX, 0.8, (240, 236, 230), 1, cv2.LINE_AA)
    for i in range(16):
        im = outline(fn(cv2.imread(f'{d}/dir_{i:02d}.png', cv2.IMREAD_UNCHANGED)))
        x, y = (i % 4) * C, y0 + (i // 4) * C
        over(sheet, im, x, y)
        cv2.putText(sheet, f'{i * 22.5:g} {names[i]}', (x + 8, y + C - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (185, 170, 165), 1, cv2.LINE_AA)
    y0 += C * 4 + 40
cv2.imwrite(out, sheet)
