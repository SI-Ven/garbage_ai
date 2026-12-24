# Final Demo Checklist — ReSort AI (Smart Garbage Classification Using YOLO26n)

Use this checklist **on the demo PC** at least one day before the presentation and again 30 minutes before.

---

## A. Prepare the demo PC (one-time)

- [ ] Install **Python 3.12** (Windows: python.org installer, tick *Add python.exe to PATH*, Tcl/Tk is included).
- [ ] Install **Git** and clone/pull the latest repo: `git clone https://github.com/SI-Ven/garbage_ai.git` (or `git pull`).
- [ ] Create & activate a virtual environment:
  ```bash
  python -m venv .venv
  .venv\Scripts\activate        # Windows
  # source .venv/bin/activate   # Linux/macOS
  ```
- [ ] Install dependencies:
  ```bash
  # CPU-only (works everywhere, ~200 MB torch):
  pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
  # If the demo PC has an NVIDIA GPU, install the CUDA build instead:
  # see https://pytorch.org/get-started/locally/  (then the app auto-uses cuda:0)

  pip install -r requirements.txt
  ```
- [ ] Confirm models are present:
  - [ ] `models/waste_classification_yolo26n.pt` (included preliminary CPU fine-tune; replace with Colab full-train `best.pt` when available — preferred)
  - [ ] `models/waste_classification_yolo11n.pt` (fallback baseline, already in repo)
- [ ] Confirm demo media are present (already in repo):
  - [ ] `demo_media/images/demo_01…demo_12` (curated images matching the 6 YOLO26n classes — see `demo_media/README.md` for expected counts)
  - [ ] `demo_media/demo_garbage.mp4` (36 s curated demo video)
  - [ ] `demo_media/previews/` + `demo_media/contact_sheet.jpg`
  - [ ] Backup: `samples/demo_1_orig.png` … `demo_8_orig.png`, `samples/sample_waste_video.mp4`
- [ ] Copy the latest `samples/` and `models/` if you trained on another PC.
- [ ] Install **Noto Sans Khmer** font (bundled in `fonts/` or Google Fonts) so the presentation slides render Khmer correctly.
- [ ] Test **webcam** in the OS camera app first (close Teams/Zoom/Browser tabs using the camera).
- [ ] Run the checks:
  ```bash
  python -m py_compile app.py train_garbage.py scripts/*.py
  python scripts/smoke_test.py
  python app.py --selftest
  ```
  Expected: `SMOKE TEST PASSED`, `SELFTEST OK`, and `demo_1_orig.png` shows 6 objects.
  On this Linux dev PC use `./run_py.sh scripts/smoke_test.py` and `./run_app.sh --selftest`.
- [ ] Start the app: `python app.py` — confirm sidebar shows **`YOLO26n • 6 classes • CPU/GPU`** and the top badge shows **`YOLO26n Online`**.
- [ ] Open `demo_media/previews/` and match each curated image to its expected counts in `demo_media/README.md`.
- [ ] Rehearse **once with Wi-Fi/Ethernet turned off** (everything must work offline).

> **This Linux PC note:** because `python3-tk` cannot be installed without sudo here, use `./run_app.sh` (sets the local Tk library paths and launches the venv Python). On a normal PC with Tkinter, `python app.py` is enough.

---

## B. 30 minutes before the demo

