# Curated Demo Media (matches the trained model's 6 classes)

- Model used: `waste_classification_yolo26n.pt` (6 classes: biodegradable, cardboard, glass, metal, paper, plastic)
- Prediction settings: conf=0.25, imgsz=640, device=cpu
- Source images: held-out dataset split(s) val, test (CC BY 4.0 — GARBAGE CLASSIFICATION 3, Roboflow / Hugging Face `keremberke/garbage-object-detection`).
- Only images where every prediction matched a ground-truth box (same class, IoU ≥ 0.5, no false positives) were kept.

## Images to upload in **Image Detection**

| # | File | Split | Detected classes (count) | Avg conf | All GT matched? |
|---|---|---|---|---|---|
| 1 | `images/demo_01_biodegradablex9.jpg` | val | biodegradable ×9 | 74% | Partial (9/13) |
| 2 | `images/demo_02_cardboardx2.jpg` | val | cardboard ×2 | 74% | Yes |
| 3 | `images/demo_03_glassx4.jpg` | val | glass ×4 | 89% | Yes |
| 4 | `images/demo_04_metalx2.jpg` | val | metal ×2 | 76% | Yes |
| 5 | `images/demo_05_paperx1.jpg` | test | paper ×1 | 89% | Yes |
| 6 | `images/demo_06_plasticx2.jpg` | test | plastic ×2 | 78% | Yes |
| 7 | `images/demo_07_biodegradablex1-glassx1.jpg` | val | biodegradable ×1, glass ×1 | 62% | Partial (2/3) |
| 8 | `images/demo_08_biodegradablex5.jpg` | val | biodegradable ×5 | 76% | Yes |
| 9 | `images/demo_09_biodegradablex4.jpg` | val | biodegradable ×4 | 82% | Yes |
| 10 | `images/demo_10_cardboardx1.jpg` | val | cardboard ×1 | 96% | Yes |
| 11 | `images/demo_11_glassx1.jpg` | val | glass ×1 | 93% | Yes |
| 12 | `images/demo_12_cardboardx1.jpg` | val | cardboard ×1 | 93% | Yes |

## Video for **Video Detection**

- `demo_garbage.mp4` — 12 curated images, ~36 s, 1280×720, 24 fps, slow zoom. Each image stays on screen ~3 s so the app (~6 analysed frames/s) detects it clearly.
- File size: 3.3 MB

## Suggested demo order

1. Start with a single-object image (e.g. plastic/glass/metal) and point out box + confidence + count.
2. Show a multi-object image (several boxes + material chips + total count).
3. Run `demo_garbage.mp4` in Video Detection (progress + peak objects + history entry).
4. Live Webcam: use real plastic bottle / can / paper / cardboard in good light.
5. Detection History: show the new sessions, details and Export CSV.

> If you retrain with new weights (e.g. Colab full YOLO26n), re-run this script so the selected demos are guaranteed to match the final model.

