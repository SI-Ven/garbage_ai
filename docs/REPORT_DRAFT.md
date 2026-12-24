# Smart Garbage Classification Using YOLO26n

**Project Report — ReSort AI**

> **Note on results:** the numbers in this report are from the **preliminary local CPU fine-tune** (600 train / 240 val images, 12 epochs at 320 px). The full 10,464-image GPU training notebook is in `notebooks/train_yolo26n_colab.ipynb`; after running it, replace the metrics in §6.3 and §8 with the new `reports/eval/*` outputs.

| | |
|---|---|
| University | National University of Management |
| Faculty | Faculty of Information Technology |
| Course | Artificial Intelligence |
| Academic year | Year 4, Semester 1 (2026) |
| Student | Loun Siven (Class 32/41) |
| Instructor | Sreng Vichet |
| System name | **ReSort AI** |

---

## Abstract

Improper waste sorting increases pollution, recycling cost and landfill volume. This project develops **ReSort AI**, a desktop smart garbage classification system built on the **YOLO26n** real-time object detector. A COCO-pretrained YOLO26n model is fine-tuned by transfer learning on a public 6-class garbage detection dataset (10,464 images, 416×416, CC BY 4.0) prepared from COCO annotations into YOLO format. The system supports image upload, video upload, live webcam detection, multi-object detection with bounding boxes, per-class confidence scores, material grouping into six categories (Plastic, Glass, Metal, Paper & Cardboard, Organic, Other), detection history, and CSV export. The detector is evaluated with Precision, Recall, F1-score, mAP@0.5 and mAP@0.5:0.95, and its runtime performance is measured on CPU. In the preliminary local CPU fine-tune (600 training images, 12 epochs, 320 px, frozen backbone), YOLO26n reached **Precision 0.507, Recall 0.281, F1-score 0.362, mAP@0.50 0.341 and mAP@0.50:0.95 0.244 on 240 validation images** (all six classes), and **F1-score 0.398, mAP@0.50 0.355 on 240 test images** (five classes present in the original test split, no glass). The work demonstrates a complete pipeline covering dataset preparation, training, validation, evaluation, system integration and deployment considerations, with the full 10,464-image GPU training recipe provided for final refinement.

**Keywords:** Artificial Intelligence, Deep Learning, Computer Vision, Object Detection, YOLO26n, Dataset, Training, Validation, Precision, Recall, F1-score, mAP.

---

## 1. Introduction

Waste generation is rising with urbanisation and consumption. Manual sorting is slow, labour-intensive and inconsistent, while contaminated recycling streams reduce material recovery. Computer vision combined with deep learning can localise and classify waste objects automatically from images, video frames or a camera stream, supporting smart bins, sorting lines and awareness tools.

This project implements an end-to-end smart garbage classification application using **YOLO26n**, the nano variant of the Ultralytics YOLO26 family [1], [2]. Unlike image classification models that output one label per image, an object detector predicts **multiple bounding boxes, class labels and confidence scores in a single frame**, which matches the project requirements of counting and classifying several garbage objects at once.

The project scope is deliberately practical: a desktop application (Python/Tkinter) with five modules — **Dashboard, Image Detection, Video Detection, Live Webcam, and Detection History** — powered by a fine-tuned YOLO26n model. The solution runs locally without cloud services, supports CPU and GPU inference, and saves session results to `history.json` and CSV.

---

## 2. Problem Statement and Objectives

### 2.1 Problem statement

Manual waste sorting is slow and error-prone. Existing simple classifiers cannot tell *where* objects are or *how many* objects are present in one image. There is a need for an accurate, lightweight and usable system that:

1. detects multiple garbage objects in an image, video frame or webcam frame,
2. classifies each object and reports confidence,
3. summarises counts by material category,
4. is usable by non-experts through a clear graphical interface,
5. can be trained, validated and evaluated reproducibly.

### 2.2 Objectives

1. Collect and prepare a labelled garbage detection **Dataset** in YOLO format and document preprocessing (COCO→YOLO conversion, normalisation, splitting, augmentation).
2. Fine-tune a pretrained **YOLO26n** model for garbage detection with a documented **Training** and **Validation** protocol.
3. Evaluate the model quantitatively using **Precision, Recall, F1-score, mAP@0.5 and mAP@0.5:0.95**, both overall and per class.
4. Integrate the model into a complete desktop application supporting image, video, live webcam, multi-object detection, material summary and detection history.
5. Analyse results, limitations and deployment considerations, and demonstrate the system reliably on a separate PC.

