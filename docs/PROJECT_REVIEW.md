# ReSort AI — Environment, Code & Model Review

**Project:** Smart Garbage Classification Using YOLO26n  
**Review date:** 24 Dec 2026  
**Repository:** `git@github.com:SI-Ven/garbage_ai.git` (branch `main`, commit `56849cb`)

---

## 1. Executive summary

| Question | Verdict |
|---|---|
| Can this PC run the app? | **Yes — after installing the Python environment.** It was not runnable out of the box (no `pip`, no `venv`, no `tkinter`, no `torch`/`ultralytics`/`cv2`). A local CPU venv is now installed and the app smoke-tests pass (boot + infer on all 8 sample images + GUI pages). |
| Is a GPU present? | **No.** No NVIDIA GPU / `nvidia-smi`; only Intel Iris Xe (no usable CUDA/XPU). CPU inference works (~0.1–0.3 s/image; can spike to ~3 s when the machine is busy). Training on this PC is slow — use Google Colab T4 (notebook provided) for the final model. |
| Is the model configured correctly? | **Fixed (preliminary).** Originally the repo had only **YOLO11n (42 classes)** while the title/Figma said **YOLO26n**. A COCO-pretrained YOLO26n was fine-tuned on 6 garbage classes (600-image CPU prelim, 12 epochs, 320 px) and copied to `models/waste_classification_yolo26n.pt`; the app now loads **YOLO26n • 6 classes** and falls back to YOLO11n only if missing. **Recommended:** run the full 10,464-image Colab GPU fine-tune for higher accuracy. |
| Missing dependencies / config? | Yes — originally nothing installed; also missing dataset/training/evaluation artifacts required by the rubric, a 3-class example `data.yaml` that contradicts the 42-class model, unpinned requirements, and runtime artifacts committed to Git. All fixed or scaffolded (see §4). |
| What to test before pushing? | `scripts/smoke_test.py`, `app.py --selftest`, GUI page smoke test, manual image/video/webcam runs, history consistency, cross-platform paths, `scripts/evaluate.py` metrics (see §6). |
| Demo readiness on another PC? | Achievable — use the checklist in `docs/DEMO_CHECKLIST.md`. Keep a CPU fallback, offline weights, sample files, recorded backup demo, and pre-installed Khmer font. |

**Biggest scoring risk:** rubric sections *Dataset, Training, Validation, Precision/Recall/F1/mAP, Results & Analysis* are not documented in the repo yet. The plan/scripts/notebook now cover them; run the Colab fine-tune to produce real YOLO26n weights + metrics and put those numbers in the report/slides.

---

## 2. Environment verification (this PC)

### 2.1 Hardware / OS detected

| Component | Detected | Notes |
|---|---|---|
| OS | Ubuntu 24.04.3 LTS | Final demo PC may be Windows (old `history.json` path was `C:\Users\USER\...`); app is cross-platform Tkinter. |
| CPU | 11th Gen Intel Core i7-1165G7 (4 cores / 8 threads) | PyTorch sees 4 threads. Shared/host load fluctuates — inference latency varies. |
| RAM | 38 GB total (~29 GB used by desktop apps) | Enough for CPU inference; not guaranteed for large training. |
| Disk | ~111 GB free on `/`, ~140 GB free on `/home` | Sufficient for dataset (≈300 MB) and torch. |
| GPU | **None** (Intel Iris Xe integrated only) | `nvidia-smi` absent, `/dev/nvidia*` absent, `torch.cuda.is_available() == False`. |
| Camera | `/dev/video0`, `/dev/video1` present | Permissions `root:video`; user `siven` needs video group access or test from desktop session. |
| Display | `DISPLAY=:0` (X11 + Wayland session) | Tkinter window creation works. |
| Python | `/usr/bin/python3` 3.12.3 | `pip`, `venv`, `tkinter` were **not** installed system-wide; no root password available to the agent. |
| Other tools | git 2.52, node 22, Docker 28.5 (user can access Docker), LibreOffice | Docker could run a Linux fallback container if needed. |

### 2.2 What was installed to make it run

System packages were unavailable without `sudo`, so a user-space setup was created:

