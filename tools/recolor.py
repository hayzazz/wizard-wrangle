"""Player-two colours: the same hue remap the game's shader applies (used here for previews and icons)."""
import numpy as np, cv2

def p2(rgba):
    bgr = rgba[..., :3].astype(np.float32) / 255
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)           # h in degrees 0..360
    h, s = hsv[..., 0] / 360, hsv[..., 1]
    band = np.clip((h - 0.47) / 0.03, 0, 1) * np.clip((0.76 - h) / 0.03, 0, 1) * np.clip((s - 0.30) / 0.15, 0, 1)
    nh = np.mod(0.99 - (h - 0.625) * 1.2, 1.0)
    hsv2 = hsv.copy(); hsv2[..., 0] = nh * 360
    new = cv2.cvtColor(hsv2, cv2.COLOR_HSV2BGR)
    out = rgba.copy()
    out[..., :3] = np.clip((bgr * (1 - band[..., None]) + new * band[..., None]) * 255, 0, 255).astype(np.uint8)
    return out

def outline(rgba, color=(34, 16, 24), strength=0.85, width=2):
    """Dark rim so sprites read against a busy floor. color is BGR."""
    a = rgba[..., 3].astype(np.float32) / 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width * 2 + 1, width * 2 + 1))
    ring = cv2.GaussianBlur(cv2.dilate(a, k), (3, 3), 0.6) * strength
    oa = a + ring * (1 - a)
    col = (rgba[..., :3].astype(np.float32) * a[..., None] + np.array(color, np.float32) * (ring * (1 - a))[..., None])
    col = col / np.maximum(oa, 1e-4)[..., None]
    return np.dstack([np.clip(col, 0, 255), np.clip(oa * 255, 0, 255)]).astype(np.uint8)
