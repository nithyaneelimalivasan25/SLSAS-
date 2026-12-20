"""Real-camera cargo tracking. Same output as camera_sim.analyse(): (shift_pct, confidence, annotated).
Stick a brightly coloured marker (tape/sticker/painted block) on the cargo and track it by colour."""
import cv2, numpy as np

PRESETS = {  # OpenCV HSV ranges (H 0-179)
    "Orange": ((5, 120, 120), (25, 255, 255)),
    "Yellow": ((25, 100, 100), (35, 255, 255)),
    "Green":  ((40, 80, 80),   (80, 255, 255)),
    "Blue":   ((100, 100, 80), (130, 255, 255)),
}

def find_marker(img, color="Orange"):
    lo, hi = PRESETS[color]
    hsv = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, lo, hi)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    area = cv2.contourArea(c)
    if area < 0.002 * img.shape[0] * img.shape[1]:      # too small: noise, rope, background speck
        return None
    hull = cv2.contourArea(cv2.convexHull(c))
    if hull == 0 or area / hull < 0.8:                  # not a solid compact patch (e.g. twine, foliage)
        return None
    M = cv2.moments(c)
    x, y, w, h = cv2.boundingRect(c)
    return dict(cx=M["m10"] / M["m00"], cy=M["m01"] / M["m00"], area=cv2.contourArea(c), w=w, box=(x, y, w, h))

def analyse_real(ref_img, img, color="Orange"):
    """Compare current frame with the reference photo (cargo in its correct place)."""
    out = img.copy()
    ref, cur = find_marker(ref_img, color), find_marker(img, color)
    if ref is None:
        raise ValueError("No solid coloured marker found in the REFERENCE photo. Stick a bright tape/sticker on the cargo, "
                         "choose its colour, and make sure it is large and clearly visible.")
    x, y, w, h = ref["box"]
    cv2.rectangle(out, (x, y), (x + w, y + h), (0, 255, 0), 2)         # reference position
    if cur is None:
        return 0.0, 0.0, out                                            # not found -> low confidence
    shift = abs(cur["cx"] - ref["cx"]) / ref["w"] * 100
    conf = float(min(cur["area"], ref["area"]) / max(cur["area"], ref["area"]))
    x, y, w, h = cur["box"]
    col = (0, 0, 255) if shift >= 10 else (0, 255, 255) if shift >= 5 else (0, 255, 0)
    cv2.rectangle(out, (x, y), (x + w, y + h), col, 2)
    return float(shift), conf, out

def grab_frame(source=0):
    """One frame from a webcam index (0) or a video file path."""
    cap = cv2.VideoCapture(source)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError("Could not read from camera/video")
    return frame
