"""
ReSort AI — Smart Garbage Classification (YOLO Object Detection)
================================================================
Run:   python app.py

Features:
  Dashboard | Image Detection | Video Detection | Live Webcam | Detection History
  - Multiple garbage objects detected per image / video frame / webcam frame
  - Shows: detected class, confidence, count per class, total objects, inference time
  - Every session is saved to history.json (and can be exported to history.csv)

Model:
  models/waste_classification_yolo26n.pt  (preferred: Ultralytics YOLO26n fine-tuned for waste)
  models/waste_classification_yolo11n.pt  (fallback: bundled YOLO11n fine-tuned on 42 waste classes)
  Detects garbage items / materials and groups them into 6 material categories:
  Plastic, Glass, Metal, Paper & Cardboard, Organic, Other
"""

import csv
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

try:
    import torch
    from ultralytics import YOLO
except Exception as exc:  # pragma: no cover
    raise SystemExit("Please install the requirements first:  pip install -r requirements.txt\n"
                     f"Error: {exc}")

# ----------------------------------------------------------------------------
# Paths & settings
# ----------------------------------------------------------------------------
BASE = Path(__file__).resolve().parent
MODELS = BASE / "models"
SAMPLES = BASE / "samples"
OUTPUTS = BASE / "outputs"
HISTORY_FILE = BASE / "history.json"
HISTORY_CSV = BASE / "history.csv"


