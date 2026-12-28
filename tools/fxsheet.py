"""Contact sheet: one row per effect, a few frames/directions each."""
import sys, os, glob, numpy as np, cv2
d, out, names = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
rows, W, H = [], 8, 170
for n in names:
    files = sorted(glob.glob(f'{d}/{n}_[0-9][0-9]_[0-9][0-9].png')) or sorted(glob.glob(f'{d}/{n}*.png'))
    if not files: continue
    pick = files if len(files) <= W else [files[int(i * (len(files) - 1) / (W - 1))] for i in range(W)]
    cells = []
    for i in range(W):
        cell = np.zeros((H, H, 3), np.uint8); cell[:] = (68, 52, 46)
        if i < len(pick):
            im = cv2.imread(pick[i], cv2.IMREAD_UNCHANGED)
            h, w = im.shape[:2]; s = min(1.0, H / max(h, w))
            im = cv2.resize(im, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
            h, w = im.shape[:2]; y, x = (H - h) // 2, (H - w) // 2
            a = im[..., 3:].astype(np.float32) / 255
            cell[y:y+h, x:x+w] = (im[..., :3] * a + cell[y:y+h, x:x+w] * (1 - a)).astype(np.uint8)
        cv2.rectangle(cell, (0, 0), (H - 1, H - 1), (110, 90, 80), 1)
        cv2.putText(cell, n, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (230, 230, 230), 1, cv2.LINE_AA)
        cells.append(cell)
    rows.append(np.hstack(cells))
cv2.imwrite(out, np.vstack(rows))
