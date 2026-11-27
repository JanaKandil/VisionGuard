"""Paths, model settings and product categories."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

MODELS_DIR = BACKEND_DIR / "models"
DATA_DIR = BACKEND_DIR / "data"
IMAGES_DIR = DATA_DIR / "images"
DATABASE_PATH = DATA_DIR / "visionguard.db"

DEFECT_MODEL_PATH = MODELS_DIR / "visionguard_defect.pt"
CLASSIFIER_MODEL_PATH = MODELS_DIR / "visionguard_classifier.pt"
SETTINGS_PATH = MODELS_DIR / "visionguard_settings.json"

# "cpu" works everywhere; set DEVICE=0 in .env to use an NVIDIA GPU.
DEVICE = os.getenv("DEVICE", "cpu")

# Defaults are overridden by visionguard_settings.json exported from the training notebook.
_DEFAULT_SETTINGS = {
    "conf_threshold": 0.09,
    "severity_threshold": 5.0,
    "iou_threshold": 0.7,
    "image_size": 640,
}
SETTINGS = {**_DEFAULT_SETTINGS, **(json.loads(SETTINGS_PATH.read_text()) if SETTINGS_PATH.exists() else {})}

CLASSIFIER_IMAGE_SIZE = 224

CATEGORIES = {
    "bottle": "Bottle",
    "cable": "Cable",
    "capsule": "Capsule",
    "carpet": "Carpet",
    "grid": "Grid",
    "hazelnut": "Hazelnut",
    "leather": "Leather",
    "metal_nut": "Metal Nut",
    "pill": "Pill",
    "screw": "Screw",
    "tile": "Tile",
    "toothbrush": "Toothbrush",
    "transistor": "Transistor",
    "wood": "Wood",
    "zipper": "Zipper",
}

# Textures: the whole image is the product surface.
FULL_SURFACE = {"carpet", "grid", "leather", "tile", "wood", "zipper"}

# Email (optional) — leave SMTP_HOST empty to disable.
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
# Gmail shows App Passwords in groups of 4 ("abcd efgh ..."); the spaces are not part of it.
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").replace(" ", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