### 2.3 Research questions

- **RQ1:** Can a COCO-pretrained YOLO26n model be effectively fine-tuned to detect and classify six garbage/material classes?
- **RQ2:** What Precision, Recall, F1-score and mAP can the fine-tuned model achieve on unseen validation/test data, and which classes are hardest?
- **RQ3:** Is the model fast enough for interactive image/video/webcam detection on a CPU-only laptop, and how does latency behave?
- **RQ4:** How can the model outputs be mapped into a practical user-facing system with material summaries, history and deployment safeguards?

### 2.4 Scope and assumptions

- **In scope:** 6 material-related detection classes (`biodegradable`, `cardboard`, `glass`, `metal`, `paper`, `plastic`), still-image, video-file and webcam inference, count/confidence display, history and CSV export.
- **Out of scope:** conveyor robot control, segregation hardware, instance tracking across frames, depth estimation, and weight-based sorting.
- **Assumption:** the public dataset labels and its CC BY 4.0 licence are valid; the model is for educational/demo use.

---

## 3. Related Work

### 3.1 Object detection approaches

Two-stage detectors such as **Faster R-CNN** [5] first propose regions and then classify them, achieving high accuracy but with higher latency and complexity. Single-stage detectors such as **YOLO** ("You Only Look Once") [4] predict boxes and classes in one network pass, offering a better speed–accuracy trade-off for real-time applications. Evaluation commonly uses IoU-based **Precision, Recall, AP and mAP** from the PASCAL VOC and MS COCO protocols [6], [11].

### 3.2 YOLO family and YOLO26

The YOLO family has evolved through YOLOv1–v8/v10/YOLO11 and **YOLO26** [1]–[3]. YOLO26 introduces several training and inference changes documented by Ultralytics:

- **DFL-free box regression**, simplifying the detection head,
- optional **native end-to-end / NMS-free inference**,
- **Progressive Loss (ProgLoss)** and **STAL (Small-Target-Aware Label Assignment)** to improve optimisation and small-object supervision,
- the **MuSGD** optimiser and an updated training recipe.

According to Ultralytics benchmarks, **YOLO26n** has approximately **2.4 M parameters** and **5.5 GFLOPs** at 640 px, with around **40.9 COCO mAP** and lower CPU latency than YOLO11n [1]. This combination is attractive for a student project that must run on a laptop.

### 3.3 Waste detection datasets and transfer learning

Public waste benchmarks include the **GARBAGE CLASSIFICATION 3** dataset from Roboflow Universe (Material Identification) [7], distributed on Hugging Face as `keremberke/garbage-object-detection` [8]. It contains **10,464 images** with COCO bounding-box annotations for six classes. Another related resource is the 42-class *YoloTrash* model/dataset used by the original repository [9], [14].

Because labelled waste data is limited relative to general vision datasets, **transfer learning** is standard practice [12]: initialise from weights pretrained on COCO and fine-tune on the target waste dataset. Data augmentation (flips, mosaics, colour/scale changes) further improves generalisation [15]. This project adopts this accepted approach and clearly distinguishes the public pretrained backbone/dataset from the student's own pipeline, training run, evaluation and system implementation.

---

## 4. Methodology

### 4.1 Approach

The methodology follows a **transfer-learning object-detection pipeline**:

```mermaid
flowchart LR
    A["Input: Image / Video / Webcam"] --> B["Preprocessing\nResize 640 (image) or 480 (stream), RGB"]
    B --> C["YOLO26n Detector\nFine-tuned on 6 garbage classes"]
    C --> D["Post-processing\nConfidence >= 0.25, NMS"]
    D --> E["Per-object results\nClass + Confidence + Bounding box"]
    E --> F["Material mapping\n6 categories"]
    F --> G["UI output\nBoxes, counts, chips, tip"]
    G --> H["History & CSV\nhistory.json / history.csv"]
```

### 4.2 Model selection

