# VisionGuard — Industrial Defect Inspection

VisionGuard inspects product photos for manufacturing defects. Upload an image, choose the product,
and it returns **PASS** or **REJECT**, marks the defect on the image, measures how much of the
product is affected (**Minor** / **Severe**), and saves everything with a downloadable PDF report.

It is trained on the [MVTec AD](https://www.mvtec.com/company/research/datasets/mvtec-ad) dataset
(15 products: bottle, cable, capsule, carpet, grid, hazelnut, leather, metal nut, pill, screw, tile,
toothbrush, transistor, wood, zipper).

## How it works

```
photo + selected product
        │
        ▼
1. Product classifier (YOLO11s-cls)      → is this really the selected product?
        │  no → "product mismatch", stop
        ▼
2. Inspection area                       → which pixels belong to the product (not background)
        ▼
3. Defect segmentation (YOLOv8s-seg)     → pixel mask of every defect
        ▼
4. Decision
   • any defect found          → REJECT, otherwise PASS
   • defect < 5 % of product   → Minor,  otherwise Severe
        ▼
5. Saved to SQLite + images + PDF report (optional email)
```

The defect model is trained in two stages: normal training from COCO-pretrained YOLOv8s-seg, then a
fine-tune with stronger lighting / colour augmentation so it copes with different factory lighting.
The PASS/REJECT confidence threshold is chosen on the **validation** set (recall ≥ 95 %, best F1)
and then checked once on the untouched **test** set.

## Results

Measured on the held-out **test** set (378 images: 189 defective, 189 good), which was never used for
training or for choosing the threshold. Full outputs: `notebooks/visionguard_training_results.ipynb`.

| Model | Metric | Result |
|---|---|---|
| Defect model (YOLOv8s-seg) | Mask mAP50 | 0.844 |
| | PASS / REJECT accuracy | **95.5 %** |
| | Defect recall (defects caught) | 95.2 % |
| | Specificity (good products passed) | 95.8 % |
| | Decision threshold (chosen on validation) | 0.09 |
| Defect size estimate | Mean error vs. ground-truth masks (detected defects) | 1.0 percentage points |
| | Correlation with ground truth (detected defects) | 0.99 |
| Product classifier (YOLO11s-cls) | Accuracy (817 test images) | 100 % |

## Project structure

```
visionguard/
├── notebooks/
│   ├── visionguard_training.ipynb          # dataset, training, evaluation (runs on Kaggle)
│   └── visionguard_training_results.ipynb  # the same notebook with all outputs from the Kaggle run
├── backend/                         # FastAPI
│   ├── app/
│   │   ├── main.py                  # API endpoints
│   │   ├── inspection.py            # classifier + inspection area + defect model + decision
│   │   ├── database.py              # SQLite
│   │   ├── reports.py               # PDF report
│   │   ├── emailer.py               # optional email
│   │   └── config.py                # paths, thresholds, categories
│   ├── models/                      # trained models + calibrated thresholds
│   ├── smoke_test.py                # end-to-end test on sample_images/
│   └── requirements.txt
├── sample_images/                   # MVTec test images to try the app with
└── frontend/                        # React + Vite
    └── src/
        ├── pages/                   # Inspect, History, InspectionDetail, Dashboard
        ├── InspectionResult.jsx
        └── api.js
```

## Windows quick start

One-time setup (needs Python 3.10–3.12 and Node.js):

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python -m pip install -r requirements.txt
cd ..\frontend
npm install
```

After that, double-click **`start.bat`**. It opens the backend and frontend in two windows and then
the app in your browser. Close those two windows to stop it.

## 1. Train the models (Kaggle) — optional

The trained models are already included in `backend/models/`, so you can skip this step and go
straight to running the app. To retrain them yourself:

1. Upload `notebooks/visionguard_training.ipynb` to Kaggle.
2. Add the dataset **ipythonx/mvtec-ad**, turn on **GPU T4 x2** and **Internet**.
3. **Save & Run All**. It takes about 1.5–2 hours.
4. From the notebook **Output** download these files into `backend/models/`:
   - `visionguard_defect.pt`
   - `visionguard_classifier.pt`
   - `visionguard_settings.json`

## 2. Run the backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # optional: email settings, GPU
uvicorn app.main:app --reload
```

API docs: <http://localhost:8000/docs>

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Models loaded? email enabled? thresholds |
| GET | `/api/categories` | The 15 products |
| POST | `/api/inspections` | Inspect an image (`image` file + `category`) |
| GET | `/api/inspections` | History (`limit`, `decision`, `category` filters) |
| GET | `/api/inspections/{id}` | One inspection |
| GET | `/api/inspections/{id}/report` | PDF report |
| POST | `/api/inspections/{id}/email` | Email the PDF (`{"email": "..."}`) |
| GET | `/api/dashboard` | Statistics for the dashboard |

## 3. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The dev server forwards `/api` and `/images` to the backend on port 8000.

Test images for each product are in `sample_images/` (e.g. `hazelnut_crack.png` → choose **Hazelnut**).

## Quick check

With the backend dependencies installed, run an end-to-end test on the sample images:

```bash
cd backend
python smoke_test.py
```

## Email reports (optional)

Fill in `backend/.env`:

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=you@gmail.com
```

For Gmail, create an **App Password** (Google Account → Security → App passwords).

## Limitations

- Trained only on the 15 MVTec AD products; other products are rejected by the product check.
- MVTec photos are taken in a controlled setup. Real factory photos with very different backgrounds,
  angles or lighting may need extra training data.
- Inspection areas for cable and transistor use fixed shapes that assume the product is centred,
  like in MVTec.