def resolve_model_path() -> Path:
    """Pick model weights: YOLO_MODEL env var > YOLO26n weights > bundled YOLO11n."""
    env_model = os.environ.get("YOLO_MODEL", "").strip()
    if env_model:
        p = Path(env_model)
        return p if p.is_absolute() else (BASE / p).resolve()
    candidates = [
        MODELS / "waste_classification_yolo26n.pt",
        MODELS / "waste_classification_yolo11n.pt",
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


def resolve_device() -> str:
    """Allow YOLO_DEVICE override; otherwise use CUDA when available, else CPU."""
    env_device = os.environ.get("YOLO_DEVICE", "").strip()
    if env_device:
        return env_device
    try:
        if torch.cuda.is_available():
            return "cuda:0"
    except Exception:
        pass
    return "cpu"


def model_label_from_path(path) -> str:
    stem = Path(path).stem.lower()
    if "yolo26" in stem:
        return "YOLO26n"
    if "yolo11" in stem:
        return "YOLO11n"
    return Path(path).stem


MODEL_PATH = resolve_model_path()
DEVICE = resolve_device()
CAMERA = int(os.environ.get("CAMERA_INDEX", "0"))
CONF_THRESHOLD = float(os.environ.get("YOLO_CONF", "0.25"))
IMGSZ_IMAGE = int(os.environ.get("YOLO_IMGSZ_IMAGE", "640"))
IMGSZ_STREAM = int(os.environ.get("YOLO_IMGSZ_STREAM", "480"))

# ----------------------------------------------------------------------------
# Light, clean UI theme (inspired by ReSort AI Figma design)
# ----------------------------------------------------------------------------
if sys.platform.startswith("win"):
    FONT = "Segoe UI"
elif sys.platform == "darwin":
    FONT = "Helvetica Neue"
else:
    FONT = "DejaVu Sans"
C_BG = "#f4f6f3"
C_PANEL = "#ffffff"
C_BORDER = "#e1e9e2"
C_SIDEBAR = "#143d31"
C_SIDEBAR_HOVER = "#1b4a3c"
C_SIDEBAR_ACTIVE = "#2a6b55"
C_SIDEBAR_TEXT = "#e9f4ee"
C_SIDEBAR_MUTED = "#9fc0b2"
C_TEXT = "#16241f"
C_MUTED = "#6b7a73"
C_GREEN = "#1e7a5a"
C_GREEN_BRIGHT = "#2ea87a"
C_GREEN_SOFT = "#e7f5ee"
C_BLUE = "#2b8fd6"
C_BLUE_SOFT = "#e6f2fb"
C_AMBER = "#d97706"
C_AMBER_SOFT = "#fdf1e0"
C_RED = "#ef4444"

# 6 material categories shown in the app (each specific detected item maps to one)
MATERIALS = {
    "plastic": {
        "display": "Plastic", "hex": "#2b8fd6", "bgr": (214, 143, 43),
        "soft_bg": "#e6f2fb", "soft_fg": "#1f6ea8",
        "tip": "Plastic — rinse and place in the plastic recycling bin.",
        "examples": "Bottles, bags, cups, caps",
    },
    "glass": {
        "display": "Glass", "hex": "#0e9f9f", "bgr": (159, 159, 14),
        "soft_bg": "#e0f4f4", "soft_fg": "#0b7373",
        "tip": "Glass — handle carefully and place in the glass recycling bin.",
        "examples": "Glass bottles & jars",
    },
    "metal": {
        "display": "Metal", "hex": "#64748b", "bgr": (139, 116, 100),
        "soft_bg": "#eef2f6", "soft_fg": "#475569",
        "tip": "Metal — rinse cans/tins and place in the metal recycling bin.",
        "examples": "Cans, tin, foil, caps",
    },
    "paper": {
        "display": "Paper & Cardboard", "hex": "#d97706", "bgr": (6, 119, 217),
        "soft_bg": "#fdf1e0", "soft_fg": "#a85c05",
        "tip": "Paper & cardboard — keep dry and place in the paper recycling bin.",
        "examples": "Cardboard, paper, cups",
    },
    "organic": {
        "display": "Organic", "hex": "#22a06b", "bgr": (107, 160, 34),
        "soft_bg": "#e7f6ef", "soft_fg": "#177a52",
        "tip": "Organic — put it in the compost / green organic bin.",
        "examples": "Food scraps, biomass",
    },
    "other": {
        "display": "Other", "hex": "#8b5cf6", "bgr": (246, 92, 139),
        "soft_bg": "#f1ebfd", "soft_fg": "#6d28d9",
        "tip": "Other waste — sort separately or place in general trash.",
        "examples": "Electronics, textile, wood",
    },
}
MATERIAL_ORDER = ["plastic", "glass", "metal", "paper", "organic", "other"]

# The model has 42 item classes — map each one to its material category
CLASS_TO_MATERIAL = {
    "aerosols": "metal", "aluminum can": "metal", "aluminum caps": "metal",
    "cardboard": "paper", "cellulose": "paper", "ceramic": "other",
    "combined plastic": "plastic", "container for household chemicals": "plastic",
    "disposable tableware": "plastic", "electronics": "other", "foil": "metal",
    "furniture": "other", "glass bottle": "glass", "iron utensils": "metal",
    "liquid": "other", "metal shavings": "metal", "milk bottle": "plastic",
    "organic": "organic", "paper bag": "paper", "paper cups": "paper",
    "paper shavings": "paper", "paper": "paper", "papier mache": "paper",
    "plastic bag": "plastic", "plastic bottle": "plastic", "plastic can": "plastic",
    "plastic canister": "plastic", "plastic caps": "plastic", "plastic cup": "plastic",
    "plastic shaker": "plastic", "plastic shavings": "plastic", "plastic toys": "plastic",
    "postal packaging": "plastic", "printing industry": "paper", "scrap metal": "metal",
    "stretch film": "plastic", "tetra pack": "paper", "textile": "other",
    "tin": "metal", "unknown plastic": "plastic", "wood": "other",
    "zip plastic bag": "plastic",
    # 6-class public garbage dataset + generic material names
    "biodegradable": "organic", "plastic": "plastic", "glass": "glass",
    "metal": "metal", "trash": "other", "residual": "other",
    "recyclable": "other", "other": "other",
}


def material_of(name):
    return CLASS_TO_MATERIAL.get(str(name).strip().lower(), "other")


def item_display(name):
    s = str(name).strip()
    return s[:1].upper() + s[1:] if s else s


def cls_display(name):
    """Display name for a material key (plastic/glass/...) or a detected item."""
    key = str(name).strip().lower()
    if key in MATERIALS:
        return MATERIALS[key]["display"]
    return item_display(name)


def cls_color(name):
    return MATERIALS.get(str(name).strip().lower(), {}).get("hex", "#64748b")


def style_for_item(name):
    return MATERIALS[material_of(name)]


# ----------------------------------------------------------------------------
# History helpers
# ----------------------------------------------------------------------------
def load_history():
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(entries):
    HISTORY_FILE.write_text(json.dumps(entries[:200], ensure_ascii=False, indent=2), encoding="utf-8")


def next_detection_id(entries):
    highest = 0
    for e in entries:
        did = str(e.get("id", ""))
        if did.startswith("DET-"):
            try:
                highest = max(highest, int(did[4:]))
            except ValueError:
                pass
    return f"DET-{highest + 1:04d}"


def add_history_entry(source, filename, categories, total_objects, avg_conf, extra=None):
    entries = load_history()
    now = datetime.now()
    entry = {
        "id": next_detection_id(entries),
        "source": source,
        "file": filename,
        "categories": {k: int(v) for k, v in categories.items() if int(v) > 0},
        "total_objects": int(total_objects),
        "avg_confidence": round(float(avg_conf), 3),
        "date": now.strftime("%d %b %Y"),
        "time": now.strftime("%H:%M"),
        "status": "Complete",
    }
    if extra:
        entry.update(extra)
    entries.insert(0, entry)
    save_history(entries)
    return entry


def export_history_csv():
    entries = load_history()
    fields = ["ID", "Source", "File", "Model", "Material Summary", "Detected Items", "Total Objects",
              "Avg Confidence", "Date", "Time", "Status"]
    with open(HISTORY_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        for e in entries:
            cats = ", ".join(f"{cls_display(k)} x{v}" for k, v in e.get("categories", {}).items())
            items = ", ".join(f"{item_display(k)} x{v}" for k, v in e.get("items", {}).items())
            writer.writerow([
                e.get("id", ""), e.get("source", ""), e.get("file", ""), e.get("model", ""),
                cats, items, e.get("total_objects", 0),
                f"{e.get('avg_confidence', 0) * 100:.1f}%",
                e.get("date", ""), e.get("time", ""), e.get("status", "Complete"),
            ])
    return HISTORY_CSV


# ----------------------------------------------------------------------------
# Detection + drawing helpers
# ----------------------------------------------------------------------------
def detect_objects(model, frame, imgsz, conf=CONF_THRESHOLD, device=None):
    """Run YOLO detection and return (list of detections, total_ms)."""
    t0 = time.perf_counter()
    res = model.predict(frame, conf=conf, imgsz=imgsz, verbose=False,
                        device=device or DEVICE)[0]
    total_ms = (time.perf_counter() - t0) * 1000.0
    names = res.names
    dets = []
    boxes = res.boxes
    if boxes is not None and len(boxes):
        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()
        classes = boxes.cls.cpu().numpy().astype(int)
        for (x1, y1, x2, y2), c, cl in zip(xyxy, confs, classes):
            name = str(names.get(int(cl), cl))
            dets.append({
                "class": name,
                "material": material_of(name),
                "conf": float(c),
                "xyxy": (int(x1), int(y1), int(x2), int(y2)),
            })
    dets.sort(key=lambda d: d["conf"], reverse=True)
    return dets, total_ms


def summarize(dets):
    """Return (material_counts, avg_confidence)."""
    counts = {}
    for d in dets:
        mat = d.get("material") or material_of(d["class"])
        counts[mat] = counts.get(mat, 0) + 1
    avg = sum(d["conf"] for d in dets) / len(dets) if dets else 0.0
    return counts, avg


def item_counts(dets):
    """Return counts for each specific detected item class."""
    counts = {}
    for d in dets:
        counts[d["class"]] = counts.get(d["class"], 0) + 1
    return counts


def draw_detections(frame, dets, show_hud=True):
    """Draw clean boxes + label pills on a copy of the frame."""
    out = frame.copy()
    h, w = out.shape[:2]
    scale = max(0.55, w / 1500.0)
    thick = max(2, int(round(w / 520.0)))

    # light dim of the image so boxes pop
    overlay = out.copy()
    cv2.rectangle(overlay, (0, 0), (w, h), (15, 22, 18), -1)
    cv2.addWeighted(overlay, 0.06, out, 0.94, 0, dst=out)

    for d in dets:
        x1, y1, x2, y2 = d["xyxy"]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w - 1, x2), min(h - 1, y2)
        style = style_for_item(d["class"])
        color = style.get("bgr", (90, 160, 90))
        cv2.rectangle(out, (x1, y1), (x2, y2), color, thick, cv2.LINE_AA)
        # corner accents
        L = max(10, min(x2 - x1, y2 - y1) // 5)
        for cx, cy, dx, dy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
            cv2.line(out, (cx, cy), (cx + dx * L, cy), color, thick + 1, cv2.LINE_AA)
            cv2.line(out, (cx, cy), (cx, cy + dy * L), color, thick + 1, cv2.LINE_AA)

        short_name = item_display(d["class"])
        if len(short_name) > 20:
            short_name = short_name[:18] + "…"
        label = f"{short_name}  {d['conf'] * 100:.0f}%"
        (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX, 0.55 * scale + 0.2, 2)
        pad_x, pad_y = 8, 5
        bw, bh = tw + pad_x * 2, th + base + pad_y * 2
        lx = max(4, min(x1, w - bw - 4))
        ly = y1 - bh - 4
        if ly < 4:
            ly = min(h - bh - 4, y1 + 4)
        cv2.rectangle(out, (lx, ly), (lx + bw, ly + bh), color, -1, cv2.LINE_AA)
        cv2.putText(out, label, (lx + pad_x, ly + pad_y + th), cv2.FONT_HERSHEY_DUPLEX,
                    0.55 * scale + 0.2, (255, 255, 255), 2, cv2.LINE_AA)

    if show_hud:
        hud = f"ReSort AI  •  {len(dets)} object{'s' if len(dets) != 1 else ''}"
        (tw, th), _ = cv2.getTextSize(hud, cv2.FONT_HERSHEY_DUPLEX, 0.62, 2)
        x1, y1 = 14, 14
        cv2.rectangle(out, (x1, y1), (x1 + tw + 24, y1 + th + 18), (16, 32, 26), -1, cv2.LINE_AA)
        cv2.putText(out, hud, (x1 + 12, y1 + th + 7), cv2.FONT_HERSHEY_DUPLEX,
                    0.62, (120, 240, 180), 2, cv2.LINE_AA)
    return out


def fit_photo(bgr, box_w, box_h, bg=(238, 242, 238)):
    """Convert a BGR image into a PhotoImage that fits inside box_w x box_h."""
    if bgr is None:
        img = Image.new("RGB", (box_w, box_h), tuple(bg[::-1]))
        return ImageTk.PhotoImage(img)
    h, w = bgr.shape[:2]
    scale = min(box_w / w, box_h / h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    resized = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.full((box_h, box_w, 3), bg, dtype=np.uint8)
    y0 = (box_h - nh) // 2
    x0 = (box_w - nw) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = resized
    rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
    return ImageTk.PhotoImage(Image.fromarray(rgb))


def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model file not found: {MODEL_PATH}\n"
            "Put the trained weight file into the models/ folder."
        )
    return YOLO(str(MODEL_PATH))


# ----------------------------------------------------------------------------
# Worker threads (Video & Webcam)
# ----------------------------------------------------------------------------
def open_camera():
    """Open the webcam with a platform-appropriate backend."""
    if sys.platform.startswith("win"):
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    elif sys.platform == "darwin":
        backends = [cv2.CAP_AVFOUNDATION, cv2.CAP_ANY]
    else:
        backends = [cv2.CAP_V4L2, cv2.CAP_ANY]
    for backend in backends:
        cap = cv2.VideoCapture(CAMERA, backend)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            return cap
        cap.release()
    return None


class VideoWorker(threading.Thread):
    def __init__(self, sid, model, path, ui_queue, stop_event):
        super().__init__(daemon=True)
        self.sid = sid
        self.model = model
        self.path = path
        self.q = ui_queue
        self.stop_event = stop_event

    def put(self, kind, data=None):
        self.q.put((self.sid, kind, data))

    def run(self):
        cap = None
        try:
            cap = cv2.VideoCapture(str(self.path))
            if not cap.isOpened():
                self.put("error", "Cannot open this video file.")
                return
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
            duration = total_frames / fps if fps else 0.0
            stride = max(1, int(round(fps / 6.0)))  # analyse ~6 frames per second

            # Session summary = snapshot of the frame with the most objects, so
            # total_objects == sum(categories) == sum(items) and history stays consistent.
            peak_total = 0
            peak_by_class = {}
            peak_items = {}
            conf_sum, conf_n = 0.0, 0
            frame_idx = 0
            processed = 0
            last_frame = None
            last_dets = []

            while not self.stop_event.is_set():
                ok, frame = cap.read()
                if not ok:
                    break
                if frame_idx % stride == 0:
                    dets, _ = detect_objects(self.model, frame, IMGSZ_STREAM)
                    counts, _ = summarize(dets)
                    items = item_counts(dets)
                    total = len(dets)
                    if total > peak_total:
                        peak_total = total
                        peak_by_class = dict(counts)
                        peak_items = dict(items)
                    for d in dets:
                        conf_sum += d["conf"]
                        conf_n += 1
                    annotated = draw_detections(frame, dets)
                    last_frame, last_dets = annotated, dets
                    processed += 1
                    t_sec = frame_idx / fps if fps else 0.0
                    self.put("frame", {
                        "frame": annotated,
                        "dets": dets,
                        "objects": total,
                        "peak": peak_total,
                        "peak_classes": dict(peak_by_class),
                        "time": t_sec,
                        "duration": duration,
                        "progress": (frame_idx / total_frames) if total_frames else 0.0,
                        "processed": processed,
                    })
                frame_idx += 1
                if total_frames and frame_idx > total_frames:
                    break

            avg_conf = conf_sum / conf_n if conf_n else 0.0
            self.put("done", {
                "total_objects": peak_total,
                "categories": dict(peak_by_class),
                "items": dict(peak_items),
                "avg_conf": avg_conf,
                "duration": duration,
                "processed": processed,
                "frames": frame_idx,
            })
        except Exception as exc:
            self.put("error", f"Video error: {exc}")
        finally:
            if cap is not None:
                cap.release()


class WebcamWorker(threading.Thread):
    def __init__(self, sid, model, ui_queue, stop_event):
        super().__init__(daemon=True)
        self.sid = sid
        self.model = model
        self.q = ui_queue
        self.stop_event = stop_event

    def put(self, kind, data=None):
        self.q.put((self.sid, kind, data))

    def run(self):
        cap = None
        writer = None
        out_path = None
        try:
            cap = open_camera()
            if cap is None:
                self.put("error", "Cannot open webcam (camera 0). Close other apps using the camera.")
                return
            OUTPUTS.mkdir(exist_ok=True)
            out_path = OUTPUTS / f"webcam_{datetime.now():%Y%m%d_%H%M%S}.mp4"
            ok, frame = cap.read()
            if not ok:
                self.put("error", "Webcam frame not received.")
                return
            fh, fw = frame.shape[:2]
            writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), 8.0, (fw, fh))
            if not writer.isOpened():
                writer = None
                out_path = None

            start = time.time()
            prev = start
            peak_total = 0
            peak_by_class = {}
            peak_items = {}
            conf_sum, conf_n = 0.0, 0
            frames_sent = 0
            rel_out = out_path.relative_to(BASE).as_posix() if out_path else ""

            while not self.stop_event.is_set():
                ok, frame = cap.read()
                if not ok:
                    break
                frame = cv2.flip(frame, 1)
                dets, _ = detect_objects(self.model, frame, IMGSZ_STREAM)
                counts, _ = summarize(dets)
                items = item_counts(dets)
                total = len(dets)
                if total > peak_total:
                    peak_total = total
                    peak_by_class = dict(counts)
                    peak_items = dict(items)
                for d in dets:
                    conf_sum += d["conf"]
                    conf_n += 1
                annotated = draw_detections(frame, dets)
                # recording indicator + stats
                cv2.circle(annotated, (fw - 96, 30), 7, (80, 80, 240), -1, cv2.LINE_AA)
                cv2.putText(annotated, "REC", (fw - 82, 37), cv2.FONT_HERSHEY_DUPLEX,
                            0.62, (255, 255, 255), 2, cv2.LINE_AA)
                if writer is not None:
                    writer.write(annotated)

                now = time.time()
                fps_live = 1.0 / max(now - prev, 1e-6)
                prev = now
                frames_sent += 1
                self.put("frame", {
                    "frame": annotated,
                    "dets": dets,
                    "objects": total,
                    "peak": peak_total,
                    "peak_classes": dict(peak_by_class),
                    "fps": fps_live,
                    "elapsed": now - start,
                    "output": rel_out,
                })
                time.sleep(0.01)

            avg_conf = conf_sum / conf_n if conf_n else 0.0
            self.put("done", {
                "total_objects": peak_total,
                "categories": dict(peak_by_class),
                "items": dict(peak_items),
                "avg_conf": avg_conf,
                "duration": time.time() - start,
                "output": rel_out,
                "frames": frames_sent,
            })
        except Exception as exc:
            self.put("error", f"Webcam error: {exc}")
        finally:
            if cap is not None:
                cap.release()
            if writer is not None:
                writer.release()