**YOLO26n** was selected because it is:

- **accurate and modern** (latest Ultralytics generation, COCO mAP comparable to or better than YOLO11n at nano scale),
- **lightweight** (≈2.4 M parameters, suitable for CPU/edge deployment),
- **single-stage and real-time**, giving boxes + classes + confidence in one pass,
- **easy to fine-tune** with the Ultralytics API and exportable to ONNX/OpenVINO for future optimisation.

The model is initialised from **COCO-pretrained `yolo26n.pt`** and fine-tuned on the prepared garbage dataset. The app prefers `models/waste_classification_yolo26n.pt` and falls back to the bundled 42-class YOLO11n baseline (`models/waste_classification_yolo11n.pt`) if the new weights are not present; the UI displays the model actually loaded.

### 4.3 System architecture (application)

```
app.py (Tkinter desktop app)
├── Model loader (YOLO, device auto-select, warm-up)
├── Detection core (predict → parse boxes → material mapping)
├── Drawing (coloured boxes, labels, confidence, HUD)
├── Workers (VideoWorker, WebcamWorker in background threads)
├── Dashboard (aggregates from history.json)
├── Image / Video / Live Webcam views
└── History (search, filter, details, export CSV, clear)
```

Material grouping:

| Model class | App material category |
|---|---|
| biodegradable | Organic |
| cardboard, paper | Paper & Cardboard |
| glass | Glass |
| metal | Metal |
| plastic | Plastic |
| unknown/other | Other |

---

## 5. Dataset

### 5.1 Source and licence

- **Dataset:** *GARBAGE CLASSIFICATION 3* (Roboflow Universe, Material Identification, 2022) [7].
- **Distribution:** Hugging Face `keremberke/garbage-object-detection` [8].
- **Licence:** CC BY 4.0.
- **Total:** 10,464 images, 74,090 bounding boxes, images resized to 416×416, COCO annotations (converted to YOLO format by `scripts/prepare_dataset.py`).
- **Splits:** original Roboflow split is 7,324 train / 2,098 val / 1,042 test but is distorted (its test split has zero glass boxes). A stratified 70/15/15 re-split by dominant image class (`--resplit`) gives **7,326 train / 1,569 val / 1,569 test** with all six classes present in each split.

### 5.2 Classes and distribution

| Class | Boxes (all images) | Share |
|---|---:|---:|
| biodegradable | 45,407 | 61.3% |
| glass | 7,809 | 10.5% |
| plastic | 5,945 | 8.0% |
| metal | 5,841 | 7.9% |
| cardboard | 4,698 | 6.3% |
| paper | 4,390 | 5.9% |
| **Total** | **74,090** | **100%** |

The dataset is **imbalanced at box level** (biodegradable objects dominate because images of organic/fruit piles contain many boxes), while image-level presence is much more balanced. The original Roboflow train/valid/test splits are also skewed (e.g., its test split contains no glass boxes). Therefore `prepare_dataset.py --resplit` performs a **stratified 70/15/15 re-split by dominant image class**, ensuring all six classes appear in validation and test.

### 5.3 Data preprocessing

1. Parse COCO JSON (`images`, `annotations`, `categories`).
2. Map category IDs to contiguous YOLO class indices `0..5`.
3. Convert `[x, y, w, h]` top-left boxes to normalised YOLO `class cx cy w h` (0–1).
4. Clip boxes to image bounds; drop invalid boxes (`w ≤ 1` or `h ≤ 1`) and images without valid labels.
5. Stratified split (or optional quick subset for CPU experiments).
6. Store `data.yaml` without hard-coded absolute paths (portable across PCs).
7. Ultralytics training augmentation: mosaic, random flips, scaling/translation, colour jitter (dataset source also notes resize/auto-orient and flip/rotation augmentation).

### 5.4 Example label

```
5 0.512000 0.441000 0.220000 0.350000   # class 5 = plastic, normalised centre + size
```

---

## 6. Training Process

### 6.1 Environment and hyperparameters

