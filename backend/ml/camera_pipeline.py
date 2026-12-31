"""
DHASA AI - Camera Recognition Intelligence Pipeline
1. Image quality validation (resolution, blur/Laplacian variance, brightness/exposure)
2. Non-food / human face / blank background rejection
3. Top-K candidate extraction & uncertainty detection
"""
from typing import Dict, List, Optional, Tuple
import io
import cv2
import numpy as np
from PIL import Image, ImageOps

NON_FOOD_KEYWORDS = {
    "person", "man", "woman", "boy", "girl", "face", "human", "hand", "finger",
    "selfie", "portrait", "wall", "floor", "ceiling", "table", "desk", "chair",
    "laptop", "computer", "keyboard", "mouse", "phone", "mobile", "screen",
    "monitor", "car", "vehicle", "building", "sky", "tree", "paper", "book",
    "cloth", "shirt", "shoe", "bag", "empty plate", "blank", "background",
}

UNCERTAINTY_MESSAGE = "Food identification uncertain. Please capture another image or select the correct food."


def validate_image_quality(image_bytes: bytes) -> Dict:
    """
    Validate image decodability, resolution, blurriness, and exposure.
    Returns: {"ok": bool, "reason": Optional[str], "metrics": dict}
    """
    try:
        pil_img = Image.open(io.BytesIO(image_bytes))
        pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
    except Exception:
        return {"ok": False, "reason": "Corrupted or unreadable image file.", "metrics": {}}

    w, h = pil_img.size
    if w < 120 or h < 120:
        return {
            "ok": False,
            "reason": f"Image resolution too low ({w}x{h}). Please capture a clearer photo.",
            "metrics": {"width": w, "height": h},
        }

    rgb = np.array(pil_img)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    metrics = {
        "width": w,
        "height": h,
        "blur_variance": round(blur_score, 2),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
    }

    if blur_score < 20.0:
        return {
            "ok": False,
            "reason": "Image is too blurry. Please hold the camera steady and refocus on the food.",
            "metrics": metrics,
        }
    if brightness < 22.0:
        return {
            "ok": False,
            "reason": "Image is too dark. Please capture in better lighting.",
            "metrics": metrics,
        }
    if brightness > 246.0:
        return {
            "ok": False,
            "reason": "Image is overexposed/washed out. Please reduce glare.",
            "metrics": metrics,
        }
    if contrast < 10.0:
        return {
            "ok": False,
            "reason": "No distinct food object detected (image appears blank or uniform).",
            "metrics": metrics,
        }

    return {"ok": True, "reason": None, "metrics": metrics}


def detect_non_food_subject(image_bytes: bytes) -> Optional[str]:
    """
    Detect if the image primarily shows a human face rather than food.
    Returns a rejection reason string if non-food is detected, else None.
    """
    try:
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        rgb = np.array(pil_img)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        h, w = gray.shape
        img_area = float(h * w)

        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        face_cascade = cv2.CascadeClassifier(cascade_path)
        if not face_cascade.empty():
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(48, 48))
            for (_, _, fw, fh) in faces:
                if (fw * fh) / img_area >= 0.08:
                    return "Human face detected. Please point the camera at food, not a person."
    except Exception:
        pass
    return None


def is_non_food_label(label: str) -> bool:
    low = (label or "").strip().lower()
    if not low:
        return True
    return any(kw in low for kw in NON_FOOD_KEYWORDS)


def evaluate_prediction_uncertainty(
    candidates: List[Dict],
    confidence_threshold: float = 0.65,
    margin_threshold: float = 0.08,
) -> Tuple[bool, Optional[str]]:
    """
    Determine whether top-K predictions are reliable or uncertain.
    """
    if not candidates:
        return True, UNCERTAINTY_MESSAGE

    top1 = float(candidates[0].get("confidence", 0.0))
    if top1 < confidence_threshold:
        return True, UNCERTAINTY_MESSAGE

    if len(candidates) > 1:
        top2 = float(candidates[1].get("confidence", 0.0))
        if (top1 - top2) < margin_threshold and top1 < 0.80:
            return True, UNCERTAINTY_MESSAGE

    return False, None