# ----------------------------------------------------------------------------
# Main Tkinter application
# ----------------------------------------------------------------------------
class GarbageApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ReSort AI — Smart Garbage Classification")
        self.root.geometry("1360x800")
        self.root.minsize(1220, 740)
        self.root.configure(bg=C_BG)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.model = None
        self.model_ready = False
        self.model_error = None
        self.model_name = model_label_from_path(MODEL_PATH)
        self.model_classes = 0
        self.model_result = queue.Queue()

        self.worker = None
        self.stop_event = threading.Event()
        self.ui_queue = queue.Queue()
        self.session_id = 0
        self.current_mode = None

        self.active_nav = None
        self.nav_buttons = {}
        self._photos = {}

        # image view state
        self.img_original = None
        self.img_result = None
        self.img_name = ""

        # live view widgets
        self.video_label = None
        self.webcam_label = None
        self.progress_canvas = None
        self.progress_fill = None
        self.time_label = None
        self.result_widgets = {}

        self._setup_styles()
        self._build_shell()
        self._tick_clock()
        self._load_model_async()
        self.show_dashboard()
        self.root.after(20, self._process_queue)

        if "--uitest" in sys.argv:
            self.root.withdraw()
            self.root.after(800, self._uitest)

    # ---------------- styling / shell ----------------
    def _setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Light.Treeview",
                        background=C_PANEL, fieldbackground=C_PANEL,
                        foreground=C_TEXT, rowheight=34, borderwidth=0,
                        font=(FONT, 10))
        style.map("Light.Treeview",
                  background=[("selected", C_GREEN_SOFT)],
                  foreground=[("selected", C_GREEN)])
        style.configure("Light.Treeview.Heading",
                        background="#f1f5f1", foreground=C_MUTED,
                        relief="flat", font=(FONT, 8, "bold"), padding=(8, 8))
        style.map("Light.Treeview.Heading", background=[("active", "#e7eee8")])
        style.layout("Light.Treeview", [("Light.Treeview.treearea", {"sticky": "nswe"})])
        style.configure("Light.Vertical.TScrollbar", background="#cbd5cf", troughcolor="#f1f5f1",
                        bordercolor="#f1f5f1", arrowcolor=C_MUTED, darkcolor="#cbd5cf",
                        lightcolor="#cbd5cf", gripcount=0)
        style.map("Light.Vertical.TScrollbar", background=[("active", "#9fb3a8")])
        style.configure("Light.Horizontal.TProgressbar", troughcolor="#e7eee8",
                        background=C_GREEN_BRIGHT, bordercolor="#e7eee8",
                        lightcolor=C_GREEN_BRIGHT, darkcolor=C_GREEN_BRIGHT, thickness=8)

    def _build_shell(self):
        # Sidebar
        self.sidebar = tk.Frame(self.root, bg=C_SIDEBAR, width=228)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.pack_propagate(False)
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(self.sidebar, bg=C_SIDEBAR)
        brand.pack(fill="x", padx=20, pady=(22, 16))
        logo_row = tk.Frame(brand, bg=C_SIDEBAR)
        logo_row.pack(anchor="w")
        tk.Label(logo_row, text="♻", bg=C_GREEN_BRIGHT, fg=C_SIDEBAR,
                 font=(FONT, 16, "bold"), width=2, height=1).pack(side="left")
        tk.Label(logo_row, text="  ReSort AI", bg=C_SIDEBAR, fg="#ffffff",
                 font=(FONT, 17, "bold")).pack(side="left")
        tk.Label(brand, text="SMART WASTE DETECTION", bg=C_SIDEBAR, fg=C_SIDEBAR_MUTED,
                 font=(FONT, 7, "bold")).pack(anchor="w", pady=(6, 0))

        tk.Frame(self.sidebar, bg="#1e4d3f", height=1).pack(fill="x", padx=18, pady=(2, 8))
        tk.Label(self.sidebar, text="MENU", bg=C_SIDEBAR, fg=C_SIDEBAR_MUTED,
                 font=(FONT, 7, "bold")).pack(anchor="w", padx=22, pady=(8, 6))

        nav_items = [
            ("dashboard", "Dashboard"),
            ("image", "Image Detection"),
            ("video", "Video Detection"),
            ("webcam", "Live Webcam"),
            ("history", "Detection History"),
        ]
        for key, label in nav_items:
            btn = tk.Button(self.sidebar, text=f"   {label}", anchor="w",
                            bg=C_SIDEBAR, fg=C_SIDEBAR_TEXT, activebackground=C_SIDEBAR_HOVER,
                            activeforeground="#ffffff", bd=0, relief="flat",
                            highlightthickness=0, font=(FONT, 10, "bold"),
                            padx=6, pady=10, cursor="hand2",
                            command=lambda k=key: self.on_nav(k))
            btn.pack(fill="x", padx=12, pady=2)
            btn.bind("<Enter>", lambda e, b=btn, k=key: self._hover_nav(b, k, True))
            btn.bind("<Leave>", lambda e, b=btn, k=key: self._hover_nav(b, k, False))
            self.nav_buttons[key] = btn

        status = tk.Frame(self.sidebar, bg="#1a493b", padx=12, pady=10)
        status.pack(side="bottom", fill="x", padx=14, pady=14)
        tk.Label(status, text="MODEL STATUS", bg="#1a493b", fg=C_SIDEBAR_MUTED,
                 font=(FONT, 7, "bold")).pack(anchor="w")
        row = tk.Frame(status, bg="#1a493b")
        row.pack(anchor="w", pady=(5, 1))
        self.status_dot = tk.Canvas(row, width=12, height=12, bg="#1a493b", highlightthickness=0)
        self.status_dot.pack(side="left")
        self.status_dot_id = self.status_dot.create_oval(2, 2, 10, 10, fill="#fbbf24", outline="")
        self.status_text = tk.Label(row, text="Loading model...", bg="#1a493b", fg="#ffffff",
                                    font=(FONT, 9, "bold"))
        self.status_text.pack(side="left", padx=(5, 0))
        self.model_info_label = tk.Label(status, text=f"{self.model_name}  •  loading...",
                                         bg="#1a493b", fg=C_SIDEBAR_MUTED, font=(FONT, 8))
        self.model_info_label.pack(anchor="w", pady=(2, 0))

        # Main area
        main = tk.Frame(self.root, bg=C_BG)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)

        topbar = tk.Frame(main, bg=C_PANEL, height=54)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)
        topbar.grid_columnconfigure(0, weight=1)
        self.breadcrumb = tk.Label(topbar, text="Workspace   ›   Dashboard", bg=C_PANEL,
                                   fg=C_MUTED, font=(FONT, 10))
        self.breadcrumb.grid(row=0, column=0, sticky="w", padx=26, pady=16)
        self.clock_label = tk.Label(topbar, text="", bg=C_PANEL, fg=C_MUTED, font=(FONT, 9))
        self.clock_label.grid(row=0, column=1, sticky="e", padx=(0, 22), pady=16)
        badge = tk.Frame(topbar, bg=C_GREEN_SOFT, padx=10, pady=5)
        badge.grid(row=0, column=2, sticky="e", padx=(0, 20), pady=12)
        self.badge_dot = tk.Label(badge, text="●", bg=C_GREEN_SOFT, fg=C_GREEN_BRIGHT,
                                  font=(FONT, 10))
        self.badge_dot.pack(side="left")
        self.badge_label = tk.Label(badge, text=" Model Online", bg=C_GREEN_SOFT, fg=C_GREEN,
                                    font=(FONT, 8, "bold"))
        self.badge_label.pack(side="left")
        tk.Frame(main, bg=C_BORDER, height=1).grid(row=0, column=0, sticky="sew")

        self.content = tk.Frame(main, bg=C_BG)
        self.content.grid(row=1, column=0, sticky="nsew", padx=26, pady=(18, 18))
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        head = tk.Frame(self.content, bg=C_BG)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.eyebrow = tk.Label(head, text="OVERVIEW", bg=C_BG, fg=C_GREEN_BRIGHT,
                                font=(FONT, 8, "bold"))
        self.eyebrow.pack(anchor="w")
        self.page_title = tk.Label(head, text="Dashboard", bg=C_BG, fg=C_TEXT,
                                   font=(FONT, 22, "bold"))
        self.page_title.pack(anchor="w", pady=(1, 0))
        self.page_subtitle = tk.Label(head, text="", bg=C_BG, fg=C_MUTED,
                                      font=(FONT, 10))
        self.page_subtitle.pack(anchor="w", pady=(1, 0))

        self.view = tk.Frame(self.content, bg=C_BG)
        self.view.grid(row=1, column=0, sticky="nsew")
        self.view.grid_rowconfigure(0, weight=1)
        self.view.grid_columnconfigure(0, weight=1)

    # ---------------- model loading ----------------
    def _load_model_async(self):
        def load():
            try:
                model = load_model()
                # warm-up inference so the first detection does not include startup time
                model.predict(np.zeros((480, 640, 3), dtype=np.uint8),
                              imgsz=IMGSZ_STREAM, verbose=False, device=DEVICE)
                self.model_result.put((model, None))
            except Exception as exc:
                self.model_result.put((None, str(exc)))

        threading.Thread(target=load, daemon=True).start()

    def _model_done(self, model, error):
        if error:
            self.model_error = error
            self.status_dot.itemconfig(self.status_dot_id, fill=C_RED)
            self.status_text.config(text="Model error")
            self.badge_dot.config(fg=C_RED)
            self.badge_label.config(text=" Model Offline", fg=C_RED)
            messagebox.showerror("Model Error", error)
            return
        self.model = model
        self.model_ready = True
        names = getattr(model, "names", {}) or {}
        self.model_classes = len(names)
        self.model_name = model_label_from_path(MODEL_PATH)
        self.status_dot.itemconfig(self.status_dot_id, fill="#34d399")
        self.status_text.config(text=f"{self.model_name} Ready")
        self.model_info_label.config(
            text=f"{self.model_name}  •  {self.model_classes} classes  •  {str(DEVICE).upper()}")
        self.badge_dot.config(fg=C_GREEN_BRIGHT)
        self.badge_label.config(text=f" {self.model_name} Online", fg=C_GREEN)
        if self.current_mode is None and self.active_nav == "dashboard":
            self.show_dashboard()

    # ---------------- header / nav helpers ----------------
    def _set_header(self, eyebrow, title, subtitle, breadcrumb):
        self.eyebrow.config(text=eyebrow)
        self.page_title.config(text=title)
        self.page_subtitle.config(text=subtitle)
        self.breadcrumb.config(text=f"Workspace   ›   {breadcrumb}")

    def _hover_nav(self, btn, key, entering):
        if key == self.active_nav:
            return
        btn.configure(bg=C_SIDEBAR_HOVER if entering else C_SIDEBAR)

    def _set_active(self, key):
        self.active_nav = key
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(bg=C_SIDEBAR_ACTIVE, fg="#ffffff",
                              activebackground=C_SIDEBAR_ACTIVE, activeforeground="#ffffff")
            else:
                btn.configure(bg=C_SIDEBAR, fg=C_SIDEBAR_TEXT,
                              activebackground=C_SIDEBAR_HOVER, activeforeground="#ffffff")

    def _clear_view(self):
        for w in self.view.winfo_children():
            w.destroy()
        for r in range(4):
            self.view.grid_rowconfigure(r, weight=0, minsize=0)
            self.view.grid_columnconfigure(r, weight=0, minsize=0)
        self.view.grid_rowconfigure(0, weight=1)
        self.view.grid_columnconfigure(0, weight=1)

    def _tick_clock(self):
        self.clock_label.config(text=datetime.now().strftime("%a, %d %b %Y   •   %H:%M:%S"))
        self.root.after(1000, self._tick_clock)

    def on_nav(self, key):
        if key in ("image", "video", "webcam") and not self.model_ready:
            if self.model_error:
                messagebox.showerror("Model Error", self.model_error)
            else:
                messagebox.showinfo("Please wait", "The YOLO model is still loading. Try again in a moment.")
            return
        self.stop_worker()
        if key == "dashboard":
            self.show_dashboard()
        elif key == "image":
            self.show_image()
        elif key == "video":
            self.show_video()
        elif key == "webcam":
            self.show_webcam()
        elif key == "history":
            self.show_history()

    def stop_worker(self):
        """Stop a running video/webcam worker and save its session to history."""
        if self.worker is not None:
            self.stop_event.set()
            self.worker.join(timeout=2.5)
            # make sure the final "done" message is handled before clearing the queue
            try:
                while True:
                    sid, kind, data = self.ui_queue.get_nowait()
                    if sid == self.session_id and kind == "done":
                        self._handle_worker_event("done", data)
            except queue.Empty:
                pass
            self.worker = None
        self.session_id += 1
        self.current_mode = None
        while True:
            try:
                self.ui_queue.get_nowait()
            except queue.Empty:
                break

    def on_close(self):
        try:
            self.stop_worker()
        except Exception:
            self.stop_event.set()
        self.root.destroy()

    # ---------------- shared widgets ----------------
    def _btn(self, parent, text, command, bg=C_GREEN, fg="#ffffff", hover=None, padx=14, pady=7, size=10):
        hover = hover or self._darken(bg)
        b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                      activebackground=hover, activeforeground=fg, bd=0, relief="flat",
                      highlightthickness=0, font=(FONT, size, "bold"),
                      padx=padx, pady=pady, cursor="hand2")
        b.bind("<Enter>", lambda e: b.configure(bg=hover))
        b.bind("<Leave>", lambda e: b.configure(bg=bg))
        return b

    def _outline_btn(self, parent, text, command, color=C_TEXT, padx=12, pady=7, size=10):
        return tk.Button(parent, text=text, command=command, bg=C_PANEL, fg=color,
                         activebackground="#f1f5f1", activeforeground=color, bd=0,
                         relief="flat", highlightthickness=1, highlightbackground=C_BORDER,
                         highlightcolor=C_GREEN, font=(FONT, size, "bold"),
                         padx=padx, pady=pady, cursor="hand2")

    @staticmethod
    def _darken(hex_color):
        try:
            r = int(hex_color[1:3], 16)
            g = int(hex_color[3:5], 16)
            b = int(hex_color[5:7], 16)
            return f"#{max(0, r - 24):02x}{max(0, g - 24):02x}{max(0, b - 24):02x}"
        except Exception:
            return hex_color

    def _make_tree(self, parent, columns, headings, widths, height=8, stretch_col=True):
        wrap = tk.Frame(parent, bg=C_PANEL)
        tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height,
                            style="Light.Treeview")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview,
                           style="Light.Vertical.TScrollbar")
        tree.configure(yscrollcommand=sb.set)
        for col, head, width in zip(columns, headings, widths):
            tree.heading(col, text=head, anchor="w")
            tree.column(col, width=width, anchor="w", stretch=(col == columns[-1] and stretch_col))
        sb.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        return wrap, tree

    # ============================================================
    # DASHBOARD
    # ============================================================
    def show_dashboard(self):
        self._clear_view()
        self._set_active("dashboard")
        self._set_header("OVERVIEW", "Welcome to ReSort AI",
                         f"Smart garbage classification with {self.model_name} object detection.",
                         "Dashboard")
        self.current_mode = None

        entries = load_history()
        total_sessions = len(entries)
        total_objects = sum(int(e.get("total_objects", 0)) for e in entries)
        class_totals = {}
        for e in entries:
            for cls, n in e.get("categories", {}).items():
                class_totals[cls] = class_totals.get(cls, 0) + int(n)
        most_common = max(class_totals, key=class_totals.get) if class_totals else "—"

        # Hero card
        hero = tk.Frame(self.view, bg=C_SIDEBAR, padx=24, pady=18)
        hero.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        hero.grid_columnconfigure(0, weight=1)
        left = tk.Frame(hero, bg=C_SIDEBAR)
        left.grid(row=0, column=0, sticky="w")
        tk.Label(left, text="SMART WASTE INTELLIGENCE", bg=C_SIDEBAR, fg="#8fe0bb",
                 font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(left, text="Start a New Detection", bg=C_SIDEBAR, fg="#ffffff",
                 font=(FONT, 18, "bold")).pack(anchor="w", pady=(2, 2))
        tk.Label(left, text="Upload an image, a video, or open your webcam — the model finds every garbage object.",
                 bg=C_SIDEBAR, fg="#b9d8ca", font=(FONT, 9)).pack(anchor="w")
        right = tk.Frame(hero, bg=C_SIDEBAR)
        right.grid(row=0, column=1, sticky="e")
        self._btn(right, "Image Detection", lambda: self.on_nav("image"),
                  bg="#ffffff", fg=C_SIDEBAR, hover="#e9f4ee", padx=12, pady=7).pack(side="left", padx=(0, 6))
        self._btn(right, "Video Detection", lambda: self.on_nav("video"),
                  bg="#ffffff", fg=C_SIDEBAR, hover="#e9f4ee", padx=12, pady=7).pack(side="left", padx=(0, 6))
        self._btn(right, "Live Webcam", lambda: self.on_nav("webcam"),
                  bg=C_GREEN_BRIGHT, fg="#06231a", hover="#48c497", padx=12, pady=7).pack(side="left")

        # Stats row
        stats_row = tk.Frame(self.view, bg=C_BG)
        stats_row.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for i in range(4):
            stats_row.grid_columnconfigure(i, weight=1)

        def stat_card(col, label, value, note, color):
            card = tk.Frame(stats_row, bg=C_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
            card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 10, 0))
            tk.Frame(card, bg=color, height=3).pack(fill="x")
            body = tk.Frame(card, bg=C_PANEL, padx=14, pady=10)
            body.pack(fill="both", expand=True)
            tk.Label(body, text=label.upper(), bg=C_PANEL, fg=C_MUTED,
                     font=(FONT, 7, "bold")).pack(anchor="w")
            tk.Label(body, text=value, bg=C_PANEL, fg=C_TEXT,
                     font=(FONT, 21, "bold")).pack(anchor="w", pady=(2, 0))
            tk.Label(body, text=note, bg=C_PANEL, fg=C_MUTED,
                     font=(FONT, 8)).pack(anchor="w", pady=(1, 0))

        stat_card(0, "Total Detections", str(total_sessions), "Saved detection sessions", C_GREEN)
        stat_card(1, "Objects Detected", str(total_objects), "Across all sessions", C_BLUE)
        stat_card(2, "Most Detected", cls_display(most_common) if most_common != "—" else "—",
                  "Most frequent material", C_AMBER)
        classes_note = f"{self.model_name} • {len(MATERIALS)} materials"
        stat_card(3, "Model / Classes",
                  f"{self.model_classes} classes" if self.model_classes else self.model_name,
                  classes_note, C_GREEN)

        # Bottom: classes + recent activity
        bottom = tk.Frame(self.view, bg=C_BG)
        bottom.grid(row=2, column=0, sticky="nsew")
        bottom.grid_columnconfigure(0, weight=4)
        bottom.grid_columnconfigure(1, weight=7)
        bottom.grid_rowconfigure(0, weight=1)
        self.view.grid_rowconfigure(2, weight=1)

        classes_card = tk.Frame(bottom, bg=C_PANEL, highlightthickness=1,
                                highlightbackground=C_BORDER, padx=16, pady=12)
        classes_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(classes_card, text="Garbage Categories", bg=C_PANEL, fg=C_TEXT,
                 font=(FONT, 12, "bold")).pack(anchor="w")
        classes_label = (f"{self.model_classes} model classes grouped into {len(MATERIALS)} materials"
                         if self.model_classes else f"Grouped into {len(MATERIALS)} materials")
        tk.Label(classes_card, text=classes_label, bg=C_PANEL,
                 fg=C_MUTED, font=(FONT, 8)).pack(anchor="w", pady=(0, 6))
        for cls in MATERIAL_ORDER:
            row = tk.Frame(classes_card, bg="#f8faf8", padx=8, pady=4)
            row.pack(fill="x", pady=2)
            dot = tk.Canvas(row, width=14, height=14, bg="#f8faf8", highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(2, 2, 12, 12, fill=cls_color(cls), outline="")
            tk.Label(row, text=cls_display(cls), bg="#f8faf8", fg=C_TEXT,
                     font=(FONT, 9, "bold")).pack(side="left")
            tk.Label(row, text="  " + MATERIALS[cls]["examples"], bg="#f8faf8", fg=C_MUTED,
                     font=(FONT, 7)).pack(side="left")

        act_card = tk.Frame(bottom, bg=C_PANEL, highlightthickness=1,
                            highlightbackground=C_BORDER, padx=16, pady=12)
        act_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        top = tk.Frame(act_card, bg=C_PANEL)
        top.pack(fill="x")
        tk.Label(top, text="Recent Activity", bg=C_PANEL, fg=C_TEXT,
                 font=(FONT, 12, "bold")).pack(side="left")
        self._outline_btn(top, "View History  →", lambda: self.on_nav("history"),
                          C_GREEN, padx=10, pady=4, size=8).pack(side="right")
        wrap, tree = self._make_tree(
            act_card,
            ("id", "source", "classes", "objects", "time"),
            ("DETECTION ID", "SOURCE", "CLASSES", "OBJECTS", "TIME"),
            (96, 78, 230, 70, 120), height=5)
        wrap.pack(fill="both", expand=True, pady=(8, 0))
        if entries:
            for e in entries[:5]:
                cats = ", ".join(f"{cls_display(k)} x{v}" for k, v in e.get("categories", {}).items()) or "—"
                tree.insert("", "end", values=(e.get("id", ""), e.get("source", ""), cats,
                                               e.get("total_objects", 0),
                                               f"{e.get('date', '')}  {e.get('time', '')}"))
        else:
            tree.insert("", "end", values=("—", "—", "No detections yet — start a detection", "—", "—"))

    # ============================================================
    # IMAGE DETECTION
    # ============================================================
    def show_image(self):
        self._clear_view()
        self._set_active("image")
        self._set_header("DETECTION LAB / 01", "Image Detection",
                         "Upload a still image and detect every garbage object in it.",
                         "Image Detection")
        self.current_mode = "image"

        self.view.grid_columnconfigure(0, weight=1)
        self.view.grid_columnconfigure(1, weight=0, minsize=330)

        # Left card
        left = tk.Frame(self.view, bg=C_PANEL, highlightthickness=1,
                        highlightbackground=C_BORDER, padx=16, pady=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)

        top = tk.Frame(left, bg=C_PANEL)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        self.img_file_label = tk.Label(top, text="No image selected", bg=C_PANEL, fg=C_TEXT,
                                       font=(FONT, 11, "bold"))
        self.img_file_label.grid(row=0, column=0, sticky="w")
        self.img_meta_label = tk.Label(top, text="JPG, PNG, BMP, WEBP", bg=C_PANEL,
                                       fg=C_MUTED, font=(FONT, 8))
        self.img_meta_label.grid(row=1, column=0, sticky="w")
        btns = tk.Frame(top, bg=C_PANEL)
        btns.grid(row=0, column=1, rowspan=2, sticky="e")
        self._btn(btns, "Browse Image", self.browse_image, padx=12, pady=6).pack(side="left", padx=(0, 6))
        self._outline_btn(btns, "Clear", self.clear_image, C_MUTED, padx=10, pady=6).pack(side="left")

        panels = tk.Frame(left, bg=C_PANEL)
        panels.grid(row=2, column=0, sticky="nsew", pady=(12, 8))
        panels.grid_columnconfigure(0, weight=1)
        panels.grid_columnconfigure(1, weight=1)
        panels.grid_rowconfigure(1, weight=1)

        tk.Label(panels, text="ORIGINAL", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 7, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Label(panels, text="AI DETECTION", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 7, "bold")).grid(row=0, column=1, sticky="w", pady=(0, 4), padx=(10, 0))

        self.img_orig_label = tk.Label(panels, bg="#eef2ee", bd=0)
        self.img_orig_label.grid(row=1, column=0, sticky="nsew")
        self.img_det_label = tk.Label(panels, bg="#eef2ee", bd=0)
        self.img_det_label.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        self._photos["orig"] = fit_photo(None, 338, 350)
        self._photos["det"] = fit_photo(None, 338, 350)
        self.img_orig_label.config(image=self._photos["orig"])
        self.img_det_label.config(image=self._photos["det"])

        info = tk.Frame(left, bg="#f8faf8", padx=12, pady=8)
        info.grid(row=3, column=0, sticky="ew")
        self.img_status = tk.Label(info, text="Choose an image to run detection.",
                                   bg="#f8faf8", fg=C_MUTED, font=(FONT, 9))
        self.img_status.pack(side="left")
        tk.Label(info, text=f"{self.model_name}  •  Confidence ≥ {CONF_THRESHOLD:.2f}", bg="#f8faf8",
                 fg=C_MUTED, font=(FONT, 8)).pack(side="right")

        # Right results card
        right = tk.Frame(self.view, bg=C_PANEL, highlightthickness=1,
                         highlightbackground=C_BORDER, padx=14, pady=14)
        right.grid(row=0, column=1, sticky="nsew")
        tk.Label(right, text="Detection Results", bg=C_PANEL, fg=C_TEXT,
                 font=(FONT, 13, "bold")).pack(anchor="w")
        tk.Label(right, text="Every detected object in the image", bg=C_PANEL,
                 fg=C_MUTED, font=(FONT, 8)).pack(anchor="w", pady=(0, 8))

        self.img_stats_row = tk.Frame(right, bg=C_PANEL)
        self.img_stats_row.pack(fill="x", pady=(0, 10))
        for i in range(2):
            self.img_stats_row.grid_columnconfigure(i, weight=1)
        self.img_stat_total = self._mini_stat(self.img_stats_row, 0, "OBJECTS FOUND", "0")
        self.img_stat_time = self._mini_stat(self.img_stats_row, 1, "INFERENCE TIME", "—")

        tk.Label(right, text="DETECTED OBJECTS", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 7, "bold")).pack(anchor="w", pady=(0, 4))
        wrap, self.img_tree = self._make_tree(right, ("no", "cls", "conf"),
                                               ("#", "DETECTED OBJECT", "CONFIDENCE"),
                                               (30, 155, 80), height=7, stretch_col=True)
        wrap.pack(fill="both", expand=True)
        for mat, st in MATERIALS.items():
            self.img_tree.tag_configure(mat, foreground=st["soft_fg"])

        tk.Label(right, text="MATERIAL SUMMARY", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 7, "bold")).pack(anchor="w", pady=(12, 4))
        self.img_summary_frame = tk.Frame(right, bg=C_PANEL)
        self.img_summary_frame.pack(fill="x")

        self.img_tip_card = tk.Frame(right, bg=C_GREEN_SOFT, padx=10, pady=8)
        self.img_tip_card.pack(fill="x", pady=(10, 0))
        self.img_tip_label = tk.Label(self.img_tip_card, text="Recycling tip will appear here.",
                                      bg=C_GREEN_SOFT, fg=MATERIALS["plastic"]["soft_fg"],
                                      font=(FONT, 8), justify="left", wraplength=280)
        self.img_tip_label.pack(anchor="w")

        tk.Label(right, text="Supported: JPG, PNG, BMP, WEBP", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 8)).pack(anchor="w", side="bottom", pady=(8, 0))

    def _mini_stat(self, parent, col, label, value):
        box = tk.Frame(parent, bg="#f8faf8", padx=10, pady=8)
        box.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 8, 0))
        tk.Label(box, text=label, bg="#f8faf8", fg=C_MUTED, font=(FONT, 7, "bold")).pack(anchor="w")
        lbl = tk.Label(box, text=value, bg="#f8faf8", fg=C_TEXT, font=(FONT, 16, "bold"))
        lbl.pack(anchor="w")
        return lbl

    def clear_image(self):
        self.img_original = None
        self.img_result = None
        self.img_name = ""
        if self.img_file_label.winfo_exists():
            self.img_file_label.config(text="No image selected")
            self.img_meta_label.config(text="JPG, PNG, BMP, WEBP")
            self.img_orig_label.config(image=self._photos["orig"])
            self.img_det_label.config(image=self._photos["det"])
            self.img_status.config(text="Choose an image to run detection.", fg=C_MUTED)
            self.img_stat_total.config(text="0")
            self.img_stat_time.config(text="—")
            for i in self.img_tree.get_children():
                self.img_tree.delete(i)
            for w in self.img_summary_frame.winfo_children():
                w.destroy()
            self.img_tip_card.config(bg=C_GREEN_SOFT)
            self.img_tip_label.config(text="Recycling tip will appear here.", bg=C_GREEN_SOFT,
                                      fg=MATERIALS["plastic"]["soft_fg"])

    def browse_image(self):
        path = filedialog.askopenfilename(
            title="Select garbage image",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.webp"), ("All files", "*.*")],
        )
        if not path:
            return
        img = cv2.imread(path)
        if img is None:
            messagebox.showerror("Error", "Cannot read this image file.")
            return
        self.img_original = img
        self.img_name = Path(path).name
        self.run_image_detection()

    def run_image_detection(self):
        if self.img_original is None or not self.model_ready:
            return
        self.img_status.config(text="Detecting objects...", fg=C_AMBER)
        self.root.update_idletasks()
        dets, ms = detect_objects(self.model, self.img_original, IMGSZ_IMAGE)
        annotated = draw_detections(self.img_original, dets, show_hud=False)
        self.img_result = annotated
        counts, avg_conf = summarize(dets)

        h, w = self.img_original.shape[:2]
        self.img_file_label.config(text=self.img_name)
        self.img_meta_label.config(text=f"{w} × {h} px  •  {Path(self.img_name).suffix.upper().lstrip('.')}")
        # preview size adapts to panel width (fixed ~ 2x 340 x 330)
        self._photos["orig"] = fit_photo(self.img_original, 338, 350)
        self._photos["det"] = fit_photo(annotated, 338, 350)
        self.img_orig_label.config(image=self._photos["orig"])
        self.img_det_label.config(image=self._photos["det"])

        self.img_stat_total.config(text=str(len(dets)))
        self.img_stat_time.config(text=f"{ms:.0f} ms")
        for i in self.img_tree.get_children():
            self.img_tree.delete(i)
        for idx, d in enumerate(dets, 1):
            self.img_tree.insert("", "end", values=(idx, item_display(d["class"]),
                                                    f"{d['conf'] * 100:.1f}%"),
                                 tags=(d.get("material", material_of(d["class"])),))
        if not dets:
            self.img_tree.insert("", "end", values=("—", "No garbage detected", "—"))

        for w_ in self.img_summary_frame.winfo_children():
            w_.destroy()
        if counts:
            for cls, n in sorted(counts.items(), key=lambda kv: -kv[1]):
                style = MATERIALS.get(cls, {})
                chip = tk.Label(self.img_summary_frame,
                                text=f" {cls_display(cls)}  ×{n} ",
                                bg=style.get("soft_bg", "#eef2ee"),
                                fg=style.get("soft_fg", C_TEXT),
                                font=(FONT, 8, "bold"), padx=5, pady=3)
                chip.pack(side="left", padx=(0, 5), pady=2)
        else:
            tk.Label(self.img_summary_frame, text="No objects found — try another photo or lower threshold.",
                     bg=C_PANEL, fg=C_MUTED, font=(FONT, 8)).pack(anchor="w")

        if counts:
            top_cls = max(counts, key=counts.get)
            style = MATERIALS.get(top_cls, {})
            self.img_tip_card.config(bg=style.get("soft_bg", C_GREEN_SOFT))
            self.img_tip_label.config(text="Tip: " + style.get("tip", ""),
                                      bg=style.get("soft_bg", C_GREEN_SOFT),
                                      fg=style.get("soft_fg", C_TEXT))
        else:
            self.img_tip_card.config(bg=C_AMBER_SOFT)
            self.img_tip_label.config(text="No objects detected. Try a clearer photo with visible garbage.",
                                      bg=C_AMBER_SOFT, fg="#a85c05")

        entry = add_history_entry("Image", self.img_name, counts, len(dets), avg_conf,
                                  {"inference_ms": round(ms), "items": item_counts(dets),
                                   "model": self.model_name})
        self.img_status.config(
            text=f"Detection complete  •  {entry['id']} saved to Detection History",
            fg=C_GREEN)

    # ============================================================
    # VIDEO DETECTION
    # ============================================================
    def _build_live_view(self, mode):
        """Shared layout for Video Detection and Live Webcam."""
        self.view.grid_columnconfigure(0, weight=1)
        self.view.grid_columnconfigure(1, weight=0, minsize=330)

        left = tk.Frame(self.view, bg=C_PANEL, highlightthickness=1,
                        highlightbackground=C_BORDER, padx=16, pady=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)

        top = tk.Frame(left, bg=C_PANEL)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        self.live_file_label = tk.Label(top, text="No video selected" if mode == "video" else "Camera is off",
                                        bg=C_PANEL, fg=C_TEXT, font=(FONT, 11, "bold"))
        self.live_file_label.grid(row=0, column=0, sticky="w")
        self.live_meta_label = tk.Label(top, text="MP4, AVI, MOV, MKV" if mode == "video" else "Integrated webcam",
                                        bg=C_PANEL, fg=C_MUTED, font=(FONT, 8))
        self.live_meta_label.grid(row=1, column=0, sticky="w")
        btns = tk.Frame(top, bg=C_PANEL)
        btns.grid(row=0, column=1, rowspan=2, sticky="e")
        if mode == "video":
            self._btn(btns, "Browse Video", self.browse_video, padx=12, pady=6).pack(side="left", padx=(0, 6))
            self._outline_btn(btns, "Stop", self.on_nav_dashboard_stop, C_MUTED, padx=10, pady=6).pack(side="left")
        else:
            self.webcam_btn = self._btn(btns, "Start Webcam", self.start_webcam, padx=12, pady=6)
            self.webcam_btn.pack(side="left", padx=(0, 6))
            self._outline_btn(btns, "Dashboard", lambda: self.on_nav("dashboard"),
                              C_MUTED, padx=10, pady=6).pack(side="left")

        cam_wrap = tk.Frame(left, bg="#0f1b16", padx=0, pady=0)
        cam_wrap.grid(row=2, column=0, sticky="nsew", pady=(12, 8))
        cam_wrap.grid_propagate(False)
        cam_wrap.configure(width=620, height=360)
        self.live_panel = tk.Frame(cam_wrap, bg="#0f1b16")
        self.live_panel.pack(fill="both", expand=True)
        self.live_image_label = tk.Label(self.live_panel, bg="#0f1b16", bd=0)
        self.live_image_label.pack(fill="both", expand=True)
        self._photos["live"] = fit_photo(None, 620, 360, bg=(22, 27, 15))
        self.live_image_label.config(image=self._photos["live"])
        if mode == "webcam":
            self.webcam_label = self.live_image_label
        else:
            self.video_label = self.live_image_label

        bottom = tk.Frame(left, bg=C_PANEL)
        bottom.grid(row=3, column=0, sticky="ew")
        bottom.grid_columnconfigure(0, weight=1)
        self.progress_canvas = tk.Canvas(bottom, height=7, bg="#e7eee8", highlightthickness=0)
        self.progress_canvas.grid(row=0, column=0, sticky="ew")
        self.progress_fill = self.progress_canvas.create_rectangle(0, 0, 0, 7,
                                                                    fill=C_GREEN_BRIGHT, outline="")
        row = tk.Frame(bottom, bg=C_PANEL)
        row.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.time_label = tk.Label(row, text="Ready", bg=C_PANEL, fg=C_MUTED, font=(FONT, 8))
        self.time_label.pack(side="left")
        self.live_status = tk.Label(row,
                                    text=f"{self.model_name}  •  Confidence ≥ {CONF_THRESHOLD:.2f}",
                                    bg=C_PANEL, fg=C_MUTED, font=(FONT, 8))
        self.live_status.pack(side="right")

        # Right results card
        right = tk.Frame(self.view, bg=C_PANEL, highlightthickness=1,
                         highlightbackground=C_BORDER, padx=14, pady=14)
        right.grid(row=0, column=1, sticky="nsew")
        tk.Label(right, text="Detection Results", bg=C_PANEL, fg=C_TEXT,
                 font=(FONT, 13, "bold")).pack(anchor="w")
        self.live_result_title = tk.Label(right, text="Updates with every frame", bg=C_PANEL,
                                          fg=C_MUTED, font=(FONT, 8))
        self.live_result_title.pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(right, bg=C_PANEL)
        grid.pack(fill="x", pady=(0, 10))
        for i in range(2):
            grid.grid_columnconfigure(i, weight=1)

        def small_stat(col, row, label, key):
            box = tk.Frame(grid, bg="#f8faf8", padx=10, pady=7)
            box.grid(row=row, column=col, sticky="ew",
                     padx=(0 if col == 0 else 8, 0), pady=(0 if row == 0 else 8, 0))
            tk.Label(box, text=label, bg="#f8faf8", fg=C_MUTED,
                     font=(FONT, 7, "bold")).pack(anchor="w")
            lbl = tk.Label(box, text="0", bg="#f8faf8", fg=C_TEXT, font=(FONT, 15, "bold"))
            lbl.pack(anchor="w")
            self.result_widgets[key] = lbl
            return lbl

        if mode == "video":
            small_stat(0, 0, "OBJECTS IN FRAME", "objects")
            small_stat(1, 0, "PEAK OBJECTS", "peak")
            small_stat(0, 1, "CATEGORIES", "categories")
            small_stat(1, 1, "PROGRESS", "progress")
        else:
            small_stat(0, 0, "OBJECTS IN FRAME", "objects")
            small_stat(1, 0, "FPS", "fps")
            small_stat(0, 1, "SESSION TIME", "time")
            small_stat(1, 1, "CATEGORIES", "categories")

        tk.Label(right, text="CURRENT FRAME DETECTIONS", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 7, "bold")).pack(anchor="w", pady=(0, 4))
        wrap, self.live_tree = self._make_tree(right, ("no", "cls", "conf"),
                                               ("#", "DETECTED OBJECT", "CONFIDENCE"),
                                               (30, 155, 80), height=7, stretch_col=True)
        wrap.pack(fill="both", expand=True)
        for mat, st in MATERIALS.items():
            self.live_tree.tag_configure(mat, foreground=st["soft_fg"])

        tip_box = tk.Frame(right, bg=C_GREEN_SOFT, padx=10, pady=8)
        tip_box.pack(fill="x", pady=(10, 0))
        self.live_tip = tk.Label(tip_box, text="Point the camera at garbage objects to detect them.",
                                 bg=C_GREEN_SOFT, fg=MATERIALS["plastic"]["soft_fg"],
                                 font=(FONT, 8), justify="left", wraplength=280)
        self.live_tip.pack(anchor="w")

    def on_nav_dashboard_stop(self):
        self.stop_worker()
        self.on_nav("dashboard")

    def show_video(self):
        self._clear_view()
        self._set_active("video")
        self._set_header("DETECTION LAB / 02", "Video Detection",
                         "Upload a video — every frame is analysed and garbage objects are boxed.",
                         "Video Detection")
        self.current_mode = "video"
        self._build_live_view("video")

    def browse_video(self):
        path = filedialog.askopenfilename(
            title="Select garbage video",
            filetypes=[("Videos", "*.mp4 *.avi *.mov *.mkv *.wmv"), ("All files", "*.*")],
        )
        if not path:
            return
        self.start_video(path)

    def start_video(self, path):
        if not self.model_ready:
            return
        self.stop_worker()
        self.session_id += 1
        self.stop_event = threading.Event()
        self.current_mode = "video"
        self._current_video_path = str(path)
        self._video_entry_saved = False
        self.live_file_label.config(text=Path(path).name)
        self._photos["live"] = fit_photo(None, 620, 360, bg=(22, 27, 15))
        self.live_image_label.config(image=self._photos["live"])
        self.live_status.config(text="Processing video...", fg=C_AMBER)
        for lbl in self.result_widgets.values():
            lbl.config(text="—")
        for i in self.live_tree.get_children():
            self.live_tree.delete(i)
        self.worker = VideoWorker(self.session_id, self.model, path, self.ui_queue, self.stop_event)
        self.worker.start()

    def _update_detections_tree(self, tree, dets):
        for i in tree.get_children():
            tree.delete(i)
        for idx, d in enumerate(dets, 1):
            tree.insert("", "end", values=(idx, item_display(d["class"]),
                                           f"{d['conf'] * 100:.1f}%"),
                        tags=(d.get("material", material_of(d["class"])),))
        if not dets:
            tree.insert("", "end", values=("—", "No objects in frame", "—"))

    # ============================================================
    # LIVE WEBCAM
    # ============================================================
    def show_webcam(self):
        self._clear_view()
        self._set_active("webcam")
        self._set_header("DETECTION LAB / 03", "Live Webcam",
                         "Detect garbage objects in real time with your camera.",
                         "Live Webcam")
        self.current_mode = "webcam"
        self._build_live_view("webcam")

    def start_webcam(self):
        if not self.model_ready:
            return
        if self.worker is not None and self.current_mode == "webcam":
            # stop and save session (stop_worker handles the "done" event)
            self.stop_worker()
            self.current_mode = "webcam"
            if hasattr(self, "webcam_btn") and self.webcam_btn.winfo_exists():
                self.webcam_btn.config(text="Start Webcam")
            return
        self.stop_worker()
        self.session_id += 1
        self.stop_event = threading.Event()
        self.current_mode = "webcam"
        self._webcam_entry_saved = False
        self.webcam_btn.config(text="Stop Webcam")
        self.live_file_label.config(text="Live Webcam")
        self.live_meta_label.config(text="Integrated webcam  •  Recording to outputs/")
        self.live_status.config(text="Starting camera...", fg=C_AMBER)
        for lbl in self.result_widgets.values():
            lbl.config(text="—")
        for i in self.live_tree.get_children():
            self.live_tree.delete(i)
        self.worker = WebcamWorker(self.session_id, self.model, self.ui_queue, self.stop_event)
        self.worker.start()

    # ============================================================
    # HISTORY
    # ============================================================
    def show_history(self):
        self._clear_view()
        self._set_active("history")
        self._set_header("ACTIVITY LOG / SESSIONS", "Detection History",
                         "Review every image, video and live webcam detection session.",
                         "Detection History")
        self.current_mode = "history"
        self._history_search = tk.StringVar()
        self._history_filter = tk.StringVar(value="All sources")

        card = tk.Frame(self.view, bg=C_PANEL, highlightthickness=1,
                        highlightbackground=C_BORDER, padx=16, pady=14)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_rowconfigure(2, weight=1)
        card.grid_columnconfigure(0, weight=1)

        top = tk.Frame(card, bg=C_PANEL)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        tk.Label(top, text="All Sessions", bg=C_PANEL, fg=C_TEXT,
                 font=(FONT, 13, "bold")).pack(side="left")
        self._btn(top, "Export CSV", self.export_csv, padx=12, pady=6,
                  size=9).pack(side="right")
        self._outline_btn(top, "Clear All", self.clear_history, C_RED, padx=10, pady=6,
                          size=9).pack(side="right", padx=(0, 8))

        filters = tk.Frame(card, bg=C_PANEL)
        filters.grid(row=1, column=0, sticky="ew", pady=(10, 8))
        tk.Label(filters, text="Search:", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 9)).pack(side="left")
        search_entry = tk.Entry(filters, textvariable=self._history_search, bg="#f8faf8",
                                fg=C_TEXT, relief="flat", highlightthickness=1,
                                highlightbackground=C_BORDER, highlightcolor=C_GREEN,
                                font=(FONT, 10), width=28)
        search_entry.pack(side="left", padx=(6, 14), ipady=5)
        search_entry.bind("<KeyRelease>", lambda e: self._refresh_history_table())
        tk.Label(filters, text="Source:", bg=C_PANEL, fg=C_MUTED,
                 font=(FONT, 9)).pack(side="left")
        fbox = ttk.Combobox(filters, textvariable=self._history_filter, state="readonly",
                            values=["All sources", "Image", "Video", "Webcam"], width=14,
                            font=(FONT, 9))
        fbox.pack(side="left", padx=(6, 0))
        fbox.bind("<<ComboboxSelected>>", lambda e: self._refresh_history_table())

        cols = ("id", "source", "file", "classes", "objects", "conf", "datetime", "status")
        wrap, self.hist_tree = self._make_tree(
            card, cols,
            ("DETECTION ID", "SOURCE", "FILE", "MATERIALS", "OBJECTS", "AVG CONF", "DATE & TIME", "STATUS"),
            (96, 70, 160, 235, 70, 86, 140, 78), height=13)
        wrap.grid(row=2, column=0, sticky="nsew")
        self.hist_tree.bind("<Double-1>", self._history_details)

        self.hist_footer = tk.Label(card, text="", bg=C_PANEL, fg=C_MUTED, font=(FONT, 8))
        self.hist_footer.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self._refresh_history_table()

    def _filtered_history(self):
        entries = load_history()
        q = self._history_search.get().strip().lower() if hasattr(self, "_history_search") else ""
        src = self._history_filter.get() if hasattr(self, "_history_filter") else "All sources"
        out = []
        for e in entries:
            if src != "All sources" and e.get("source") != src:
                continue
            cats = " ".join(cls_display(k) for k in e.get("categories", {}))
            items_txt = " ".join(item_display(k) for k in e.get("items", {}))
            hay = f"{e.get('id','')} {e.get('file','')} {e.get('source','')} {cats} {items_txt}".lower()
            if q and q not in hay:
                continue
            out.append(e)
        return out

    def _refresh_history_table(self):
        if not hasattr(self, "hist_tree") or not self.hist_tree.winfo_exists():
            return
        for i in self.hist_tree.get_children():
            self.hist_tree.delete(i)
        entries = self._filtered_history()
        for e in entries:
            cats = ", ".join(f"{cls_display(k)} x{v}" for k, v in e.get("categories", {}).items()) or "—"
            self.hist_tree.insert(
                "", "end", iid=e.get("id", ""),
                values=(e.get("id", ""), e.get("source", ""), e.get("file", ""), cats,
                        e.get("total_objects", 0), f"{e.get('avg_confidence', 0) * 100:.0f}%",
                        f"{e.get('date', '')}  {e.get('time', '')}", e.get("status", "Complete")))
        total = len(load_history())
        self.hist_footer.config(text=f"Showing {len(entries)} of {total} sessions  •  Double-click a row for full details")

    def _history_details(self, _event=None):
        sel = self.hist_tree.selection()
        if not sel:
            return
        did = sel[0]
        entry = next((e for e in load_history() if e.get("id") == did), None)
        if not entry:
            return
        cats = "\n".join(f"   • {cls_display(k)}: {v} object(s)" for k, v in entry.get("categories", {}).items()) or "   • None"
        items = "\n".join(f"   • {item_display(k)}: {v}" for k, v in entry.get("items", {}).items())
        msg = (f"Detection ID: {entry.get('id')}\n"
               f"Source: {entry.get('source')}\n"
               f"File: {entry.get('file')}\n"
               f"Model: {entry.get('model', '—')}\n"
               f"Date: {entry.get('date')} {entry.get('time')}\n"
               f"Total objects: {entry.get('total_objects')}\n"
               f"Average confidence: {entry.get('avg_confidence', 0) * 100:.1f}%\n\n"
               f"Material summary:\n{cats}")
        if items:
            msg += f"\n\nDetected items:\n{items}"
        messagebox.showinfo(f"Detection {did}", msg)

    def export_csv(self):
        try:
            path = export_history_csv()
            if messagebox.askyesno("Export complete",
                                   f"History exported to:\n{path}\n\nOpen the CSV folder now?"):
                import os
                if os.name == "nt":
                    os.startfile(str(BASE))
        except Exception as exc:
            messagebox.showerror("Export error", str(exc))

    def clear_history(self):
        if not messagebox.askyesno("Clear history", "Delete all saved detection history?"):
            return
        save_history([])
        self._refresh_history_table()

    # ============================================================
    # WORKER QUEUE
    # ============================================================
    def _process_queue(self):
        if not self.model_ready and self.model_error is None:
            try:
                model, err = self.model_result.get_nowait()
                self._model_done(model, err)
            except queue.Empty:
                pass

        latest = None
        try:
            while True:
                sid, kind, data = self.ui_queue.get_nowait()
                if sid != self.session_id:
                    continue
                if kind == "frame":
                    latest = data
                    continue
                self._handle_worker_event(kind, data)
                if sid != self.session_id:
                    latest = None
                    break
        except queue.Empty:
            pass

        if latest is not None:
            self._apply_live_frame(latest)

        if self.root.winfo_exists():
            self.root.after(20, self._process_queue)

    def _apply_live_frame(self, data):
        if self.current_mode not in ("video", "webcam"):
            return
        try:
            if not self.live_image_label.winfo_exists():
                return
        except tk.TclError:
            return
        frame = data["frame"]
        # adapt preview size to actual label size
        w = max(320, self.live_panel.winfo_width() - 4)
        h = max(180, self.live_panel.winfo_height() - 4)
        w = min(w, 640)
        h = int(w * 9 / 16)
        self._photos["live"] = fit_photo(frame, w, h, bg=(22, 27, 15))
        self.live_image_label.config(image=self._photos["live"])

        dets = data["dets"]
        self.result_widgets["objects"].config(text=str(data["objects"]))
        self.result_widgets["categories"].config(text=str(len(data.get("peak_classes", {}))))
        if self.current_mode == "video":
            self.result_widgets["peak"].config(text=str(data["peak"]))
            pct = int(round(data.get("progress", 0.0) * 100))
            self.result_widgets["progress"].config(text=f"{pct}%")
            dur = data.get("duration", 0.0)
            self.time_label.config(text=f"{self._fmt_time(data['time'])} / {self._fmt_time(dur)}")
            try:
                width = max(1, self.progress_canvas.winfo_width())
                self.progress_canvas.coords(self.progress_fill, 0, 0,
                                            int(width * data.get("progress", 0.0)), 7)
            except tk.TclError:
                pass
        else:
            self.result_widgets["fps"].config(text=f"{data.get('fps', 0):.0f}")
            self.result_widgets["time"].config(text=self._fmt_time(data.get("elapsed", 0)))
            self.time_label.config(text=f"Recording: {Path(data.get('output', '')).name if data.get('output') else 'off'}")
            try:
                width = max(1, self.progress_canvas.winfo_width())
                self.progress_canvas.coords(self.progress_fill, 0, 0, width, 7)
            except tk.TclError:
                pass
            self.live_status.config(text="Live — detecting every frame", fg=C_GREEN)

        self._update_detections_tree(self.live_tree, dets)
        counts, _ = summarize(dets)
        if counts:
            top_cls = max(counts, key=counts.get)
            style = MATERIALS.get(top_cls, {})
            self.live_tip.config(text="Tip: " + style.get("tip", ""),
                                 bg=style.get("soft_bg", C_GREEN_SOFT),
                                 fg=style.get("soft_fg", C_TEXT))
            parent = self.live_tip.master
            parent.config(bg=style.get("soft_bg", C_GREEN_SOFT))
        else:
            self.live_tip.config(text="Point the camera at garbage objects to detect them.",
                                 bg=C_GREEN_SOFT, fg=MATERIALS["plastic"]["soft_fg"])
            self.live_tip.master.config(bg=C_GREEN_SOFT)

    @staticmethod
    def _fmt_time(sec):
        sec = max(0, int(round(sec)))
        return f"{sec // 60:02d}:{sec % 60:02d}"

    def _handle_worker_event(self, kind, data):
        if kind == "error":
            self.stop_worker()
            messagebox.showerror("Error", data)
            if self.current_mode == "webcam":
                self.show_webcam()
            elif self.current_mode == "video":
                self.show_video()
            return

        if kind == "done":
            mode = self.current_mode
            if mode not in ("video", "webcam"):
                return
            # save history once
            if mode == "video" and not getattr(self, "_video_entry_saved", False):
                if data.get("processed", 0) > 0:
                    self._video_entry_saved = True
                    name = Path(getattr(self, "_current_video_path", "video.mp4")).name
                    entry = add_history_entry("Video", name, data.get("categories", {}),
                                              data.get("total_objects", 0),
                                              data.get("avg_conf", 0.0),
                                              {"duration_s": round(data.get("duration", 0.0), 1),
                                               "items": data.get("items", {}),
                                               "model": self.model_name})
                    self.live_status.config(
                        text=f"Processing complete  •  {entry['id']} saved to Detection History",
                        fg=C_GREEN)
                else:
                    self.live_status.config(text="No frames processed.", fg=C_MUTED)
                self.result_widgets["progress"].config(text="100%")
                self.time_label.config(text=f"Done  •  {data.get('processed', 0)} frames analysed")
            elif mode == "webcam" and not getattr(self, "_webcam_entry_saved", False):
                self._webcam_entry_saved = True
                if self.model is not None:
                    entry = add_history_entry("Webcam", "Live Webcam",
                                              data.get("categories", {}),
                                              data.get("total_objects", 0),
                                              data.get("avg_conf", 0.0),
                                              {"duration_s": round(data.get("duration", 0.0), 1),
                                               "output": data.get("output", ""),
                                               "items": data.get("items", {}),
                                               "model": self.model_name})
                    out_txt = Path(data.get("output", "")).name if data.get("output") else ""
                    self.live_status.config(
                        text=f"Session saved  •  {entry['id']}" + (f"  •  recording: {out_txt}" if out_txt else ""),
                        fg=C_GREEN)
                self.webcam_btn.config(text="Start Webcam")
                self.worker = None
                self.live_file_label.config(text="Live Webcam")
                self.time_label.config(text="Session stopped — recording saved to outputs/")

    # ============================================================
    # Self-test (optional)
    # ============================================================
    def _uitest(self):
        try:
            self.show_image()
            self.show_video()
            self.show_webcam()
            self.show_history()
            self.show_dashboard()
        finally:
            self.root.after(200, self.on_close)


def main():
    if "--selftest" in sys.argv:
        model = load_model()
        levels = ["samples/demo_1_orig.png"]
        for rel in levels:
            p = BASE / rel
            if p.exists():
                frame = cv2.imread(str(p))
                dets, ms = detect_objects(model, frame, IMGSZ_IMAGE)
                counts, avg = summarize(dets)
                print("image:", p.name, "objects:", len(dets), "ms:", round(ms),
                      "classes:", counts, "avg_conf:", round(avg, 2))
        print("SELFTEST OK")
        return
    root = tk.Tk()
    app = GarbageApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
