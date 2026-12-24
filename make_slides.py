"""Generate the ReSort AI project presentation (.pptx) with python-pptx."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BASE = Path(__file__).resolve().parent
SHOTS = BASE / "screenshots"
OUT = BASE / "ReSort_AI_Presentation.pptx"

# palette
BG = RGBColor(0xF8, 0xF7, 0xF1)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
GREEN_DARK = RGBColor(0x1C, 0x4A, 0x3A)
GREEN = RGBColor(0x1F, 0x8A, 0x5B)
GREEN_BRIGHT = RGBColor(0x2E, 0xA8, 0x7A)
MINT = RGBColor(0xE7, 0xF4, 0xEC)
MINT2 = RGBColor(0xD3, 0xEE, 0xDF)
TEXT = RGBColor(0x17, 0x25, 0x1F)
MUTED = RGBColor(0x6B, 0x7A, 0x73)
BORDER = RGBColor(0xDF, 0xE7, 0xE0)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_BG = RGBColor(0xFD, 0xF1, 0xE0)
BLUE = RGBColor(0x2B, 0x8F, 0xD6)
BLUE_BG = RGBColor(0xE6, 0xF2, 0xFB)
RED = RGBColor(0xC2, 0x41, 0x0C)
RED_BG = RGBColor(0xFC, 0xEC, 0xE6)
FONT = "Segoe UI"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def new_slide(bg=BG):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    r.fill.solid(); r.fill.fore_color.rgb = bg
    r.line.fill.background(); r.shadow.inherit = False
    return s


def rect(s, x, y, w, h, fill, line=None, radius=0.08, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=0.75):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    sh.shadow.inherit = False
    return sh


def txt(s, x, y, w, h, text, size=12, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, italic=False, spacing=1.0, font=FONT):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run(); r.text = text
    r.font.name = font; r.font.size = Pt(size); r.font.bold = bold
    r.font.italic = italic; r.font.color.rgb = color
    return tb


def rich_txt(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """runs = list of (text, size, color, bold)"""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align
    for text, size, color, bold in runs:
        r = p.add_run(); r.text = text
        r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color
    return tb


def bullets(s, x, y, w, h, items, size=12, color=TEXT, gap=6, bullet_color=GREEN,
            line_spacing=1.08):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap); p.line_spacing = line_spacing
        r1 = p.add_run(); r1.text = "●  "
        r1.font.name = FONT; r1.font.size = Pt(size * 0.7); r1.font.bold = True
        r1.font.color.rgb = bullet_color
        r2 = p.add_run(); r2.text = item
        r2.font.name = FONT; r2.font.size = Pt(size); r2.font.color.rgb = color
    return tb


def header(s, eyebrow, title, subtitle, num):
    txt(s, 0.65, 0.38, 8.0, 0.25, eyebrow.upper(), 8.5, GREEN_BRIGHT, bold=True)
    txt(s, 0.65, 0.62, 11.5, 0.55, title, 28, TEXT, bold=True)
    txt(s, 0.65, 1.18, 11.5, 0.35, subtitle, 11.5, MUTED)
    footer(s, num)


def footer(s, num, dark=False):
    col = RGBColor(0x9F, 0xC0, 0xB2) if dark else MUTED
    txt(s, 0.65, 7.1, 6.0, 0.22, "ReSort AI  ·  AI University Project", 8, col)
    txt(s, 11.9, 7.1, 0.8, 0.22, f"{num:02d} / 11", 8, col, align=PP_ALIGN.RIGHT)


def pill(s, x, y, w, h, text, bg, fg, size=9, bold=True):
    rect(s, x, y, w, h, bg, None, radius=0.5)
    txt(s, x, y + 0.02, w, h - 0.02, text, size, fg, bold=bold, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE)


def card(s, x, y, w, h, fill=CARD, line=BORDER):
    return rect(s, x, y, w, h, fill, line, radius=0.06)


# ============================================================
# 1. COVER
# ============================================================
s = new_slide()
# decorative right side circles
rect(s, 10.1, -1.25, 4.9, 4.9, GREEN_DARK, None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 9.25, 2.35, 4.2, 4.2, MINT2, None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 10.35, 0.15, 2.8, 2.8, GREEN, None, radius=0, shape=MSO_SHAPE.OVAL)
txt(s, 10.35, 0.82, 2.8, 1.3, "♻", 80, RGBColor(0xEA, 0xF8, 0xF0), bold=True,
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
rect(s, 11.35, 4.9, 1.55, 1.55, AMBER, None, radius=0, shape=MSO_SHAPE.OVAL)
txt(s, 11.35, 5.08, 1.55, 1.1, "AI", 30, RGBColor(0xFF, 0xFF, 0xFF), bold=True,
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# university header
rect(s, 0.65, 0.45, 0.55, 0.55, GREEN, None, radius=0.22)
txt(s, 0.65, 0.56, 0.55, 0.35, "♻", 17, CARD, bold=True, align=PP_ALIGN.CENTER)
txt(s, 1.36, 0.44, 7.5, 0.3, "National University of Management", 13, GREEN_DARK, bold=True)
txt(s, 1.36, 0.72, 7.5, 0.25, "Faculty of Information Technology", 10, MUTED)

pill(s, 0.65, 1.55, 1.95, 0.34, "UNIVERSITY PROJECT", MINT, GREEN_DARK, 8.5)
rich_txt(s, 0.63, 2.0, 8.8, 1.0,
         [("ReSort ", 54, GREEN_DARK, True), ("AI", 54, GREEN_BRIGHT, True)])
txt(s, 0.65, 3.05, 8.6, 0.45, "Smart Garbage Classification", 25, TEXT, bold=True)
txt(s, 0.65, 3.55, 8.6, 0.4, "using YOLO Object Detection", 18, GREEN, bold=True)
txt(s, 0.65, 4.12, 7.9, 0.5,
    "Detect garbage items — Plastic, Glass, Metal, Paper, Organic, Other — and count them from images, videos or a live webcam.",
    11.5, MUTED)

# presenter info row
info = [("PRESENTED BY", "Loun Siven"), ("INSTRUCTOR", "Sreng Vichet"),
        ("COURSE", "Artificial Intelligence"), ("CLASS", "32/41")]
ix = 0.65
for i, (label, value) in enumerate(info):
    txt(s, ix, 5.45, 2.7, 0.22, label, 8, MUTED, bold=True)
    txt(s, ix, 5.68, 2.7, 0.3, value, 12, TEXT, bold=True)
    if i < 3:
        rect(s, ix + 2.42, 5.5, 0.012, 0.55, BORDER, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
    ix += 2.65
footer(s, 1)

# ============================================================
# 2. PROBLEM & SOLUTION
# ============================================================
s = new_slide()
header(s, "01 · Overview", "Problem & Solution",
       "Waste sorting is still done by hand — ReSort AI detects each garbage item and counts it by material.", 2)
card(s, 0.65, 1.68, 5.88, 4.45, RED_BG, RGBColor(0xF3, 0xD5, 0xC8))
rect(s, 0.95, 1.96, 0.48, 0.48, RED, None, radius=0.5, shape=MSO_SHAPE.OVAL)
txt(s, 0.95, 2.04, 0.48, 0.32, "!", 16, CARD, bold=True, align=PP_ALIGN.CENTER)
txt(s, 1.58, 2.0, 4.5, 0.4, "The Problem", 19, TEXT, bold=True)
bullets(s, 0.98, 2.72, 5.2, 3.2, [
    "Sorting mixed garbage manually is slow, costly and confusing.",
    "One photo can contain many garbage items: plastic, glass, metal, paper and organic.",
    "People cannot quickly count how many objects belong to each material.",
    "Manual checking gives no confidence score or saved record.",
], size=12, bullet_color=RED, gap=12)

card(s, 6.8, 1.68, 5.88, 4.45, MINT, RGBColor(0xC7, 0xE5, 0xD3))
rect(s, 7.1, 1.96, 0.48, 0.48, GREEN, None, radius=0.5, shape=MSO_SHAPE.OVAL)
txt(s, 7.1, 2.02, 0.48, 0.32, "✓", 15, CARD, bold=True, align=PP_ALIGN.CENTER)
txt(s, 7.73, 2.0, 4.5, 0.4, "Our Solution — ReSort AI", 19, TEXT, bold=True)
bullets(s, 7.13, 2.72, 5.2, 3.2, [
    "Detects every garbage object with a bounding box and specific class (Plastic bottle, Aluminum can, Glass bottle...).",
    "Groups the results into material counts — e.g. Plastic 2, Metal 4, Total 6.",
    "Works with an uploaded image, a video file or a live webcam.",
    "Shows confidence %, recycling tip, and saves every session to history / CSV.",
], size=11.5, bullet_color=GREEN, gap=10)

rect(s, 0.65, 6.32, 12.03, 0.52, GREEN_DARK, None, radius=0.25)
txt(s, 0.8, 6.4, 11.7, 0.35,
    "ReSort AI turns any camera into a smart waste detector — item class, material count, confidence and total objects in one step.",
    11.5, CARD, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# 3. SCOPE
# ============================================================
s = new_slide()
header(s, "02 · Scope", "Project Scope",
       "What the system does — and what is intentionally left for future work.", 3)
card(s, 0.65, 1.68, 6.0, 4.35)
rect(s, 0.65, 1.68, 6.0, 0.09, GREEN, None, radius=0.0, shape=MSO_SHAPE.RECTANGLE)
txt(s, 0.95, 1.95, 5.3, 0.35, "In Scope", 18, TEXT, bold=True)
bullets(s, 0.98, 2.5, 5.35, 3.3, [
    "Image Detection — upload an image, box every garbage object",
    "Video Detection — analyse frames with live progress",
    "Live Webcam — real-time detection + result recording",
    "Detection History — search, filter and Export CSV",
    "42 item classes grouped into 6 materials (Plastic, Glass, Metal, Paper, Organic, Other)",
    "Clean desktop UI with material counts, total objects and recycling tips",
], size=11, bullet_color=GREEN, gap=8)

card(s, 6.8, 1.68, 5.88, 4.35)
rect(s, 6.8, 1.68, 5.88, 0.09, AMBER, None, radius=0.0, shape=MSO_SHAPE.RECTANGLE)
txt(s, 7.1, 1.95, 5.2, 0.35, "Out of Scope", 18, TEXT, bold=True)
bullets(s, 7.13, 2.5, 5.25, 2.6, [
    "Robotic arm or physical sorting machine",
    "Mobile application and cloud deployment",
    "Weight sensors, smart-bin hardware or IoT integration",
    "Hazardous, medical or industrial waste handling",
], size=11.5, bullet_color=AMBER, gap=11)
rect(s, 7.13, 4.95, 5.2, 0.82, AMBER_BG, None, radius=0.12)
txt(s, 7.3, 5.06, 4.9, 0.65,
    "Focus: multi-object detection with specific item class + material count (e.g. Plastic 2, Metal 4, Total 6).",
    10, RGBColor(0x8A, 0x4B, 0x05), bold=True)

txt(s, 0.65, 6.28, 2.2, 0.3, "DEMO INPUTS", 8, MUTED, bold=True)
pill(s, 2.1, 6.22, 1.65, 0.38, "Image File", BLUE_BG, BLUE, 10)
pill(s, 3.9, 6.22, 1.65, 0.38, "Video File", MINT, GREEN, 10)
pill(s, 5.7, 6.22, 1.65, 0.38, "Live Webcam", AMBER_BG, AMBER, 10)

# ============================================================
# 4. GARBAGE CATEGORIES
# ============================================================
s = new_slide()
header(s, "03 · Categories", "Garbage Categories",
       "The YOLO model detects 42 specific item classes, then groups them into 6 material categories.", 4)
cats6 = [
    ("Plastic", BLUE, BLUE_BG, "Plastic bottle, bag, cup, caps, film", "Disposal: plastic recycling bin"),
    ("Glass", RGBColor(0x0E, 0x9F, 0x9F), RGBColor(0xE0, 0xF4, 0xF4),
     "Glass bottle, jars", "Disposal: glass recycling bin"),
    ("Metal", RGBColor(0x64, 0x74, 0x8B), RGBColor(0xEE, 0xF2, 0xF6),
     "Aluminum can, tin, foil, caps, scrap metal", "Disposal: metal recycling bin"),
    ("Paper & Cardboard", AMBER, AMBER_BG, "Cardboard, paper, bag, cups, tetra pack", "Disposal: paper recycling bin"),
    ("Organic", RGBColor(0x22, 0xA0, 0x6B), MINT, "Food scraps, organic biomass", "Disposal: compost / green bin"),
    ("Other", RGBColor(0x8B, 0x5C, 0xF6), RGBColor(0xF1, 0xEB, 0xFD),
     "Electronics, textile, wood, ceramic, furniture", "Sort separately / general trash"),
]
for i, (name, col, soft, ex, tip) in enumerate(cats6):
    x = 0.65 + (i % 3) * 4.09
    y = 1.66 + (i // 3) * 2.28
    card(s, x, y, 3.85, 2.1)
    rect(s, x, y, 3.85, 0.09, col, None, radius=0.0, shape=MSO_SHAPE.RECTANGLE)
    rect(s, x + 0.22, y + 0.22, 0.42, 0.42, col, None, radius=0.5, shape=MSO_SHAPE.OVAL)
    txt(s, x + 0.22, y + 0.29, 0.42, 0.28, name[0], 13, CARD, bold=True, align=PP_ALIGN.CENTER)
    txt(s, x + 0.76, y + 0.26, 2.95, 0.35, name, 15.5, TEXT, bold=True)
    txt(s, x + 0.26, y + 0.82, 3.3, 0.22, "EXAMPLES", 7.5, MUTED, bold=True)
    txt(s, x + 0.26, y + 1.05, 3.38, 0.48, ex, 10, TEXT)
    rect(s, x + 0.22, y + 1.54, 3.4, 0.4, soft, None, radius=0.14)
    txt(s, x + 0.34, y + 1.6, 3.2, 0.28, tip, 8.8, col, bold=True, anchor=MSO_ANCHOR.MIDDLE)

rect(s, 0.65, 6.33, 12.03, 0.46, GREEN_DARK, None, radius=0.25)
txt(s, 0.8, 6.4, 11.7, 0.32,
    "Each box: specific item class + confidence  •  Summary: counts per material + total objects (e.g. Plastic 2, Metal 4, Total 6)",
    10.2, CARD, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# 5. HOW IT WORKS
# ============================================================
s = new_slide()
header(s, "04 · System", "How It Works — System Pipeline",
       "From image, video or webcam frame to boxes, counts and saved history.", 5)
steps = [
    ("1", "Input", "Image, video file or live webcam frame"),
    ("2", "YOLO Detector", "Predicts boxes, 42 item classes and confidence"),
    ("3", "Filter", "Keep detections with confidence ≥ 0.25"),
    ("4", "Count & Summarize", "Item counts → material counts + recycling tip"),
    ("5", "Results & History", "Show in UI, save session to JSON / CSV"),
]
x = 0.65
for i, (num, title, desc) in enumerate(steps):
    card(s, x, 1.68, 2.22, 2.55)
    rect(s, x + 0.18, 1.88, 0.42, 0.42, GREEN if i < 4 else GREEN_DARK, None, radius=0.5,
         shape=MSO_SHAPE.OVAL)
    txt(s, x + 0.18, 1.94, 0.42, 0.28, num, 12, CARD, bold=True, align=PP_ALIGN.CENTER)
    txt(s, x + 0.18, 2.48, 1.9, 0.5, title, 13, TEXT, bold=True)
    txt(s, x + 0.18, 3.05, 1.88, 1.0, desc, 9.5, MUTED)
    if i < 4:
        txt(s, x + 2.24, 2.72, 0.34, 0.4, "→", 18, GREEN_BRIGHT, bold=True,
            align=PP_ALIGN.CENTER)
    x += 2.45

card(s, 0.65, 4.52, 5.88, 1.95)
txt(s, 0.95, 4.74, 5.2, 0.3, "Detection Data Shown", 14, TEXT, bold=True)
bullets(s, 0.98, 5.15, 5.2, 1.2, [
    "Total objects + counts per material (Plastic 2, Metal 4)",
    "Per-item list: Plastic bottle, Aluminum can... + confidence %",
    "Inference time / FPS / progress + recycling tip",
], size=10.5, bullet_color=GREEN, gap=4)

card(s, 6.8, 4.52, 5.88, 1.95)
txt(s, 7.1, 4.74, 5.2, 0.3, "Saved Output", 14, TEXT, bold=True)
bullets(s, 7.13, 5.15, 5.2, 1.2, [
    "history.json — every session with classes and average confidence",
    "history.csv — exported table for reports",
    "outputs/ — recorded webcam result videos",
], size=10.5, bullet_color=BLUE, gap=4)

# ============================================================
# 6. MODEL & FINE-TUNING
# ============================================================
s = new_slide()
header(s, "05 · AI Model", "Model & Fine-Tuning Approach",
       "Object detection with Ultralytics YOLO, fine-tuned for garbage detection.", 6)
card(s, 0.65, 1.68, 5.78, 4.35)
txt(s, 0.95, 1.92, 5.2, 0.35, "Model — YOLO Object Detection", 17, TEXT, bold=True)
rows = [
    ("Base architecture", "YOLO11n (Ultralytics) — 2.59M params"),
    ("Task", "Object detection (boxes + 42 item classes)"),
    ("Output groups", "6 materials: Plastic, Glass, Metal, Paper, Organic, Other"),
    ("Weight file", "waste_classification_yolo11n.pt  (5.3 MB)"),
    ("Image input size", "640 × 640  (video / webcam: 480 px)"),
    ("Confidence threshold", "0.25"),
    ("Inference", "CPU ≈ 0.07–0.13 s per frame, runs locally"),
]
y = 2.48
for label, value in rows:
    txt(s, 0.98, y, 1.95, 0.28, label, 10, MUTED, bold=True)
    txt(s, 2.98, y, 3.25, 0.28, value, 10.5, TEXT, bold=True)
    y += 0.47

card(s, 6.75, 1.68, 5.93, 4.35, MINT, RGBColor(0xC7, 0xE5, 0xD3))
txt(s, 7.05, 1.92, 5.2, 0.35, "Fine-Tuning Approach (Transfer Learning)", 17, TEXT, bold=True)
fsteps = [
    ("1", "Start from pretrained YOLO weights (general object knowledge)"),
    ("2", "Continue training on labeled garbage images for several epochs"),
    ("3", "Model adapts to the 3 waste classes and their bounding boxes"),
    ("4", "Keep the best checkpoint (best.pt) measured on validation data"),
    ("5", "Run locally in the app for image, video and live webcam"),
]
y = 2.52
for num, text in fsteps:
    rect(s, 7.05, y, 0.34, 0.34, GREEN, None, radius=0.5, shape=MSO_SHAPE.OVAL)
    txt(s, 7.05, y + 0.04, 0.34, 0.25, num, 9.5, CARD, bold=True, align=PP_ALIGN.CENTER)
    txt(s, 7.52, y, 4.9, 0.5, text, 10.5, TEXT)
    y += 0.64

rect(s, 0.65, 6.22, 12.03, 0.58, AMBER_BG, None, radius=0.2)
txt(s, 0.85, 6.26, 11.65, 0.5,
    "Demo uses an already fine-tuned 42-class waste detector. To adapt to new data: train_garbage.py --epochs 20 — "
    "the model updates only when training epochs are run.",
    9.6, RGBColor(0x8A, 0x4B, 0x05), bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# 7. DATASET
# ============================================================
s = new_slide()
header(s, "06 · Data", "Dataset — Data, Labels & Values",
       "Public waste-detection dataset with YOLO bounding-box labels for 42 item classes.", 7)
metrics = [("42", "specific item classes"), ("6", "material categories"),
           ("2.59M", "model parameters"), ("6.5", "GFLOPs (YOLO11n)")]
mx, my = 0.65, 1.68
for i, (val, lab) in enumerate(metrics):
    x = mx + (i % 2) * 2.85
    y = my + (i // 2) * 1.55
    card(s, x, y, 2.68, 1.35)
    rect(s, x, y, 2.68, 0.08, [GREEN, BLUE, AMBER, GREEN_BRIGHT][i], None, radius=0.0,
         shape=MSO_SHAPE.RECTANGLE)
    txt(s, x + 0.22, y + 0.28, 2.3, 0.45, val, 24, TEXT, bold=True)
    txt(s, x + 0.22, y + 0.82, 2.3, 0.28, lab.upper(), 7.5, MUTED, bold=True)

card(s, 0.65, 4.95, 5.53, 1.62)
txt(s, 0.92, 5.12, 5.0, 0.28, "From Model to App", 12.5, TEXT, bold=True)
bullets(s, 0.95, 5.47, 5.0, 1.0, [
    "Boxes show the specific detected item + confidence %",
    "Summary counts objects per material and total objects",
    "History stores both material counts and item counts",
], size=9, bullet_color=GREEN, gap=2)

card(s, 6.45, 1.68, 6.23, 2.72)
txt(s, 6.75, 1.9, 5.5, 0.3, "Dataset & Label Format", 15, TEXT, bold=True)
info_rows = [
    ("Dataset", "ProjectVerba / YoloTrash Benchmark (Roboflow Universe)"),
    ("Content", "Ground-level & close-range multi-class refuse"),
    ("Classes", "42 discrete material categories → grouped into 6 materials"),
]
y = 2.32
for label, value in info_rows:
    txt(s, 6.78, y, 0.95, 0.24, label, 9.5, MUTED, bold=True)
    txt(s, 7.78, y, 4.6, 0.26, value, 9.6, TEXT, bold=True)
    y += 0.36
rect(s, 6.75, 3.5, 5.6, 0.7, RGBColor(0xF2, 0xF6, 0xF3), None, radius=0.12)
txt(s, 6.92, 3.6, 5.25, 0.2, "YOLO LABEL FORMAT  (class  x_center  y_center  width  height)", 7.2, MUTED, bold=True)
txt(s, 6.92, 3.82, 5.25, 0.26, "24  0.512  0.441  0.220  0.350", 11.5, GREEN_DARK, bold=True)
txt(s, 6.92, 4.0, 5.25, 0.18, "24 = Plastic bottle  ·  normalized 0–1  ·  input 640×640 RGB", 7, MUTED)

card(s, 6.45, 4.52, 6.23, 2.06)
txt(s, 6.75, 4.69, 5.5, 0.26, "42 Item Classes → 6 Material Groups", 12, TEXT, bold=True)
bars = [("Plastic", 17, BLUE), ("Paper & Cardboard", 9, AMBER), ("Metal", 8, RGBColor(0x64, 0x74, 0x8B)),
        ("Other", 6, RGBColor(0x8B, 0x5C, 0xF6)), ("Glass", 1, RGBColor(0x0E, 0x9F, 0x9F)),
        ("Organic", 1, RGBColor(0x22, 0xA0, 0x6B))]
y = 5.08
for name, val, col in bars:
    txt(s, 6.78, y - 0.02, 1.28, 0.2, name, 8, TEXT, bold=True)
    rect(s, 8.15, y + 0.03, 3.0, 0.11, RGBColor(0xEC, 0xF1, 0xED), None, radius=0.5)
    rect(s, 8.15, y + 0.03, 3.0 * val / 17, 0.11, col, None, radius=0.5)
    txt(s, 11.5, y - 0.02, 0.65, 0.2, str(val), 8, TEXT, bold=True, align=PP_ALIGN.RIGHT)
    y += 0.24

txt(s, 0.65, 6.72, 12.0, 0.25,
    "All 42 classes are mapped in app.py to 6 clear material categories — so the app can show counts like Plastic 2, Metal 4, Total 6.",
    8.8, MUTED, italic=True)

# ============================================================
# 8. TRAINING SETUP & RESULTS
# ============================================================
s = new_slide()
header(s, "07 · Training", "Training Setup & Self-Test Results",
       "YOLO11n fine-tuned on GPU with Ultralytics; validated on 8 demo sample images.", 8)
card(s, 0.65, 1.68, 5.7, 4.35)
txt(s, 0.95, 1.92, 5.0, 0.32, "Training Setup", 17, TEXT, bold=True)
setup = [
    ("Architecture", "YOLO11n — 2.59M params, 6.5 GFLOPs"),
    ("Input size", "640 × 640 × 3 RGB"),
    ("Epochs", "120  (mosaic off for last 20)"),
    ("Optimizer", "AdamW · lr 0.001 · cosine schedule"),
    ("Regularization", "weight decay 5e-4 · close_mosaic 20"),
    ("Augmentation", "Mosaic active epochs 1–100"),
    ("Speed test", "CPU ≈ 0.07–0.13 s per image"),
]
y = 2.46
for label, value in setup:
    txt(s, 0.98, y, 1.25, 0.26, label, 9.5, MUTED, bold=True)
    txt(s, 2.22, y, 4.0, 0.26, value, 10, TEXT, bold=True)
    y += 0.47

card(s, 6.75, 1.68, 5.93, 4.35)
txt(s, 7.05, 1.92, 5.2, 0.32, "Self-Test on 8 Sample Images", 16, TEXT, bold=True)
res = [("Objects detected", "24", GREEN), ("Material categories", "5 / 6", BLUE),
       ("Item classes recognized", "7", AMBER), ("CPU per image", "≈0.13 s", GREEN_BRIGHT)]
for i, (lab, val, col) in enumerate(res):
    x = 7.05 + (i % 2) * 2.78
    y = 2.42 + (i // 2) * 1.18
    rect(s, x, y, 2.6, 1.02, RGBColor(0xF5, 0xF8, 0xF5), None, radius=0.12)
    rect(s, x, y, 0.09, 1.02, col, None, radius=0.05)
    txt(s, x + 0.25, y + 0.14, 2.25, 0.26, lab, 8.5, MUTED, bold=True)
    txt(s, x + 0.25, y + 0.4, 2.25, 0.45, val, 22, TEXT, bold=True)
txt(s, 7.05, 4.86, 5.35, 1.05,
    "Sample image result: Plastic 2, Metal 4, Total 6 (Plastic bottle, Plastic bag, Aluminum can ×3, Tin). "
    "Other samples found Glass bottle, Cardboard and Organic. Official mAP is not published in the model card.",
    8.5, MUTED, italic=True)

rect(s, 0.65, 6.22, 12.03, 0.58, MINT, None, radius=0.2)
txt(s, 0.85, 6.29, 11.65, 0.45,
    "Continue fine-tuning:   python train_garbage.py --data dataset/data.yaml --epochs 20 --device 0",
    10.5, GREEN_DARK, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# 9. APPLICATION DEMO
# ============================================================
s = new_slide()
header(s, "08 · Demo", "Application Demo — ReSort AI Desktop App",
       "Simple sidebar: Dashboard · Image Detection · Video Detection · Live Webcam · Detection History", 9)


def screenshot(path, x, y, w, caption):
    h = w * 800 / 1360
    rect(s, x - 0.04, y + 0.26, w + 0.08, h + 0.08, RGBColor(0xE8, 0xEE, 0xE9), None, radius=0.03,
         shape=MSO_SHAPE.RECTANGLE)
    s.shapes.add_picture(str(path), Inches(x), Inches(y + 0.30), width=Inches(w))
    txt(s, x, y, w, 0.24, caption, 8.5, GREEN_DARK, bold=True)
    return y + 0.30 + h


end_left = screenshot(SHOTS / "02_image.png", 0.65, 1.62, 7.42,
                      "IMAGE DETECTION — boxes with specific item class, confidence & material summary")
screenshot(SHOTS / "01_dashboard_empty.png", 8.42, 1.62, 4.0,
           "DASHBOARD — simple overview, categories & quick actions")
screenshot(SHOTS / "03_video.png", 8.42, 4.38, 4.0,
           "VIDEO DETECTION — frame boxes, peak objects & progress")
txt(s, 0.65, 6.42, 7.4, 0.5,
    "Results show: total objects, inference time, material summary (e.g. Plastic 2, Metal 4), detected item list "
    "(Plastic bottle, Aluminum can...) with confidence, recycling tip and history ID.",
    8.8, MUTED)

# ============================================================
# 10. LIMITATIONS & FUTURE WORK
# ============================================================
s = new_slide()
header(s, "09 · Outlook", "Limitations & Future Work",
       "Honest limits of the current model and next steps to improve it.", 10)
card(s, 0.65, 1.68, 5.88, 4.55, AMBER_BG, RGBColor(0xF0, 0xDC, 0xBB))
rect(s, 0.95, 1.95, 0.48, 0.48, AMBER, None, radius=0.5, shape=MSO_SHAPE.OVAL)
txt(s, 0.95, 2.02, 0.48, 0.32, "!", 15, CARD, bold=True, align=PP_ALIGN.CENTER)
txt(s, 1.58, 2.0, 4.5, 0.35, "Limitations", 18, TEXT, bold=True)
bullets(s, 0.98, 2.72, 5.2, 3.2, [
    "Some items are missed or confused when small, blurred or overlapping.",
    "42 item classes can look similar (plastic bag vs packaging).",
    "Accuracy depends on lighting, angle and background.",
    "Official mAP is not published in the model card; accuracy can improve with local data.",
], size=11, bullet_color=AMBER, gap=11)

card(s, 6.8, 1.68, 5.88, 4.55, MINT, RGBColor(0xC7, 0xE5, 0xD3))
rect(s, 7.1, 1.95, 0.48, 0.48, GREEN, None, radius=0.5, shape=MSO_SHAPE.OVAL)
txt(s, 7.1, 2.02, 0.48, 0.32, "↑", 15, CARD, bold=True, align=PP_ALIGN.CENTER)
txt(s, 7.73, 2.0, 4.5, 0.35, "Future Work", 18, TEXT, bold=True)
bullets(s, 7.13, 2.72, 5.2, 3.2, [
    "Collect and label local Cambodian garbage photos (YOLO format).",
    "Continue fine-tuning with more epochs on GPU (Colab).",
    "Add confidence threshold control and class filters in the UI.",
    "Integrate smart-bin sensors or a mobile app for schools.",
], size=11, bullet_color=GREEN, gap=11)

rect(s, 0.65, 6.42, 12.03, 0.42, GREEN_DARK, None, radius=0.2)
txt(s, 0.8, 6.47, 11.7, 0.3,
    "The included training script makes it easy to keep improving the model as more labeled data is collected.",
    10, CARD, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# 11. THANK YOU
# ============================================================
s = new_slide(GREEN_DARK)
rect(s, 10.4, -1.1, 4.4, 4.4, RGBColor(0x24, 0x5A, 0x47), None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 11.2, 4.9, 2.6, 2.6, RGBColor(0x2E, 0xA8, 0x7A), None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, -0.9, 5.55, 2.6, 2.6, RGBColor(0x16, 0x3C, 0x2F), None, radius=0, shape=MSO_SHAPE.OVAL)
txt(s, 0.65, 0.55, 8.0, 0.28, "10 · CONCLUSION", 9, RGBColor(0x8F, 0xE0, 0xBB), bold=True)
txt(s, 0.65, 2.0, 8.5, 1.0, "Thank You!", 54, CARD, bold=True)
txt(s, 0.65, 3.08, 8.0, 0.4, "Questions & Live Demo", 20, RGBColor(0x8F, 0xE0, 0xBB), bold=True)
bullets(s, 0.67, 3.95, 8.6, 1.6, [
    "ReSort AI detects multiple garbage objects and classifies 42 item types into 6 material categories.",
    "Shows clear counts like Plastic 2, Metal 4, Total 6 with confidence scores.",
    "YOLO11n object detection + fine-tuned weights + clean desktop UI + CSV history.",
], size=11.5, color=RGBColor(0xDC, 0xF0, 0xE6), bullet_color=RGBColor(0x8F, 0xE0, 0xBB), gap=8)
txt(s, 0.65, 6.2, 7.0, 0.3, "Loun Siven  ·  Artificial Intelligence  ·  Class 32/41", 11,
    RGBColor(0xDC, 0xF0, 0xE6), bold=True)
txt(s, 0.65, 6.5, 8.5, 0.3, "National University of Management  ·  Faculty of Information Technology",
    9.5, RGBColor(0x9F, 0xC0, 0xB2))
footer(s, 11, dark=True)

prs.save(str(OUT))
print("Saved:", OUT)