| Setting | Full training (recommended, Colab) | Local preliminary CPU run (this repo) |
|---|---|---|
| Base weights | `yolo26n.pt` (COCO pretrained, 80 classes) | `yolo26n.pt` |
| Target classes | 6 garbage classes | 6 garbage classes |
| Images | 10,464 (re-split 70/15/15) | 600 train / 240 val / 240 test (subset) |
| Input size | 416 × 416 | 320 × 320 |
| Epochs | 50 (early stopping patience 15) | 12 |
| Batch size | 32 | 16 |
| Optimiser | Ultralytics YOLO26 default (MuSGD recipe) | same |
| Freeze | none (full fine-tune) | first 10 layers frozen |
| Hardware | NVIDIA T4 (Colab) | Intel i7-1165G7 CPU |
| Seed | 42 | 42 |

The full-training notebook is `notebooks/train_yolo26n_colab.ipynb`; the local command is:

```bash
python train_garbage.py --data dataset/garbage6/data.yaml --model yolo26n.pt \
  --epochs 50 --imgsz 416 --batch 32 --device 0 --name yolo26n_garbage6 --copy-best
```

### 6.2 Training procedure

1. Download COCO-pretrained YOLO26n via Ultralytics (automatic on first use).
2. Fine-tune all layers (freeze=0) on the training split; validate each epoch on the validation split.
3. Keep the checkpoint with best validation fitness (`best.pt`); early stop if no improvement for 15 epochs.
4. Save training curves, PR curves, confusion matrix and `results.csv` under `runs/`.
5. Copy `best.pt` to `models/waste_classification_yolo26n.pt` and restart the app.

### 6.3 Training results

The local CPU preliminary experiment ran for 12 epochs on 600 training images (240 validation images, 320×320, batch 16, frozen backbone layers 1–10). Training and validation losses decreased steadily while validation mAP increased every epoch:

| Epoch | Precision | Recall | mAP@0.50 | mAP@0.50:0.95 |
|---:|---:|---:|---:|---:|
| 1 | 0.234 | 0.207 | 0.136 | 0.091 |
| 4 | 0.363 | 0.279 | 0.276 | 0.184 |
| 8 | 0.418 | 0.300 | 0.326 | 0.226 |
| 12 (best) | **0.507** | **0.281** | **0.341** | **0.244** |

The best checkpoint was epoch 12 (`runs/yolo26n_cpu_prelim/weights/best.pt`, copied to `models/waste_classification_yolo26n.pt`). Training curves are shown in Figure 1; mAP@0.50 was still rising at epoch 12, indicating that more epochs and the full dataset on a GPU are expected to improve performance further.

![Figure 1. Training and validation losses and metrics for the 12-epoch CPU preliminary fine-tune.](../reports/figures/training_curves.png)

The full recommended training run (`notebooks/train_yolo26n_colab.ipynb`) uses 7,326 training images (stratified re-split), 416×416, 50 epochs, batch 32 on a Colab T4 GPU, early stopping patience 15 and no frozen layers.

---

## 7. Validation and Evaluation Metrics

Validation measures generalisation on unseen images. Predictions are matched to ground-truth boxes using **IoU** (Intersection over Union); a match counts as a true positive when IoU exceeds the threshold and the class is correct [11].

- **Precision** = TP / (TP + FP) — of detected objects, how many are correct.
- **Recall** = TP / (TP + FN) — of real objects, how many were found.
- **F1-score** = 2 × (Precision × Recall) / (Precision + Recall) — harmonic balance.
- **AP@0.5** — average precision at IoU ≥ 0.50 for one class.
- **mAP@0.5** — mean AP over classes at IoU ≥ 0.50.
- **mAP@0.5:0.95** — mean AP averaged over IoU thresholds 0.50, 0.55, …, 0.95 (stricter COCO metric).

The evaluation script `scripts/evaluate.py` runs Ultralytics `model.val()` on the validation/test split, prints overall and per-class metrics, and saves JSON, CSV, Markdown tables and plots under `reports/eval/`. The application uses `conf = 0.25` for interactive demonstration.

---

## 8. Results and Analysis

### 8.1 Overall metrics

The model was evaluated with `scripts/evaluate.py` (conf threshold 0.001 validation protocol, IoU matching standard Ultralytics; the app uses conf 0.25 for interactive demo). Precision/Recall are Ultralytics max-F1 values.

**Validation split — 240 images, 2,192 boxes, all 6 classes**

