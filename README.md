# ReSort AI — Smart Garbage Classification Using YOLO26n

Desktop application for **garbage object detection** (image, video, live webcam) with bounding boxes, confidence scores, material summaries, detection history and CSV export. Built with Python, Tkinter, OpenCV and Ultralytics YOLO.

> **Model note:** the app prefers the fine-tuned **YOLO26n** weights at `models/waste_classification_yolo26n.pt` (now included: a preliminary local CPU fine-tune on 6 classes — validation mAP@0.50 = 0.341, F1 = 0.362). Replace it with the full Colab GPU fine-tune (50 epochs, all 10,464 images) for higher accuracy. If the YOLO26n file is removed, the app automatically falls back to the bundled 42-class **YOLO11n** baseline `models/waste_classification_yolo11n.pt` and shows the actual loaded model in the UI. See [Training YOLO26n](#training-yolo26n) below.

---

## Features

1. **Dashboard** — total sessions, total objects, most detected material, garbage categories, recent activity, model/class/device status.
2. **Image Detection** — upload an image → boxes + class + confidence for every garbage object, total count, material chips, inference time, recycling tip.
3. **Video Detection** — upload a video → sampled-frame detection with live progress, peak objects, categories.
4. **Live Webcam** — real-time webcam detection with FPS/session time and recording to `outputs/`.
5. **Detection History** — search/filter sessions, double-click details, Export CSV, Clear All.
6. **Multi-object detection** — multiple objects per image/video/webcam frame.
7. **Six material categories** — Plastic, Glass, Metal, Paper & Cardboard, Organic, Other.

---

## Quick start

### Windows (recommended for the final demo)

1. Install **Python 3.12** from python.org (Tcl/Tk is included; tick *Add python.exe to PATH*).
2. Open PowerShell in the project folder:

```powershell
python -m venv .venv
.venv\Scripts\activate
# CPU-only PyTorch (works everywhere):
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
# If you have an NVIDIA GPU, install the CUDA build from pytorch.org instead:
#   https://pytorch.org/get-started/locally/
pip install -r requirements.txt
python app.py
```

### Linux / macOS

```bash
# Ubuntu: sudo apt install python3-tk python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python app.py
```

### This PC (Linux dev machine, no sudo/Tkinter system package)

Use the included wrapper (it sets local Tk library paths and runs the venv):

```bash
./run_app.sh
# tests:
./run_app.sh --selftest
./run_py.sh scripts/smoke_test.py
./run_py.sh scripts/evaluate.py --help
```

`run_py.sh` sets `LD_LIBRARY_PATH`, `TCL_LIBRARY`, `TK_LIBRARY` for the user-space Tk copy in `~/.local/share/garbage_ai_tk` if it exists, then runs the project venv. On a normal PC, plain `python app.py` / `python scripts/smoke_test.py` is enough.

---

## Runtime configuration

| Environment variable | Default | Purpose |
|---|---|---|
| `YOLO_MODEL` | `models/waste_classification_yolo26n.pt` if present, else `models/waste_classification_yolo11n.pt` | Path to weights |
| `YOLO_DEVICE` | `cuda:0` if available, else `cpu` | Inference device |
| `CAMERA_INDEX` | `0` | Webcam index |
| `YOLO_CONF` | `0.25` | Confidence threshold |
| `YOLO_IMGSZ_IMAGE` | `640` | Image detection size |
| `YOLO_IMGSZ_STREAM` | `480` | Video/webcam detection size |

Examples:

```bash
YOLO_DEVICE=cpu python app.py
YOLO_MODEL=models/waste_classification_yolo11n.pt python app.py
```

The app currently loads **YOLO11n 42-class** (`models/waste_classification_yolo11n.pt`, Ultralytics YOLO11n fine-tuned on 42 waste item classes; source Hugging Face `Ank0805/waste-classification`, model card reports AdamW lr 1e-3, 120 epochs, mosaic off last 20; no official mAP published). The 42 classes and 6 material categories are mapped in `app.py` (`CLASS_TO_MATERIAL`). The 6-class public dataset maps `biodegradable → Organic`, `cardboard/paper → Paper & Cardboard`.

---

## Training YOLO26n

### 1. Prepare the dataset (6 classes, 10,464 images, CC BY 4.0)

Dataset: *GARBAGE CLASSIFICATION 3* (Roboflow Universe) via Hugging Face `keremberke/garbage-object-detection`.

```bash
python scripts/prepare_dataset.py --resplit
```

- Downloads ~187 MB from Hugging Face, converts COCO bboxes to YOLO format, writes portable `dataset/garbage6/data.yaml`.
- `--resplit` creates a stratified 70/15/15 split by dominant class (recommended — the original Roboflow splits are heavily skewed, e.g., zero glass in test).
- Classes: `0 biodegradable, 1 cardboard, 2 glass, 3 metal, 4 paper, 5 plastic`.
- Quick CPU subset example: `python scripts/prepare_dataset.py --out dataset/garbage6_cpu --max-train 600 --max-val 240 --max-test 240 --overwrite`.

### 2. Fine-tune

**Recommended — Google Colab T4 GPU:** open `notebooks/train_yolo26n_colab.ipynb` and run all cells (clone repo → prepare dataset → train 50 epochs → evaluate → download zip).

**Local GPU / CPU:**

```bash
# GPU (Colab / CUDA PC)
python train_garbage.py --data dataset/garbage6/data.yaml --model yolo26n.pt \
  --epochs 50 --imgsz 416 --batch 32 --device 0 --name yolo26n_garbage6 --copy-best

# CPU-only quick preliminary run (slower, lower accuracy)
python train_garbage.py --data dataset/garbage6_cpu/data.yaml --epochs 12 \
  --imgsz 320 --batch 16 --device cpu --freeze 10 --name yolo26n_cpu_prelim --copy-best
```

After `--copy-best`, the best checkpoint is copied to `models/waste_classification_yolo26n.pt`; restart `app.py` and the UI will show `YOLO26n • 6 classes`.

### 3. Evaluate

```bash
python scripts/evaluate.py --model models/waste_classification_yolo26n.pt \
  --data dataset/garbage6/data.yaml --split val --imgsz 416 --plots --run yolo26n_val
python scripts/evaluate.py --model models/waste_classification_yolo26n.pt \
  --data dataset/garbage6/data.yaml --split test --imgsz 416 --plots --run yolo26n_test
```

Saves `reports/eval/<run>_metrics.json`, `_per_class.csv`, `_summary.md` with **Precision, Recall, F1-score, mAP@0.5, mAP@0.5:0.95** and per-class metrics.

---

## Testing before pushing

```bash
python -m py_compile app.py train_garbage.py scripts/*.py
python scripts/smoke_test.py          # model load, class mapping, 8 sample images, history, Tkinter
python app.py --selftest              # headless inference check
```

Then run the manual functional test matrix in `docs/PROJECT_REVIEW.md` and the demo checklist in `docs/DEMO_CHECKLIST.md`.

---

## Project structure

```
app.py                       Tkinter desktop app (dashboard, image, video, webcam, history)
train_garbage.py             YOLO26n fine-tuning CLI
run_app.sh                   Launches app.py using run_py.sh
run_py.sh                    Linux convenience launcher (this PC's Tk workaround)
requirements.txt             Pinned runtime dependencies (tested versions)
requirements-dev.txt         Extras for plots/report/slides (matplotlib, seaborn, pandas, python-pptx)
notebooks/
  train_yolo26n_colab.ipynb  End-to-end Colab GPU training + evaluation + packaging
scripts/
  prepare_dataset.py         Download/convert/split 6-class garbage dataset to YOLO format
  evaluate.py                Precision/Recall/F1/mAP evaluation → JSON/CSV/Markdown + plots
  smoke_test.py              Fast pre-push / pre-demo checks
  build_demo_media.py        Curates demo images + video that match the model's classes
  make_figures.py            Clean training/per-class PNG figures for report & slides
dataset/
  data.yaml.example          6-class YOLO dataset template
demo_media/                  Curated demo images + demo_garbage.mp4 + previews + expected counts
models/
  waste_classification_yolo26n.pt   active 6-class YOLO26n (preliminary CPU fine-tune; replace with Colab best.pt)
  waste_classification_yolo11n.pt   bundled 42-class fallback baseline
samples/                     Legacy generic sample images (demo_1..8) and sample video
screenshots/                 Application screenshots
reports/
  eval/                      metrics JSON/CSV/Markdown tables
  figures/                   training curves, per-class chart, confusion matrix
docs/
  PROJECT_REVIEW.md          Environment, code & model audit + rubric mapping + Q&A
  DEMO_CHECKLIST.md          Final demo preparation checklist
  REPORT_DRAFT.md            Full project report (also exported as .docx)
  PRESENTATION_SCRIPT.md     Khmer speaking script + timing + Q&A answers
  Smart_Garbage_Classification_YOLO26n_Report.docx   formatted report
  assets/                    Figma UI design screenshots (5 main screens)
fonts/                       Noto Sans Khmer (for the Khmer slides)
make_slides.py               Generates the Khmer presentation (ReSort_AI_Presentation_KH.pptx)
ReSort_AI_Presentation_KH.pptx   Khmer presentation (English technical keywords)
ReSort_AI_Presentation_KH.pdf    PDF backup (embedded Khmer font rendering)
history.json / history.csv   Detection history / exported CSV
outputs/                     Webcam recordings (runtime, not committed)
```

---

## Rubric and documentation

- `docs/PROJECT_REVIEW.md` — full environment/code/model review, fixes applied, testing strategy, rubric mapping (all 8 assessment criteria), academic explanation and Q&A preparation.
- `docs/REPORT_DRAFT.md` — draft report with Introduction, Problem, Objectives, Related Work, Methodology, Dataset, Preprocessing, Model Selection, Training, Validation, Metrics, Results, Limitations, Future Work, References.
- `docs/DEMO_CHECKLIST.md` — step-by-step demo PC setup and live demo script.

---

## Curated demo media (`demo_media/`)

To avoid generic images that don't match the model, `demo_media/` contains **12 held-out dataset images** selected with `scripts/build_demo_media.py` so that the loaded YOLO26n model detects every object with the **correct class, high confidence and no false positives**, covering all 6 classes plus multi-object scenes. Every image was re-verified with the app's own inference settings (conf 0.25, imgsz 640).

- `demo_media/images/` — originals to upload in **Image Detection**
- `demo_media/demo_garbage.mp4` — 36 s, 1280×720 demo video for **Video Detection** (12 curated images, ~3 s each)
- `demo_media/previews/` — reference images with boxes drawn
- `demo_media/contact_sheet.jpg` — quick overview
- `demo_media/README.md` — exact expected counts/confidence and suggested demo order

Quick picks:

| File | Expected result |
|---|---|
| `demo_media/images/demo_06_plasticx2.jpg` | Plastic ×2, avg 78% |
| `demo_media/images/demo_03_glassx4.jpg` | Glass ×4, avg 89% |
| `demo_media/images/demo_04_metalx2.jpg` | Metal ×2, avg 76% |
| `demo_media/images/demo_05_paperx1.jpg` | Paper ×1, avg 89% |
| `demo_media/images/demo_01_biodegradablex9.jpg` | Organic ×9, avg 74% |
| `demo_media/images/demo_02_cardboardx2.jpg` | Paper & Cardboard ×2, avg 74% |
| `demo_media/images/demo_07_biodegradablex1-glassx1.jpg` | Organic ×1 + Glass ×1 |

> If you retrain with new weights, re-run `python scripts/build_demo_media.py --model models/waste_classification_yolo26n.pt --data dataset/garbage6/data.yaml --splits val test` so the selected demos still match the new model.

## Demo tips

- Image: start with a single-object demo image from `demo_media/images/` (e.g. `demo_06_plasticx2.jpg`), then a multi-object one (`demo_01_biodegradablex9.jpg` or `demo_03_glassx4.jpg`).
- Video: `demo_media/demo_garbage.mp4` (or the original `samples/sample_waste_video.mp4`).
- Webcam: hold bottles/cans/paper in good light; press **Start Webcam**, then **Stop Webcam** to save the session + `outputs/webcam_*.mp4`.
- Legacy generic samples remain in `samples/demo_1_orig.png … demo_8_orig.png` if needed.
- Rehearse **offline** (no internet needed at demo time).

---

## Current results (preliminary local CPU fine-tune)

| Split | Images / boxes | Precision | Recall | F1-score | mAP@0.50 | mAP@0.50:0.95 |
|---|---|---:|---:|---:|---:|---:|
| Validation (6 classes) | 240 / 2,192 | 0.507 | 0.281 | 0.362 | 0.341 | 0.244 |
| Test (5 classes present; no glass in original split) | 240 / 730 | 0.435 | 0.367 | 0.398 | 0.355 | 0.266 |

Full metrics, per-class tables, confusion matrix and curves are in `reports/eval/` and `reports/figures/`. For the final submission, run `notebooks/train_yolo26n_colab.ipynb` on a T4 GPU and re-run `scripts/evaluate.py`, `scripts/make_figures.py` and `make_slides.py`.

---

## Credits & licences

- **Ultralytics YOLO26 / YOLO11** — models and training framework, AGPL-3.0 (see Ultralytics licence); YOLO26 docs: https://docs.ultralytics.com/models/yolo26/
- **GARBAGE CLASSIFICATION 3 dataset** — Material Identification (Roboflow Universe), CC BY 4.0; Hugging Face distribution: `keremberke/garbage-object-detection`.
- **Bundled baseline weights** — Hugging Face `Ank0805/waste-classification` (YOLO11n fine-tuned on 42 waste classes).
- **Noto Sans Khmer** — Google / SIL Open Font License.

For a university project, cite these sources and clearly describe which training was performed by you.
