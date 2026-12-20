"""Simulated cargo camera (OpenCV). Renders a rear view, tracks cargo vs reference image."""
import cv2, numpy as np

W, H = 320, 240
CW, CH = 160, 90          # cargo size in pixels
X0, Y0 = (W - CW) // 2, 100

def render(shift_pct=0.0, direction=1, rot_deg=0.0, noise=6, rng=None):
    rng = rng or np.random.default_rng()
    img = np.full((H, W, 3), (70, 70, 70), np.uint8)
    cv2.rectangle(img, (20, 190), (300, 215), (40, 40, 40), -1)       # lorry bed
    dx = int(direction * shift_pct / 100 * CW)
    box = cv2.boxPoints(((X0 + CW / 2 + dx, Y0 + CH / 2), (CW, CH), rot_deg)).astype(np.int32)
    cv2.fillPoly(img, [box], (30, 140, 230))                          # orange cargo
    img = img.astype(np.int16) + rng.normal(0, noise, img.shape).astype(np.int16)
    return np.clip(img, 0, 255).astype(np.uint8)

def _cargo(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (5, 120, 120), (25, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    return max(cs, key=cv2.contourArea)

REF = render(noise=0)
_REF_C = _cargo(REF)
_M = cv2.moments(_REF_C)
REF_CX = _M["m10"] / _M["m00"]
REF_AREA = cv2.contourArea(_REF_C)

def analyse(img):
    """Returns (shift_pct, confidence, annotated_image)."""
    out = img.copy()
    cv2.rectangle(out, (X0, Y0), (X0 + CW, Y0 + CH), (0, 255, 0), 1)  # reference boundary
    c = _cargo(img)
    if c is None or cv2.contourArea(c) < 0.3 * REF_AREA:
        return 0.0, 0.0, out                                           # cargo not found -> low conf
    m = cv2.moments(c)
    cx = m["m10"] / m["m00"]
    shift = abs(cx - REF_CX) / CW * 100
    a = cv2.contourArea(c)
    conf = float(min(a, REF_AREA) / max(a, REF_AREA))
    x, y, w, h = cv2.boundingRect(c)
    col = (0, 0, 255) if shift >= 10 else (0, 255, 255) if shift >= 5 else (0, 255, 0)
    cv2.rectangle(out, (x, y), (x + w, y + h), col, 2)
    return float(shift), conf, out