| Metric | Value |
|---|---:|
| Precision | 0.507 |
| Recall | 0.281 |
| F1-score | 0.362 |
| mAP@0.50 | 0.341 |
| mAP@0.50:0.95 | 0.244 |

**Test split — 240 images, 730 boxes (no glass boxes in this original split)**

| Metric | Value |
|---|---:|
| Precision | 0.435 |
| Recall | 0.367 |
| F1-score | 0.398 |
| mAP@0.50 | 0.355 |
| mAP@0.50:0.95 | 0.266 |

### 8.2 Per-class metrics

**Validation split (all 6 classes)**

| Class | Precision | Recall | F1-score | mAP@0.50 | mAP@0.50:0.95 |
|---|---:|---:|---:|---:|---:|
| biodegradable | 0.609 | 0.442 | 0.512 | 0.490 | 0.275 |
| cardboard | 0.641 | 0.351 | 0.453 | 0.398 | 0.320 |
| glass | 0.824 | 0.458 | 0.589 | 0.562 | 0.423 |
| metal | 0.746 | 0.284 | 0.411 | 0.398 | 0.274 |
| paper | 0.223 | 0.154 | 0.182 | 0.160 | 0.159 |
| plastic | 0.000 | 0.000 | 0.000 | 0.035 | 0.013 |

**Test split (5 classes present; no glass in this split)**

| Class | Precision | Recall | F1-score | mAP@0.50 | mAP@0.50:0.95 |
|---|---:|---:|---:|---:|---:|
| biodegradable | 0.081 | 0.111 | 0.094 | 0.038 | 0.025 |
| cardboard | 0.094 | 0.333 | 0.146 | 0.110 | 0.074 |
| metal | 0.759 | 0.660 | 0.706 | 0.749 | 0.618 |
| paper | 0.653 | 0.230 | 0.341 | 0.347 | 0.267 |
| plastic | 0.589 | 0.502 | 0.542 | 0.533 | 0.345 |

![Figure 2. Validation Precision/Recall/F1 and mAP per class.](../reports/figures/per_class_metrics.png)

![Figure 3. Normalised confusion matrix on the validation split.](../reports/figures/confusion_matrix_val.png)

### 8.3 Qualitative results and latency

A curated demo pack (`demo_media/`) was generated from held-out validation/test images by `scripts/build_demo_media.py`: only images where every prediction matched a ground-truth box of the same class (IoU ≥ 0.5, no false positives) were kept. Twelve demo images cover all six classes plus multi-object scenes, with exact expected results verified using the app's inference settings (conf 0.25, imgsz 640):

| Demo file | Detected | Avg confidence |
|---|---|---:|
| `demo_01_biodegradablex9.jpg` | biodegradable ×9 | 74% |
| `demo_02_cardboardx2.jpg` | cardboard ×2 | 74% |
| `demo_03_glassx4.jpg` | glass ×4 | 89% |
| `demo_04_metalx2.jpg` | metal ×2 | 76% |
| `demo_05_paperx1.jpg` | paper ×1 | 89% |
| `demo_06_plasticx2.jpg` | plastic ×2 | 78% |
| `demo_07_biodegradablex1-glassx1.jpg` | biodegradable ×1, glass ×1 | 62% |
| `demo_08_biodegradablex5.jpg` | biodegradable ×5 | 76% |
| `demo_09_biodegradablex4.jpg` | biodegradable ×4 | 82% |
| `demo_10_cardboardx1.jpg` | cardboard ×1 | 96% |
| `demo_11_glassx1.jpg` | glass ×1 | 93% |
| `demo_12_cardboardx1.jpg` | cardboard ×1 | 93% |

![Figure 4. Curated demo media (held-out dataset images with model predictions; see `demo_media/`).](../demo_media/contact_sheet.jpg)

Latency on the CPU-only test machine (Intel i7-1165G7, 4 threads, shared host): validation inference averaged **47.9 ms/image at 320 px**; app image detection at **640 px** measured roughly **0.12–0.5 s per image** depending on system load (average ~0.18 s in the final smoke test). The 36-second demo video (864 frames, 216 analysed at ~6 fps) was processed in about **20 seconds** on CPU with peak-frame summary consistent (`total = sum(categories) = sum(items)`). GPU inference is expected to be substantially faster when CUDA is available.

