"""Single-photo cargo hazard check for nearby road users (riders). Photo -> vision model -> SAFE/WARNING/CRITICAL."""
import base64, json, os, re
import cv2, numpy as np, requests

MODEL = os.environ.get("SLSAS_MODEL", "claude-sonnet-5-5")
RANK = {"SAFE": 0, "WARNING": 1, "CRITICAL": 2}
CHECKLIST = [  # (key, text, points)
    ("fall", "Something is falling, or has already fallen, from the lorry", 3),
    ("lean", "The load is leaning or tilted to one side", 2),
    ("over", "The load sticks out or hangs over the sides or back", 2),
    ("rope", "Ropes, straps or the tarp look loose, torn or flapping", 1),
    ("high", "The load is stacked very high or looks unbalanced", 1),
    ("loose", "Loose items are bouncing or shifting on the bed", 1)]

PROMPT = """You are a road-safety assistant. A road user took ONE photo of a heavy goods vehicle's cargo.
Judge only what is visible. Reply with ONLY this JSON, no other text:
{"vehicle_and_cargo_visible": true,
 "checks": {"leaning_or_tilted_load": "yes|no|unclear", "load_overhanging": "yes|no|unclear",
            "loose_or_hanging_items": "yes|no|unclear", "ropes_or_tarp_loose": "yes|no|unclear",
            "stacked_too_high_or_unbalanced": "yes|no|unclear", "items_falling_or_fallen": "yes|no|unclear"},
 "status": "SAFE|WARNING|CRITICAL|UNCLEAR",
 "reasons": ["short plain-language reasons"], "confidence": 0.0}
Rules: CRITICAL if items are falling or have fallen, or the load is clearly leaning, shifting or hanging off.
WARNING for one clear sign of poor securing or unusual stacking. SAFE only if the load looks secured and balanced.
UNCLEAR if the photo does not show a loaded vehicle or is too dark or blurry. One photo can never prove safety."""

def checklist_status(flags):
    score = sum(p for k, _, p in CHECKLIST if flags.get(k))
    return "CRITICAL" if score >= 3 else "WARNING" if score >= 1 else "SAFE"

def prep(img_bytes, max_side=1024):
    img = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not read the image")
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)))
    return base64.b64encode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])[1]).decode()

def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    d = json.loads(m.group(0)) if m else {}
    if d.get("status") not in ("SAFE", "WARNING", "CRITICAL", "UNCLEAR"):
        d["status"] = "UNCLEAR"
    d.setdefault("reasons", []); d.setdefault("confidence", 0.0); d.setdefault("checks", {})
    return d

def ask(img_bytes, api_key):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": MODEL, "max_tokens": 500, "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": prep(img_bytes)}},
            {"type": "text", "text": PROMPT}]}]})
    r.raise_for_status()
    return parse(r.json()["content"][0]["text"])

def combine(ai_status, checklist):
    """Final = the more serious of the AI photo result and the rider's checklist. UNCLEAR AI never lowers it."""
    return max([checklist] + ([ai_status] if ai_status in RANK else []), key=RANK.get)