```bash
# 1) Bootstrap pip for the system Python (user site)
curl -sSLO https://bootstrap.pypa.io/get-pip.py
python3 get-pip.py --user --break-system-packages

# 2) Virtualenv in the project (not committed — .gitignore)
python3 -m pip install --user --break-system-packages virtualenv
python3 -m virtualenv .venv

# 3) CPU PyTorch + project libraries
.venv/bin/pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install "ultralytics>=8.4.0" opencv-python pillow numpy \
    pyyaml matplotlib seaborn pandas python-pptx
```

**Tkinter workaround (only needed on this PC because `python3-tk` cannot be apt-installed without sudo):** the `.deb` files for `python3-tk`, `libtk8.6`, `blt`, `tk8.6-blt2.5` were extracted to `~/.local/share/garbage_ai_tk`, a `.pth` file was added to the venv, and runtime env vars are set by `run_py.sh` / `run_app.sh` (use `./run_py.sh scripts/...` or `./run_app.sh`):

```bash
export LD_LIBRARY_PATH="$HOME/.local/share/garbage_ai_tk/usr/lib/x86_64-linux-gnu:$HOME/.local/share/garbage_ai_tk/usr/lib"
export TCL_LIBRARY=/usr/share/tcltk/tcl8.6
export TK_LIBRARY="$HOME/.local/share/garbage_ai_tk/usr/share/tcltk/tk8.6"
```

**On a normal PC (recommended for the final demo):** install Python 3.12 from python.org (Windows installer includes Tkinter), then:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# CPU-only PyTorch (small download):
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
# On a CUDA GPU PC: install the CUDA build from pytorch.org instead (pytorch.org/get-started/locally)