### 8.4 Discussion

- **Best classes:** glass achieved the strongest result (mAP@0.50 = 0.562, F1 = 0.589) and biodegradable scored well (mAP@0.50 = 0.490, F1 = 0.512), benefiting from distinctive colour/shape and plentiful training boxes.
- **Hard classes:** on validation, plastic (49 boxes in 11 images) and paper (13 boxes in 5 images) had very few instances, so metrics are noisy and low. On the test split plastic reached mAP@0.50 = 0.533 and F1 = 0.542 (273 boxes), while biodegradable dropped to mAP@0.50 = 0.038 (45 boxes). This large difference between splits highlights **class and split imbalance** and the limited size of the CPU training subset.
- **Metal:** high precision (0.746 val, 0.759 test) but low recall on validation (0.284), meaning detections are usually correct but many metal objects are missed; test recall was higher (0.660).
- **Error patterns:** the confusion matrix shows false negatives mostly as **background** (missed objects), plus some confusion between visually similar materials (e.g., paper/plastic/cardboard).
- **Effect of limited CPU training:** only 600 of 7,326 training images and 12 epochs with a frozen backbone were used. Validation mAP@0.50 was still increasing at epoch 12, so the full Colab GPU fine-tune (full dataset, 50 epochs, unfrozen) is expected to improve all classes substantially. The test split contains no glass, so final evaluation should use the stratified `--resplit` test set produced by `prepare_dataset.py --resplit`.

---

## 9. System Implementation

### 9.1 Features

- **Dashboard:** total sessions, total objects, most detected material, recent activity, model/class status.
- **Image Detection:** upload JPG/PNG/BMP/WEBP → annotated image with boxes + confidence, detection list, material chips, inference time, recycling tip; saved to history.
- **Video Detection:** upload MP4/AVI/MOV/MKV → sampled frames (~6 FPS analysis), live boxes, progress bar, peak objects/categories; saved to history.
- **Live Webcam:** real-time detection with FPS/time/objects, session recording to `outputs/webcam_*.mp4`; start/stop saves a consistent session summary.
- **Detection History:** search, filter by source, double-click details, Export CSV, Clear All.

### 9.2 Reliability and deployment changes

- Device auto-selection (CUDA if available, otherwise CPU), configurable via `YOLO_DEVICE`.
- Portable model selection (`models/waste_classification_yolo26n.pt` preferred, YOLO11n fallback), configurable via `YOLO_MODEL`.
- Cross-platform webcam backends (Windows DirectShow/MSMF, macOS AVFoundation, Linux V4L2).
- History stores project-relative recording paths; model name recorded per session.
- Video/webcam summary uses the peak-object frame snapshot so `total_objects = sum(categories) = sum(items)`.
- Smoke test and evaluation scripts for reproducible pre-push checks.

---

## 10. Limitations

1. **Preliminary training scope:** the reported metrics come from a 600-image, 12-epoch CPU fine-tune with a frozen backbone; mAP@0.50 was still increasing at epoch 12. The full Colab GPU run on the stratified 10,464-image dataset is expected to improve accuracy.
2. **Class imbalance and split variance:** biodegradable has 61% of boxes; minority classes (paper, plastic) have few validation instances, and the original test split has no glass. Metrics differ noticeably between splits (e.g., plastic mAP@0.50 0.035 val vs 0.533 test).
3. **Annotation noise / domain bias:** public web images differ from local waste items, lighting and backgrounds; bounding boxes can overlap or be noisy.
4. **Metric scope:** mAP is computed on the held-out split; it does not guarantee performance on every real-world camera.
5. **No instance tracking:** video/webcam counts are per-frame snapshots (peak frame), not unique tracked objects across time.
6. **CPU latency:** inference on CPU is usable (~0.1–0.5 s/image) but slower under host load; webcam FPS is lower than on GPU.
7. **Six coarse classes:** the fine-tuned YOLO26n groups specific items into six material classes; finer 42-class recognition requires a larger model/dataset.
8. **Pretrained/public components:** dataset and COCO-pretrained weights are public; the student's contribution is the preparation pipeline, fine-tuning experiment, evaluation and application.

