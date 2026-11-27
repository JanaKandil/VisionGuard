# Models

Produced by the training notebook (`notebooks/visionguard_training.ipynb`, Kaggle output folder
`/kaggle/working/`). To use newly trained models, replace these files with the new ones.

| File | What it is |
|---|---|
| `visionguard_defect.pt` | Defect segmentation model (YOLOv8s-seg) |
| `visionguard_classifier.pt` | Product classifier (YOLO11s-cls, 15 classes) |
| `visionguard_settings.json` | Decision thresholds calibrated on the validation set |