pip install -r requirements.txt
python app.py
```

On Ubuntu with sudo, the clean native way is: `sudo apt install python3-tk python3-venv` then create the venv.

### 2.3 Verified versions (this PC)

| Package | Version |
|---|---|
| Python | 3.12.3 |
| torch / torchvision | 2.16.0+cpu / 0.29.2+cpu |
| ultralytics | 8.4.254 (supports YOLO26n; latest on PyPI) |
| opencv-python | 5.1.0.95 |
| numpy | 2.5.5 |
| pillow | 13.0.0 |
| tkinter (Tk) | 8.6 (via local libs) |

Verification results:

- `app.py --selftest` → **SELFTEST OK**
  - `demo_1_orig.png`: 6 objects, `{'plastic': 2, 'metal': 4}`, avg_conf 0.66, ~0.25 s.
- `scripts/smoke_test.py` → **SMOKE TEST PASSED** (all 8 sample images processed, history consistent, Tkinter import OK).
- Headless GUI smoke test → Dashboard / Image / Video / Webcam / History all construct without errors; model loads and reports the actual model name/classes/device.
- **After YOLO26n fine-tune:** `scripts/smoke_test.py` → **SMOKE TEST PASSED** with `models/waste_classification_yolo26n.pt` (6 classes, 2.54 M params, all classes mapped explicitly to materials, mean ~0.18 s/image at 640 px on CPU; spikes up to ~3 s under heavy host load). GUI smoke test shows **`YOLO26n • 6 classes • CPU`** and `YOLO26n Online`.
- **Preliminary evaluation** (`scripts/evaluate.py`): validation (240 images, 2,192 boxes, all 6 classes) → Precision **0.507**, Recall **0.281**, F1 **0.362**, mAP@0.50 **0.341**, mAP@0.50:0.95 **0.244**; test subset (240 images, 730 boxes, no glass in original split) → Precision **0.435**, Recall **0.367**, F1 **0.398**, mAP@0.50 **0.355**, mAP@0.50:0.95 **0.266**. Full tables/plots in `reports/eval/` and `reports/figures/`.
- **Curated demo pack** `demo_media/`: 12 held-out images + `demo_garbage.mp4` (36 s, 1280×720) verified against the app's exact inference settings (conf 0.25, imgsz 640); every image matched expected counts/classes exactly; video processed in ~20 s on CPU with consistent peak-frame summary.
- Inference timing fluctuates with host CPU load; demo PC should close unnecessary apps and/or use GPU.

### 2.4 Model file check

- `models/waste_classification_yolo11n.pt` — 5.3 MB, Ultralytics `DetectionModel`, task `detect`, **42 classes**, 2.61 M params.
- It is a third-party model from Hugging Face `Ank0805/waste-classification` (model card lists: YOLO11n, 2.59M params, 6.5 GFLOPs, AdamW lr 1e-3, 120 epochs, mosaic off last 20, trained on ProjectVerba/YoloTrash 42-class dataset). **No official mAP published in the model card.**
- `models/yolo26n.pt` (downloaded only for verification; not the app default) — **YOLO26n COCO-pretrained, 80 classes, 2.57 M params**. Tested on the garbage samples: it outputs class names like `banana`, `fork`, `cup`, `dining table` — unusable for waste classification without fine-tuning.

---

## 3. AI model review and academic position

### 3.1 What is actually implemented vs. what the title says

| Item | Title / Figma / old slides | Actual repo (before this review) |
|---|---|---|
| Architecture | YOLO26n | **YOLO11n** before review → now **YOLO26n** active (preliminary fine-tune) |
| Classes | 6 materials / 42 items | 42 item classes before → **6 material classes** now |
| Training artifacts | Slides claim 120 epochs, metrics | **Not in repo** before → now `runs/yolo26n_cpu_prelim/`, `reports/eval/`, `reports/figures/` |
| Model filename | Figma: "YOLO26n online" | was `waste_classification_yolo11n.pt` → now `waste_classification_yolo26n.pt` (YOLO11n kept as fallback) |

This mismatch must be fixed before submission. **Recommended path (matches title, academically honest):**

1. Start from COCO-pretrained **YOLO26n** (`yolo26n.pt`, Ultralytics).
2. Fine-tune with **transfer learning** on a labeled garbage detection dataset:
   - Prepared pipeline: `scripts/prepare_dataset.py`
   - Dataset: `keremberke/garbage-object-detection` (Roboflow *GARBAGE CLASSIFICATION 3*, 10,464 images, 416×416, CC BY 4.0).
   - Classes (6): `biodegradable`, `cardboard`, `glass`, `metal`, `paper`, `plastic`.
   - Original splits: 7,324 train / 2,098 val / 1,042 test (skewed: test has 0 glass boxes).
   - Recommended `--resplit` (stratified 70/15/15 by dominant class): 7,326 train / 1,569 val / 1,569 test, all 6 classes present in every split.
3. Train on a **Colab T4 GPU** with `notebooks/train_yolo26n_colab.ipynb` (50 epochs, 416 px, batch 32, early stopping patience 15).
4. Evaluate on val/test with `scripts/evaluate.py`: Precision, Recall, F1-score, mAP@0.5, mAP@0.5:0.95, per-class table, confusion matrix, PR curve.
5. Copy `best.pt` to `models/waste_classification_yolo26n.pt`. The app automatically prefers it and updates the UI label/class count; it falls back to the old YOLO11n model until then.

> **Completed preliminary run:** CPU-only fine-tune (600-image stratified subset, 240-image val, 12 epochs, 320 px, frozen first 10 layers) finished with best epoch 12: val P 0.507 / R 0.281 / F1 0.362 / mAP@0.50 0.341 / mAP@0.50:0.95 0.244; test subset F1 0.398 / mAP@0.50 0.355 (5 classes present). Best weights copied to `models/waste_classification_yolo26n.pt`; 12 curated demo images + video created in `demo_media/`. Treat these as **preliminary** (validation mAP was still rising at epoch 12) — run the full Colab training for maximum score and replace the metrics in report/slides via `scripts/evaluate.py` + `make_slides.py`.

### 3.2 Why YOLO26n is a good choice (for the report)

- Single-stage real-time object detector, lightweight nano variant: **≈2.4 M parameters, 5.5 GFLOPs** (Ultralytics YOLO26 benchmark) — suitable for laptop/edge deployment.
- YOLO26 architecture updates: **DFL-free box regression**, optional **end-to-end NMS-free** head, **Progressive Loss**, **STAL (Small-Target-Aware Label Assignment)**, **MuSGD optimizer** (Ultralytics YOLO26 docs).
- Compared with classification-only CNNs, it gives **bounding boxes + class + confidence + multiple objects per frame** (matches project features).
- Ultralytics reports COCO mAP around 40.9 for YOLO26n at 640 px; lower CPU latency than YOLO11n. Cite the official docs rather than the old model card.

### 3.3 Is "pretrained + fine-tune" acceptable for a university AI final project?

**Yes**, if framed correctly as **transfer learning** (not as building a new architecture from scratch). Explain academically:

- **Problem:** waste sorting is manual, slow and error-prone; automatic detection needs both localization and classification.
- **Approach:** use a modern single-stage detector (YOLO26n) pretrained on COCO as a feature extractor/initialization, then **fine-tune** it on a domain-specific garbage dataset with YOLO bounding-box labels.
- **Contribution / innovation (your own work):** dataset preparation pipeline (COCO→YOLO conversion, cleaning, split), reproducible training/evaluation scripts, material-category mapping (6 model classes → app material chips), multi-source desktop application (image/video/webcam), confidence/count aggregation, history & CSV export, CPU/GPU fallback, testing and deployment checklist.
- **Honesty:** state clearly which weights/dataset are public (cite Ultralytics YOLO26 and the Roboflow/Hugging Face dataset), which training was run by you (epochs, batch, hardware, metrics), and what is transferred from the source. Do not claim the 120-epoch training from the Hugging Face card as your own experiment.
- **Evaluation:** report quantitative metrics (Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95) on a held-out split, plus qualitative demo results and limitations (class imbalance, small/occluded objects, domain shift, CPU latency).

---

## 4. Code & repository review — findings and fixes

### 4.1 Fixed in this pass

| # | Severity | Location | Finding | Fix applied |
|---|---|---|---|---|
| 1 | Critical | `app.py`, `README.txt`, slides | Title/Figma say YOLO26n, weights are YOLO11n; no YOLO26n pipeline | App prefers `models/waste_classification_yolo26n.pt`, falls back to YOLO11n; dynamic model/class labels; training defaults to `yolo26n.pt`; dataset prep + Colab notebook + eval script added |
| 2 | High | `app.py: detect_objects`, warm-up | `device="cpu"` hard-coded — GPU PC would still run CPU | Auto-detect CUDA/CPU, override with `YOLO_DEVICE` / `--device` |
| 3 | High | `dataset/data.yaml.example` | 3 classes (`organic/recyclable/residual`) contradict 42-class model/training notes | Replaced with documented 6-class YOLO template matching the prepared dataset |
| 4 | Medium | `VideoWorker`, `WebcamWorker`, `history.json` | `total_objects` / `categories` / `items` were independent per-frame maxima and inconsistent (old webcam entry: total 4, items sum 7) | Session summary now uses the **snapshot of the frame with the most objects**, so `total_objects == sum(categories) == sum(items)`; existing entry repaired |
| 5 | Medium | Webcam history | Saved absolute Windows path `C:\Users\...` — broken on another PC | Save project-relative path (`outputs/webcam_...mp4`); existing entry migrated |
| 6 | Medium | `open_camera()` | Only DirectShow (`CAP_DSHOW`, Windows) + `CAP_ANY` | Platform-aware backends: Windows DSHOW/MSMF, macOS AVFOUNDATION, Linux V4L2; `CAMERA_INDEX` env var |
| 7 | Medium | `requirements.txt` | Missing `torch`/`torchvision` pins, no Python/Tkinter notes, no dev deps | Pinned tested versions in `requirements.txt`; dev tools in `requirements-dev.txt`; setup documented |
| 8 | Medium | Repo | No dataset/training/evaluation artifacts or metrics for rubric | Added `scripts/prepare_dataset.py`, `scripts/evaluate.py`, `scripts/smoke_test.py`, `scripts/build_demo_media.py`, `scripts/make_figures.py`, updated `train_garbage.py`, Colab notebook, metrics/figures, curated `demo_media/`, report (.md/.docx) and Khmer slides |
| 9 | Low | UI strings | Hard-coded "YOLO11n • 42 classes", "42 classes" dashboard card | Dynamic from loaded model names (`_model_done`, dashboard refresh) |
| 10 | Low | `FONT = "Segoe UI"` | Missing on Linux/macOS (falls back unpredictably) | Platform-aware font selection (`Segoe UI` / `Helvetica Neue` / `DejaVu Sans`) |
| 11 | Low | Repo hygiene | `.venv`, runs, outputs, datasets could be committed; 9.5 MB webcam video committed; no `.gitignore` | Added `.gitignore` (venv, datasets, runs, outputs, history.csv); remove `outputs/` video from Git index before pushing |
| 12 | Low | History CSV / details | No model recorded per session | Added `model` field to history entries/CSV/details |

### 4.2 Remaining recommendations (not blocking the demo)

1. **Model resolution is configurable but fixed to two filenames** — if you use another weight file, set `YOLO_MODEL=models/your_model.pt`.
2. **Uploaded video is not saved as an annotated output video** — webcam recordings are saved to `outputs/`; uploaded video only displays boxes and saves history. If the report claims "save annotated video", add a `VideoWriter` to `VideoWorker` or phrase the feature as "frame-by-frame detection preview".
3. **No confidence-threshold slider in UI** — threshold is configurable via `YOLO_CONF` env var; could add a slider as a UX enhancement (low priority).
4. **Image detection runs on the Tk main thread** — ~0.1–0.3 s on CPU is acceptable; on a slow PC the UI pauses briefly. Could move to a worker thread later.
5. **Old screenshots/slides** show YOLO11n and outdated numbers — regenerate screenshots and slides after loading the YOLO26n weights (Figma screenshots in `docs/assets/` are ready to use).
6. **License attribution** — Ultralytics models are AGPL-3.0; dataset is CC BY 4.0. Cite both in the report and keep the model/dataset credits.

---

## 5. AI model configuration (current behavior)

- **Model preference:** `models/waste_classification_yolo26n.pt` → else `models/waste_classification_yolo11n.pt`; override `YOLO_MODEL`.
- **Device:** auto (`cuda:0` if available else `cpu`); override `YOLO_DEVICE=cpu|cuda:0`.
- **Thresholds / sizes:** `YOLO_CONF=0.25`, `YOLO_IMGSZ_IMAGE=640`, `YOLO_IMGSZ_STREAM=480`, `CAMERA_INDEX=0`.
- **Mapping:** all 42 legacy classes + 6 new dataset classes map to 6 material categories:
  - `biodegradable` → Organic
  - `cardboard`, `paper` → Paper & Cardboard
  - `glass` → Glass
  - `metal` → Metal
  - `plastic` → Plastic
  - anything unknown → Other (smoke test warns if a model class is unmapped)
- **Session stats:** image = detections in that image; video/webcam = peak-object frame snapshot (documented in README and UI).

---

## 6. Testing strategy (what to run before pushing and before the demo)

### 6.1 Automated tests (fast)

| Command | Checks | Expected |
|---|---|---|
| `python -m py_compile app.py train_garbage.py scripts/*.py` | Syntax | No errors |
| `python scripts/smoke_test.py` | Imports, model load, class mapping, all 8 legacy sample images, history consistency, Tkinter import | `SMOKE TEST PASSED` (with YOLO26n: 6 classes, all mapped) |
| `python app.py --selftest` | End-to-end inference with current model | `SELFTEST OK` |
| `python scripts/evaluate.py --model <weights> --data dataset/garbage6/data.yaml --split val --imgsz 320` | Precision/Recall/F1/mAP + JSON/CSV/MD in `reports/eval/` | Metrics saved |
| `python scripts/build_demo_media.py --model models/waste_classification_yolo26n.pt --data dataset/garbage6_cpu/data.yaml --splits val test` | Curates demo images/video matching model classes | `demo_media/` regenerated |
| GUI smoke (optional script) | All 5 pages construct, model loads, history consistent | `GUI SMOKE OK`, `YOLO26n • 6 classes • CPU` |

### 6.2 Manual functional test matrix (do on the demo PC too)

- [ ] **Dashboard:** loads, shows model name/classes/device, stats match history, recent activity shows entries.
- [ ] **Image Detection:** test `samples/demo_1_orig.png` → boxes + labels + confidence + total + material chips + inference time; entry appears in History; test a large phone photo and a no-object image.
- [ ] **Video Detection:** `samples/sample_waste_video.mp4` → progress moves, frames annotate, peak objects/categories update, Stop returns to dashboard, history saved with consistent total/categories/items.
- [ ] **Live Webcam:** camera opens, boxes track objects, FPS/time update, Stop saves session + `outputs/webcam_*.mp4`, history entry has relative path; test start/stop twice.
- [ ] **Detection History:** search, source filter, double-click details (shows model/total/average confidence/items), Export CSV opens/saves, Clear All asks confirmation.
- [ ] **Failure paths:** missing model → clear error; camera busy → friendly error; unsupported image/video → friendly error; history corrupted → app recovers.
- [ ] **Cross-platform:** run on the final demo PC (Windows) with a fresh clone; verify no hard-coded paths, camera backend works, Khmer font installed for slides.
- [ ] **Offline demo:** turn off Wi-Fi/Ethernet, start app (model is local; Ultralytics settings/fonts already cached).

### 6.3 Accuracy/evaluation checklist (rubric-critical)

- [ ] Dataset card: source, license, number of images/boxes per class, split sizes, image size, class mapping.
- [ ] Preprocessing description: COCO→YOLO conversion, normalization, invalid bbox filtering, augmentation settings.
- [ ] Training log (`results.csv`, loss curves, PR curves, confusion matrix) archived in `runs/`.
- [ ] Validation + test metrics table (overall and per-class): Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95.
- [ ] Confusion matrix and 3–5 qualitative predictions saved in `reports/`.
- [ ] Limitations and failure examples included (not only success images).

---

## 7. Rubric mapping & how to reach an A

| Rubric section | Points | What to include | Where it lives |
|---|---|---|---|
| 1. Topic selection | 10 | Current YOLO26n, waste-sorting need, 5 working features, realistic 6-class scope, your additions (history, CSV, multi-input, material mapping) | Intro + slides 1–3 |
| 2. Problem & objectives | 10 | Clear problem, measurable objectives + research questions (e.g., "Can fine-tuned YOLO26n achieve usable mAP@0.5 on 6 waste classes? What is CPU/GPU latency?") | Report §1–2, slides 2–3 |
| 3. Methodology & model | 15 | Pipeline flowchart, transfer learning, YOLO26n rationale, dataset preprocessing, training setup, metrics definitions | Report §3–6, slides 4–9 |
| 4. System development | 20 | Architecture diagram, UI screens (Dashboard/Image/Video/Webcam/History), code structure, error handling, stability tests, model integration | Report §7, slides 10–11, live demo |
| 5. Results & analysis | 15 | Real metrics table + per-class analysis + confusion matrix + PR curve + speed + qualitative demo + error cases + comparison/discussion | Report §8, slides 10–11 |
| 6. Research report | 10 | Structured report, IEEE citations, figures/tables, professional writing, academic honesty about pretrained model/dataset | `docs/REPORT_DRAFT.md` |
| 7. Presentation skills | 10 | Khmer slides with English keywords, 12–15 slides, 12–15 min timing, speaker notes, Q&A prep | `ReSort_AI_Presentation_KH.pptx` |
| 8. System demo | 10 | Reliable demo PC, offline data, rehearsed 3-minute flow, backup screenshots/video, clean history, Khmer font | `docs/DEMO_CHECKLIST.md` |

**Academic explanation of your approach (short version for Q&A):**

> "I use YOLO26n, a real-time single-stage object detector. Because training from scratch on a small university dataset would overfit and take too long, I apply transfer learning: start from COCO-pretrained YOLO26n, fine-tune it on a 6-class public garbage detection dataset (10,464 images) with YOLO-format bounding boxes, and validate with Precision, Recall, F1-score and mAP. The application groups predictions into six material categories and supports image, video, webcam and history workflows."

**Likely Q&A questions to prepare:**

1. Why YOLO26n instead of YOLO11n / Faster R-CNN / a classifier?
2. What is the difference between Precision, Recall, F1, mAP@0.5 and mAP@0.5:0.95?
3. What dataset did you use, how did you split it, and is there data leakage?
4. Did you train the model yourself? What were your epochs/batch/hardware/learning rate?
5. Why did you group 6 classes into material categories? How do you handle "other" waste?
6. What are the failure cases? How could you improve the model?
7. How is the system deployed / can it run without GPU or internet?
8. What is your own contribution vs. the public model/dataset?

---

## 8. Report & presentation outlines

### Report sections (fill with real numbers from `reports/eval/`)

1. **Introduction** — waste problem, AI/CV role, project goal, scope.
2. **Problem statement & objectives** — measurable objectives + research questions.
3. **Related work** — CNN detectors (two-stage vs one-stage), YOLO family evolution, YOLO26 improvements, waste-classification studies.
4. **Methodology** — system architecture flowchart (Input → Preprocess → YOLO26n → Post-process → Material mapping → UI/History), transfer learning.
5. **Dataset** — source (Roboflow GARBAGE CLASSIFICATION 3 via HF `keremberke/garbage-object-detection`), license CC BY 4.0, 10,464 images, split sizes, class distribution, 416×416, example annotations.
6. **Data preprocessing** — COCO→YOLO conversion, bbox normalization/clipping, invalid box filtering, augmentation, class mapping; note class imbalance (biodegradable dominates boxes).
7. **Model selection** — YOLO26n specs/innovations, why nano, comparison with YOLO11n, pretrained COCO → fine-tune.
8. **Training process** — environment (Colab T4 or CPU), epochs, batch, imgsz, optimizer (auto/MuSGD), patience, frozen/full, seeds, hardware, training curves.
9. **Validation** — split strategy, metrics definitions, threshold 0.25 for app demo vs validation protocol.
10. **Evaluation metrics** — formulas for Precision, Recall, F1, IoU, AP, mAP@0.5, mAP@0.5:0.95.
11. **Results & analysis** — overall + per-class table, confusion matrix, PR curves, training curves, latency/FPS, qualitative images, compare preliminary CPU vs full GPU if applicable.
12. **Limitations** — class imbalance, small/occluded objects, annotation noise, domain shift, 6-class grouping, CPU latency, no tracking.
13. **Future improvements** — more balanced data, more epochs/augmentation, test-time augmentation, INT8/ONNX/OpenVINO export, mobile/web deployment, conveyor integration, active learning.
14. **Conclusion** — answer objectives/research questions with measured outcomes.
15. **References** — IEEE style (Ultralytics YOLO26 docs/paper 2026, YOLO11, Jocher et al., Roboflow dataset, Redmon YOLO, Ren Faster R-CNN, etc.).

A full draft is in `docs/REPORT_DRAFT.md`.

### Slides (Khmer + English technical keywords, 13 slides)

1. Cover — Smart Garbage Classification Using YOLO26n
2. Problem & motivation (បញ្ហា និងហេតុផល)
3. Objectives & research questions (គោលបំណង)
4. Related work & background (Object Detection, YOLO family, YOLO26)
5. Methodology & system flow (Input → YOLO26n → Output)
6. Dataset & preprocessing (10,464 images, 6 classes, COCO→YOLO)
7. Model selection — YOLO26n architecture + why nano + transfer learning
8. Training setup (Colab T4, hyperparameters, training curves)
9. Evaluation metrics (Precision, Recall, F1-score, mAP)
10. Results — overall & per-class metrics + confusion matrix
11. System implementation — 5 screens (Dashboard, Image Detection, Video Detection, Live Webcam, Detection History)
12. Limitations, future work, conclusion
13. Thank you / Q&A / live demo

The 5 Figma screens requested are saved in `docs/assets/` as `figma_dashboard.png`, `figma_image_detection.png`, `figma_video_detection.png`, `figma_live_webcam.png`, `figma_detection_history.png`.

---

## 9. Final demo readiness (summary)

See `docs/DEMO_CHECKLIST.md` for the full step-by-step. Key points:

- Demo PC: Python 3.12 + `pip install -r requirements.txt` + `python app.py`; test before the day.
- Prefer a GPU PC if available (app auto-detects CUDA); otherwise CPU works at ~0.1–0.5 s/image at 640 px and ~5–10 FPS webcam at 480 px.
- `models/waste_classification_yolo26n.pt` is included (preliminary CPU fine-tune); copy the Colab full-train `best.pt` there when available.
- Use `demo_media/` for the demo (12 curated images with verified expected detections + `demo_garbage.mp4` + `previews/` + `README.md`); keep `samples/` as backup. No internet needed.
- Test webcam permissions; close heavy apps; set `YOLO_DEVICE=cpu` as an explicit fallback.
- Reset/seedy history for a clean demo (or keep curated entries); export CSV once in rehearsal.
- Install the Khmer font used by the slides (Noto Sans Khmer) on the demo PC; a PDF export is also provided as a visual backup.
- Have backup screenshots/short video in case hardware fails.