- [ ] Close Chrome/VS Code/Teams and other CPU-heavy apps (CPU inference latency spikes when the machine is busy).
- [ ] Plug in power; disable sleep/screensaver; set volume/display as needed.
- [ ] Test camera in the exact room/lighting; avoid strong backlight; prepare 3–4 real objects (plastic bottle, can, paper/cardboard, glass jar if available).
- [ ] Launch app and wait for the green status **`YOLO26n Ready`** (or the actual loaded model).
- [ ] Open Dashboard → check stats & recent activity.
- [ ] Run Image Detection on `demo_media/images/demo_06_plasticx2.jpg` → expect **Plastic ×2, avg ~78%**; then `demo_media/images/demo_03_glassx4.jpg` → **Glass ×4, avg ~89%**.
- [ ] Run Video Detection on `demo_media/demo_garbage.mp4` for a few seconds (36 s total; ~20 s processing on CPU). Backup: `samples/sample_waste_video.mp4`.
- [ ] Start Live Webcam and confirm camera opens; stop it so it saves a session.
- [ ] Open Detection History → search/filter → double-click a row → Export CSV.
- [ ] Decide whether to start with a clean history or curated demo history (Settings → Clear All removes it permanently; `history.json` can be backed up/restored).
- [ ] Have the presentation open in Presenter mode + PDF backup and screenshots ready.
- [ ] Have a short backup screen recording of the working demo in case camera/laptop fails.

---

## C. Suggested live demo flow (~3–4 minutes)

1. **Dashboard (20 s):** show total sessions/objects, most detected material, model status (`YOLO26n Online`), recent activity.
2. **Image Detection (60 s):** upload `demo_media/images/demo_06_plasticx2.jpg` (Plastic ×2, ~78%) then a multi-class one `demo_media/images/demo_07_biodegradablex1-glassx1.jpg` (Organic ×1 + Glass ×1) or `demo_media/images/demo_01_biodegradablex9.jpg` (Organic ×9) → point out bounding boxes, per-object class + confidence, total count, material summary chips, inference time, recycling tip, saved detection ID.
3. **Video Detection (45 s):** upload `demo_media/demo_garbage.mp4` → show live boxes, progress, peak objects, categories, completion saved to history.
4. **Live Webcam (45 s):** press Start Webcam, hold a plastic bottle / metal can / cardboard / paper in good light → live boxes + FPS + objects in frame; press Stop Webcam to save session/recording.
5. **History (30 s):** show the three new sessions, search/filter, double-click details, Export CSV.
6. **Q&A backup:** show `reports/eval/` metrics table + confusion matrix / PR curve and training curves.

---

## D. Troubleshooting

| Symptom | Fix |
|---|---|
| `No module named tkinter` (Linux) | `sudo apt install python3-tk` or use `./run_app.sh` on this PC |
| `No module named ultralytics` / `torch` | Activate the venv and `pip install -r requirements.txt` |
| App says "Model error" | Check `models/` file exists and name is correct; run `python scripts/smoke_test.py` |
| Webcam cannot open | Close apps using camera; set `CAMERA_INDEX=1` (or 0) before launching; on Linux ensure user is in `video` group |
| Very slow inference | Close heavy apps; check model is using CPU; reduce `YOLO_IMGSZ_STREAM=416` / `YOLO_IMGSZ_IMAGE=512`; on GPU verify `torch.cuda.is_available()` |
| Video codec error | Use MP4/H.264 (`samples/sample_waste_video.mp4` works); convert with ffmpeg if needed |
| History looks inconsistent | Delete `history.json` or use Clear All; new sessions are saved as consistent snapshots |
| Slides show boxes/tofu instead of Khmer | Install **Noto Sans Khmer** font (or open the provided PDF) |
| Wrong model shown in UI | Check which `.pt` is in `models/`; app prefers `waste_classification_yolo26n.pt`; force with `YOLO_MODEL=models/...` |
| Model accidentally runs on CPU on a GPU PC | Install CUDA PyTorch; check `python -c "import torch; print(torch.cuda.is_available())"` |

---

## E. After the demo

- [ ] Stop workers cleanly (Stop Webcam / Stop video) so history/recordings save.
- [ ] Optional: copy `history.json` and `outputs/` recording as evidence.
- [ ] Do not commit runtime `outputs/` or `.venv/`; commit only source, scripts, docs, report, slides and weights.
- [ ] Push final version:
  ```bash
  git status
  git add .
  git commit -m "Add YOLO26n pipeline, evaluation, docs and Khmer slides"
  git push origin main
  ```
- [ ] On the demo PC confirm `git pull` gets the same version and re-run `scripts/smoke_test.py`.
