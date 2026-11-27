"""Defect inspection: product classification, inspection area, defect segmentation, decision.

The logic here is the same as the training notebook, so results match what was evaluated there.
"""

from functools import lru_cache

import cv2
import numpy as np
from ultralytics import YOLO

from .config import (
    CATEGORIES,
    CLASSIFIER_IMAGE_SIZE,
    CLASSIFIER_MODEL_PATH,
    DEFECT_MODEL_PATH,
    DEVICE,
    FULL_SURFACE,
    SETTINGS,
)


# ---------------------------------------------------------------------------
# Models (loaded once, on first use)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def defect_model() -> YOLO:
    if not DEFECT_MODEL_PATH.exists():
        raise FileNotFoundError(f"Defect model not found: {DEFECT_MODEL_PATH}")
    return YOLO(str(DEFECT_MODEL_PATH))


@lru_cache(maxsize=1)
def classifier_model() -> YOLO:
    if not CLASSIFIER_MODEL_PATH.exists():
        raise FileNotFoundError(f"Classifier model not found: {CLASSIFIER_MODEL_PATH}")
    return YOLO(str(CLASSIFIER_MODEL_PATH))


def decode_image(image_bytes: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("The uploaded file is not a readable image.")
    return image


# ---------------------------------------------------------------------------
# Product classification
# ---------------------------------------------------------------------------

def classify_product(image: np.ndarray) -> dict:
    model = classifier_model()
    probs = model.predict(image, imgsz=CLASSIFIER_IMAGE_SIZE, device=DEVICE, verbose=False)[0].probs
    scores = probs.data.cpu().numpy()
    top3 = [
        {"category": model.names[int(i)], "confidence": round(float(scores[int(i)]) * 100, 2)}
        for i in probs.top5[:3]
    ]
    return {
        "predicted_category": model.names[int(probs.top1)],
        "confidence": round(float(probs.top1conf) * 100, 2),
        "top3": top3,
    }


# ---------------------------------------------------------------------------
# Inspection area (where on the image the product is)
# ---------------------------------------------------------------------------

def _largest_component(mask):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    if n <= 1:
        return mask.astype(np.uint8)
    return (labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)


def _fill_external_contours(mask):
    contours, _ = cv2.findContours((mask * 255).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(mask, dtype=np.uint8)
    cv2.drawContours(filled, contours, -1, 1, thickness=cv2.FILLED)
    return filled


def _border_foreground_mask(image):
    """Foreground = pixels whose colour differs from the median border (background) colour."""
    h, w = image.shape[:2]
    b = max(10, int(min(h, w) * 0.04))
    border = np.concatenate([
        image[:b].reshape(-1, 3), image[-b:].reshape(-1, 3),
        image[:, :b].reshape(-1, 3), image[:, -b:].reshape(-1, 3),
    ])
    background = np.median(border, axis=0).astype(np.float32)
    distance = np.linalg.norm(image.astype(np.float32) - background, axis=2)
    distance = cv2.normalize(distance, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(distance, 0, 1, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    return mask.astype(np.uint8)


def _cable_mask(image):
    h, w = image.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.circle(mask, (w // 2, h // 2), int(min(h, w) * 0.39), 1, -1)
    return mask


def _transistor_mask(image):
    h, w = image.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)

    def pt(x, y):
        return [int(x * w), int(y * h)]

    cv2.rectangle(mask, tuple(pt(0.285, 0.235)), tuple(pt(0.715, 0.615)), 1, -1)  # body
    leads = [
        [pt(0.300, 0.570), pt(0.405, 0.570), pt(0.390, 0.720), pt(0.335, 0.900), pt(0.255, 0.900), pt(0.315, 0.700)],
        [pt(0.445, 0.570), pt(0.555, 0.570), pt(0.555, 0.910), pt(0.445, 0.910)],
        [pt(0.595, 0.570), pt(0.700, 0.570), pt(0.685, 0.700), pt(0.745, 0.900), pt(0.665, 0.900), pt(0.610, 0.720)],
    ]
    for lead in leads:
        cv2.fillPoly(mask, [np.array(lead, dtype=np.int32)], 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)


def inspection_area(image: np.ndarray, category: str) -> np.ndarray:
    """Boolean mask of the pixels that belong to the product."""
    h, w = image.shape[:2]
    if category in FULL_SURFACE:
        mask = np.ones((h, w), dtype=np.uint8)
    elif category == "cable":
        mask = _cable_mask(image)
    elif category == "transistor":
        mask = _transistor_mask(image)
    elif category == "screw":
        mask = _border_foreground_mask(image)
    elif category in CATEGORIES:
        mask = _fill_external_contours(_largest_component(_border_foreground_mask(image)))
    else:
        raise ValueError(f"Unknown category: {category}")
    return mask > 0


# ---------------------------------------------------------------------------
# Defect inspection
# ---------------------------------------------------------------------------

def _defect_mask(result, h, w) -> np.ndarray:
    combined = np.zeros((h, w), dtype=bool)
    if len(result.boxes) and result.masks is not None:
        for mask in result.masks.data.cpu().numpy():
            if mask.shape != (h, w):
                mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
            combined |= mask > 0.5
    return combined


def _draw_result(image, defect_mask, area_mask):
    visual = image.copy()
    # Dim everything outside the inspection area
    visual[~area_mask] = (visual[~area_mask] * 0.45).astype(np.uint8)
    # Red overlay + outline on defects
    visual[defect_mask] = (0.55 * visual[defect_mask] + 0.45 * np.array([0, 0, 255])).astype(np.uint8)
    contours, _ = cv2.findContours(defect_mask.astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(visual, contours, -1, (0, 0, 255), 3)
    return visual


def inspect_defects(image: np.ndarray, category: str) -> tuple[dict, np.ndarray]:
    """Run the defect model inside the product's inspection area.

    Returns the measurements and an annotated result image (BGR).
    """
    h, w = image.shape[:2]
    area = inspection_area(image, category)

    result = defect_model().predict(
        image,
        imgsz=SETTINGS["image_size"],
        conf=SETTINGS["conf_threshold"],
        iou=SETTINGS["iou_threshold"],
        device=DEVICE,
        retina_masks=True,
        verbose=False,
    )[0]

    defects = _defect_mask(result, h, w) & area
    area_pixels = int(area.sum())
    defect_pixels = int(defects.sum())
    affected_area = defect_pixels / area_pixels * 100 if area_pixels else 0.0

    regions = len(result.boxes)
    confidences = result.boxes.conf.cpu().numpy() if regions else np.array([])

    # Detection decides PASS / REJECT; the size of the defect decides severity.
    if regions == 0:
        decision, severity = "PASS", "None"
    elif affected_area < SETTINGS["severity_threshold"]:
        decision, severity = "REJECT", "Minor"
    else:
        decision, severity = "REJECT", "Severe"

    measurements = {
        "decision": decision,
        "severity": severity,
        "defect_regions": regions,
        "max_confidence": round(float(confidences.max()) * 100, 2) if regions else 0.0,
        "affected_area": round(affected_area, 3),
        "defect_pixels": defect_pixels,
        "inspection_pixels": area_pixels,
        "image_width": w,
        "image_height": h,
    }
    return measurements, _draw_result(image, defects, area)
