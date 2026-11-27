"""Quick end-to-end check of the API using the images in ../sample_images.

Run from the backend folder:  python smoke_test.py
Inspections it creates are saved to the history like normal ones.
"""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

SAMPLES = Path(__file__).resolve().parent.parent / "sample_images"
CASES = [
    ("hazelnut_crack", "hazelnut", "REJECT"),
    ("hazelnut_good", "hazelnut", "PASS"),
    ("bottle_broken_large", "bottle", "REJECT"),
    ("bottle_good", "bottle", "PASS"),
    ("pill_crack", "pill", "REJECT"),
    ("screw_good", "screw", "PASS"),
]

with TestClient(app) as client:
    health = client.get("/api/health").json()
    print("Models loaded:", health["defect_model"] and health["classifier_model"])

    failures = 0
    for name, category, expected in CASES:
        image = (SAMPLES / f"{name}.png").read_bytes()
        result = client.post("/api/inspections", data={"category": category},
                             files={"image": (f"{name}.png", image, "image/png")}).json()
        decision = result.get("inspection", {}).get("decision", result.get("status"))
        ok = decision == expected
        failures += not ok
        print(f"{'OK ' if ok else 'BAD'} {name:22} expected {expected:6} got {decision}")

    mismatch = client.post("/api/inspections", data={"category": "carpet"},
                           files={"image": ("x.png", (SAMPLES / "hazelnut_good.png").read_bytes(), "image/png")}).json()
    print("Product check catches wrong product:", mismatch["status"] == "PRODUCT_MISMATCH")
    print("All good" if failures == 0 else f"{failures} unexpected result(s)")