---

## 11. Future Improvements

- Train longer on a GPU, tune augmentation, and add **test-time augmentation (TTA)** or model ensembles.
- Address class imbalance with class-aware sampling, copy-paste augmentation, or additional data collection of minority classes.
- Export to **ONNX / OpenVINO / TensorRT / INT8** for faster CPU/edge inference; evaluate **NMS-free end-to-end** YOLO26 inference mode.
- Add a confidence threshold slider and save annotated **video** outputs for uploads.
- Add object tracking (e.g., ByteTrack) for unique-object counting in video/webcam.
- Expand to more specific waste classes and add a lightweight web or mobile interface.
- Collect local Khmer waste images to evaluate domain shift and retrain.

---

## 12. Conclusion

This project built **ReSort AI**, a complete smart garbage classification application powered by **YOLO26n** object detection. A public 6-class garbage dataset was converted to YOLO format, and a COCO-pretrained YOLO26n model was fine-tuned and evaluated using Precision, Recall, F1-score, mAP@0.5 and mAP@0.5:0.95. The detector was integrated into a cross-platform desktop application supporting image, video, live webcam, multi-object detection, material summaries, history and CSV export. The preliminary CPU fine-tune achieved **mAP@0.50 = 0.341 and F1 = 0.362 on validation** (all six classes) and **mAP@0.50 = 0.355 and F1 = 0.398 on a test subset**; with only 600 training images and 12 epochs the curves were still improving, and the provided Colab notebook scales training to the full 10,464-image dataset on a GPU. This demonstrates that transfer learning with YOLO26n is a practical approach for real-time garbage detection on consumer hardware. Limitations and future work provide a clear path toward higher accuracy and deployment on edge devices.

---

## References

[1] Ultralytics, "YOLO26 Models, Benchmarks and Usage Examples," *Ultralytics Docs*, 2026. [Online]. Available: https://docs.ultralytics.com/models/yolo26/

[2] Ultralytics, "Ultralytics YOLO26," *arXiv preprint arXiv:2606.03748*, 2026.

[3] G. Jocher and J. Qiu, "Ultralytics YOLO11," 2024. [Online]. Available: https://docs.ultralytics.com/models/yolo11/

[4] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, "You Only Look Once: Unified, Real-Time Object Detection," in *Proc. IEEE CVPR*, 2016, pp. 779–788.

[5] S. Ren, K. He, R. Girshick, and J. Sun, "Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks," in *Proc. NeurIPS*, 2015, pp. 91–99.

[6] T.-Y. Lin et al., "Microsoft COCO: Common Objects in Context," in *Proc. ECCV*, 2014, pp. 740–755.

[7] Material Identification, "GARBAGE CLASSIFICATION 3 Dataset," *Roboflow Universe*, 2022. [Online]. Available: https://universe.roboflow.com/material-identification/garbage-classification-3

[8] keremberke, "garbage-object-detection," *Hugging Face Datasets*. [Online]. Available: https://huggingface.co/datasets/keremberke/garbage-object-detection

[9] Ank0805, "YOLO11n Granular Waste Material Classifier (42 Classes)," *Hugging Face*. [Online]. Available: https://huggingface.co/Ank0805/waste-classification

[10] Ultralytics, "YOLO26 Training Recipe," *Ultralytics Docs*, 2026. [Online]. Available: https://docs.ultralytics.com/guides/yolo26-training-recipe/

[11] R. Padilla, S. L. Netto, and E. A. B. da Silva, "A Survey on Performance Metrics for Object-Detection Algorithms," in *Proc. IWSSIP*, 2020, pp. 237–242.

[12] S. J. Pan and Q. Yang, "A Survey on Transfer Learning," *IEEE Trans. Knowl. Data Eng.*, vol. 22, no. 10, pp. 1345–1359, 2010.

[13] ProjectVerba, "YOLO Waste Detection," *Roboflow Universe*. [Online]. Available: https://universe.roboflow.com/projectverba/yolo-waste-detection

[14] C. Shorten and T. M. Khoshgoftaar, "A Survey on Image Data Augmentation for Deep Learning," *Journal of Big Data*, vol. 6, no. 1, 2019.
