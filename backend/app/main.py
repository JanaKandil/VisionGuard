"""VisionGuard API."""

from contextlib import asynccontextmanager

import cv2
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr

from . import database
from .config import (
    ALLOWED_ORIGINS,
    CATEGORIES,
    CLASSIFIER_MODEL_PATH,
    DEFECT_MODEL_PATH,
    IMAGES_DIR,
    SETTINGS,
)
from .emailer import email_enabled, send_report
from .inspection import classify_product, decode_image, inspect_defects
from .reports import build_report

MAX_UPLOAD_BYTES = 15 * 1024 * 1024


@asynccontextmanager
async def lifespan(_app: FastAPI):
    database.init_db()
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="VisionGuard API", description="Industrial defect inspection", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["*"], allow_headers=["*"])

IMAGES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")


def _get_or_404(inspection_id: int) -> dict:
    inspection = database.get_inspection(inspection_id)
    if inspection is None:
        raise HTTPException(404, "Inspection not found.")
    return inspection


# ---------------------------------------------------------------------------
# Info
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "defect_model": DEFECT_MODEL_PATH.exists(),
        "classifier_model": CLASSIFIER_MODEL_PATH.exists(),
        "email": email_enabled(),
        "settings": SETTINGS,
    }


@app.get("/api/categories")
def categories():
    return [{"id": key, "name": name} for key, name in CATEGORIES.items()]


# ---------------------------------------------------------------------------
# Inspections
# ---------------------------------------------------------------------------

@app.post("/api/inspections")
async def create_inspection(image: UploadFile = File(...), category: str = Form(...)):
    if category not in CATEGORIES:
        raise HTTPException(400, f"Unknown product category: {category}")
    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(400, "The uploaded image is empty.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image is larger than 15 MB.")

    try:
        bgr = decode_image(image_bytes)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error

    # Step 1: make sure the photo really shows the selected product
    product = await run_in_threadpool(classify_product, bgr)
    if product["predicted_category"] != category:
        return {
            "status": "PRODUCT_MISMATCH",
            "selected_category": category,
            "product": product,
        }

    # Step 2: find and measure defects
    measurements, result_image = await run_in_threadpool(inspect_defects, bgr, category)

    # Step 3: store the result and both images
    record = database.save_inspection({
        "category": category,
        "predicted_category": product["predicted_category"],
        "product_confidence": product["confidence"],
        **measurements,
    })
    original_name = f"{record['code']}_original.png"
    result_name = f"{record['code']}_result.png"
    cv2.imwrite(str(IMAGES_DIR / original_name), bgr)
    cv2.imwrite(str(IMAGES_DIR / result_name), result_image)
    database.update_images(record["id"], original_name, result_name)

    return {"status": "COMPLETED", "inspection": database.get_inspection(record["id"]), "product": product}


@app.get("/api/inspections")
def list_inspections(limit: int = 200, decision: str | None = None, category: str | None = None):
    return database.list_inspections(limit=limit, decision=decision, category=category)


@app.get("/api/inspections/{inspection_id}")
def get_inspection(inspection_id: int):
    return _get_or_404(inspection_id)


@app.get("/api/inspections/{inspection_id}/report")
def download_report(inspection_id: int):
    inspection = _get_or_404(inspection_id)
    filename = f"VisionGuard_{inspection['code']}.pdf"
    return StreamingResponse(build_report(inspection), media_type="application/pdf",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})


class EmailRequest(BaseModel):
    email: EmailStr


@app.post("/api/inspections/{inspection_id}/email")
def email_report(inspection_id: int, request: EmailRequest):
    if not email_enabled():
        raise HTTPException(503, "Email is not configured. Add SMTP settings to backend/.env.")
    inspection = _get_or_404(inspection_id)
    try:
        send_report(request.email, inspection, build_report(inspection).getvalue())
    except Exception as error:  # SMTP errors vary a lot; report them to the user
        raise HTTPException(502, f"Could not send email: {error}") from error
    return {"sent_to": request.email}


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.get("/api/dashboard")
def dashboard():
    return database.dashboard_stats()
