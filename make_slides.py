"""Generate the Khmer ReSort AI presentation (English technical keywords kept).

Run:  python make_slides.py
Output: ReSort_AI_Presentation_KH.pptx (+ PDF preview via LibreOffice if available)
Metrics are read automatically from reports/eval/*_metrics.json when present.
"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "docs" / "assets"
SHOTS = BASE / "screenshots"
OUT = BASE / "ReSort_AI_Presentation_KH.pptx"
OUT_PDF = BASE / "ReSort_AI_Presentation_KH.pdf"
TOTAL = 13

# ---- palette (matches ReSort AI green UI) ----------------------------------
BG = RGBColor(0xF6, 0xF8, 0xF5)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
GREEN_DARK = RGBColor(0x14, 0x3D, 0x31)
GREEN = RGBColor(0x1E, 0x7A, 0x5A)
GREEN_BRIGHT = RGBColor(0x2E, 0xA8, 0x7A)
MINT = RGBColor(0xE7, 0xF5, 0xEE)
MINT2 = RGBColor(0xCF, 0xEB, 0xDD)
TEXT = RGBColor(0x16, 0x24, 0x1F)
MUTED = RGBColor(0x6B, 0x7A, 0x73)
BORDER = RGBColor(0xDF, 0xE8, 0xE1)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_BG = RGBColor(0xFD, 0xF1, 0xE0)
BLUE = RGBColor(0x2B, 0x8F, 0xD6)
BLUE_BG = RGBColor(0xE6, 0xF2, 0xFB)
RED = RGBColor(0xC2, 0x41, 0x0C)
RED_BG = RGBColor(0xFC, 0xEC, 0xE6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

KH = "Noto Sans Khmer"
LATIN = "Segoe UI"  # substituted by LibreOffice on Linux; native on Windows demo PC


def _set_run_fonts(r, bold_default=False):
    """Latin runs use Segoe UI; Khmer (complex-script) runs use Noto Sans Khmer."""
    from lxml import etree
    rPr = r._r.get_or_add_rPr()
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for tag, face in (("latin", LATIN), ("ea", LATIN), ("cs", KH)):
        el = rPr.find(f"{{{ns}}}{tag}")
        if el is None:
            el = etree.SubElement(rPr, f"{{{ns}}}{tag}")
        el.set("typeface", face)


def new_slide(bg=BG):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    r.fill.solid(); r.fill.fore_color.rgb = bg
    r.line.fill.background(); r.shadow.inherit = False
    return s


def rect(s, x, y, w, h, fill, line=None, radius=0.08,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=0.75):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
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


def card(s, x, y, w, h, fill=CARD, line=BORDER, radius=0.06):
    return rect(s, x, y, w, h, fill, line, radius=radius)


def _add_runs(p, text, size, color, bold_default=False):
    """Add runs to paragraph; **bold** segments become bold."""
    parts = str(text).split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(); r.text = part
        r.font.size = Pt(size)
        r.font.bold = bold_default or (i % 2 == 1)
        r.font.color.rgb = color
        _set_run_fonts(r)


def txt(s, x, y, w, h, text, size=14, color=TEXT, bold=False,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.08):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align; p.line_spacing = spacing
    _add_runs(p, text, size, color, bold)
    return tb


def bullets(s, x, y, w, h, items, size=13, color=TEXT, gap=7,
            bullet_color=GREEN_BRIGHT, spacing=1.2):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap); p.line_spacing = spacing
        r1 = p.add_run(); r1.text = "•  "
        r1.font.size = Pt(size); r1.font.bold = True
        r1.font.color.rgb = bullet_color
        _set_run_fonts(r1)
        _add_runs(p, item, size, color)
    return tb


def footer(s, num, dark=False):
    col = RGBColor(0x9F, 0xC0, 0xB2) if dark else MUTED
    txt(s, 0.65, 7.08, 7.0, 0.24, "ReSort AI  •  Smart Garbage Classification Using YOLO26n",
        8.5, col)
    txt(s, 11.3, 7.08, 1.4, 0.24, f"{num:02d} / {TOTAL:02d}", 8.5, col, align=PP_ALIGN.RIGHT)


def header(s, eyebrow, title, subtitle, num):
    txt(s, 0.65, 0.30, 10.0, 0.26, eyebrow.upper(), 9.5, GREEN_BRIGHT, bold=True)
    txt(s, 0.65, 0.57, 12.0, 0.58, title, 27, TEXT, bold=True)
    txt(s, 0.65, 1.16, 12.0, 0.34, subtitle, 12.5, MUTED)
    footer(s, num)


def pill(s, x, y, w, h, text, bg, fg, size=9, bold=True):
    rect(s, x, y, w, h, bg, None, radius=0.5)
    txt(s, x, y, w, h, text, size, fg, bold=bold, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE)


def stat_card(s, x, y, w, h, label, value, note="", accent=GREEN):
    card(s, x, y, w, h)
    rect(s, x, y, w, 0.07, accent, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
    txt(s, x + 0.16, y + 0.18, w - 0.3, 0.24, label.upper(), 8.5, MUTED, bold=True)
    txt(s, x + 0.16, y + 0.43, w - 0.3, 0.46, value, 21, TEXT, bold=True)
    if note:
        txt(s, x + 0.16, y + 0.92, w - 0.3, 0.26, note, 9, MUTED)


def draw_table(s, x, y, w, col_ws, headers, rows, row_h=0.34, head_h=0.36,
               size=10, head_size=9.5, aligns=None):
    aligns = aligns or [PP_ALIGN.LEFT] * len(col_ws)
    rect(s, x, y, w, head_h, GREEN_DARK, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
    cx = x
    for cw, h, al in zip(col_ws, headers, aligns):
        txt(s, cx + 0.1, y, cw - 0.16, head_h, h, head_size, WHITE, bold=True,
            anchor=MSO_ANCHOR.MIDDLE, align=al)
        cx += cw
    for i, row in enumerate(rows):
        yy = y + head_h + i * row_h
        fill = CARD if i % 2 == 0 else RGBColor(0xF2, 0xF7, 0xF3)
        rect(s, x, yy, w, row_h, fill, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
        cx = x
        for cw, val, al in zip(col_ws, row, aligns):
            txt(s, cx + 0.1, yy, cw - 0.16, row_h, str(val), size, TEXT,
                anchor=MSO_ANCHOR.MIDDLE, align=al)
            cx += cw
    rect(s, x, y, w, head_h + len(rows) * row_h, None, BORDER,
         radius=0, shape=MSO_SHAPE.RECTANGLE, lw=0.5)


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def load_metrics():
    """Load the best available evaluation JSON (prefer test > val, yolo26n > other)."""
    candidates = [p for p in sorted((BASE / "reports" / "eval").glob("*_metrics.json"))
                  if "bench" not in p.name.lower() and "smoke" not in p.name.lower()]
    if not candidates:
        return None
    def score(p):
        n = p.name.lower()
        return (("yolo26n" in n), ("val" in n), ("test" not in n), "cpu" not in n, p.stat().st_mtime)
    return json.loads(max(candidates, key=score).read_text(encoding="utf-8"))


def find_training_plot():
    for p in sorted((BASE / "runs").glob("**/results.png"), key=lambda p: p.stat().st_mtime, reverse=True):
        return p
    return None


def find_confusion_matrix():
    for p in sorted((BASE / "runs").glob("**/confusion_matrix_normalized.png"),
                    key=lambda p: p.stat().st_mtime, reverse=True):
        return p
    for p in sorted((BASE / "runs").glob("**/confusion_matrix.png"),
                    key=lambda p: p.stat().st_mtime, reverse=True):
        return p
    return None


def make_per_class_chart(metrics):
    """Create a grouped bar chart of F1 / mAP@0.5 if matplotlib is available."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except Exception:
        return None
    per = metrics.get("per_class") or []
    if not per:
        return None
    names = [r["class"] for r in per]
    f1s = [r["f1"] for r in per]
    maps = [r["mAP50"] for r in per]
    x = np.arange(len(names)); wd = 0.36
    fig, ax = plt.subplots(figsize=(6.4, 2.9), dpi=180)
    ax.bar(x - wd / 2, f1s, wd, label="F1-score", color="#1e7a5a")
    ax.bar(x + wd / 2, maps, wd, label="mAP@0.50", color="#2b8fd6")
    ax.set_ylim(0, 1); ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", alpha=0.25); ax.legend(fontsize=8, frameon=False, ncol=2)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    out = BASE / "reports" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "per_class_metrics_slide.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    return p


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
METRICS = load_metrics()

# ============================================================
# 1. COVER
# ============================================================
s = new_slide()
rect(s, 9.7, -1.4, 5.4, 5.4, GREEN_DARK, None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 8.8, 2.3, 3.6, 3.6, MINT2, None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 10.2, 0.15, 2.6, 2.6, GREEN, None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 0, 0, 0.22, 7.5, GREEN_BRIGHT, None, radius=0, shape=MSO_SHAPE.RECTANGLE)

pill(s, 0.65, 0.7, 3.4, 0.34, "UNIVERSITY PROJECT", GREEN_DARK, WHITE, 9)
txt(s, 0.65, 1.3, 8.7, 0.4, "ARTIFICIAL INTELLIGENCE  •  COMPUTER VISION", 11, GREEN_BRIGHT, bold=True)
txt(s, 0.65, 1.85, 8.9, 1.05, "ប្រព័ន្ធចាត់ថ្នាក់សំរាមឆ្លាតវៃ", 38, TEXT, bold=True)
txt(s, 0.65, 2.95, 8.9, 0.6, "Smart Garbage Classification Using YOLO26n", 22, GREEN, bold=True)
txt(s, 0.65, 3.65, 8.4, 0.7,
    "Object Detection • Deep Learning • Bounding Box • Real-time Webcam", 13, MUTED)

rect(s, 0.65, 4.55, 8.2, 0.03, BORDER, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
txt(s, 0.65, 4.78, 3.8, 0.28, "PRESENTED BY", 8.5, MUTED, bold=True)
txt(s, 0.65, 5.05, 3.8, 0.42, "Loun Siven", 16, TEXT, bold=True)
txt(s, 4.65, 4.78, 3.8, 0.28, "INSTRUCTOR", 8.5, MUTED, bold=True)
txt(s, 4.65, 5.05, 3.8, 0.42, "Sreng Vichet", 16, TEXT, bold=True)

txt(s, 0.65, 5.72, 8.2, 0.85,
    "National University of Management\nFaculty of Information Technology  •  Artificial Intelligence  •  Class 32/41",
    11, MUTED, spacing=1.35)

# cover right card
card(s, 9.45, 4.25, 3.1, 1.95, GREEN_DARK, None)
txt(s, 9.7, 4.45, 2.6, 0.28, "SYSTEM", 8.5, RGBColor(0x9F, 0xC0, 0xB2), bold=True)
txt(s, 9.7, 4.72, 2.6, 0.5, "ReSort AI", 26, WHITE, bold=True)
txt(s, 9.7, 5.28, 2.6, 0.65, "YOLO26n  •  6 Classes\nImage • Video • Webcam • History", 10.5, RGBColor(0xD5, 0xEE, 0xE2),
    spacing=1.25)
footer(s, 1)
add_notes(s, "Good morning/afternoon. My project is ReSort AI — Smart Garbage Classification Using YOLO26n. "
             "It is an object-detection desktop application that detects garbage in images, videos and live webcam, "
             "shows bounding boxes and confidence, counts objects, and saves detection history. (30 seconds)")

# ============================================================
# 2. PROBLEM & MOTIVATION
# ============================================================
s = new_slide()
header(s, "០១ • បញ្ហា និងហេតុផល", "បញ្ហា និងសារៈសំខាន់នៃគម្រោង",
       "ការបែងចែកសំរាមដោយដៃគឺយឺត ចំណាយពេល និងមានកំហុស", 2)

card(s, 0.65, 1.7, 5.9, 4.55, AMBER_BG, BORDER)
txt(s, 0.95, 1.95, 5.3, 0.4, "បញ្ហា (Problem Statement)", 17, AMBER, bold=True)
bullets(s, 0.95, 2.55, 5.3, 3.5, [
    "បរិមាណសំរាមកើនឡើងជារៀងរាល់ឆ្នាំ ដោយសារការប្រើប្រាស់ និងនគរូបនីយកម្ម",
    "ការបែងចែកសំរាមដោយដៃយឺត អស់កម្លាំង និងមិនស៊ីគ្នា",
    "Image **Classification** ធម្មតាមិនអាចប្រាប់ទីតាំង (**Bounding Box**) និងចំនួនវត្ថុបានទេ",
    "តម្រូវការប្រព័ន្ធ **Computer Vision** ដែលដំណើរការលើកុំព្យូទ័រធម្មតា ដោយមិនចាំបាច់អ៊ីនធឺណិត",
], size=13.2, gap=12, bullet_color=AMBER)

card(s, 6.78, 1.7, 5.9, 4.55, MINT, BORDER)
txt(s, 7.08, 1.95, 5.3, 0.4, "ដំណោះស្រាយ (Solution)", 17, GREEN, bold=True)
bullets(s, 7.08, 2.55, 5.3, 3.5, [
    "**ReSort AI** ប្រើ **YOLO26n Object Detection**",
    "រកឃើញវត្ថុច្រើនក្នុងរូបភាព វីដេអូ និង **Live Webcam** ក្នុងពេលតែមួយ",
    "បង្ហាញ **Bounding Box, Class, Confidence** និងចំនួនសរុប",
    "ចាត់ថ្នាក់ជា 6 ក្រុមវត្ថុធាតុ និងរក្សាទុក **History / CSV**",
], size=13.2, gap=12)

pill(s, 0.65, 6.45, 12.03, 0.42,
     "គោលដៅ៖ ប្រព័ន្ធស្វ័យប្រវត្តិដែលអាចមើលឃើញ ចាត់ថ្នាក់ និងរាប់សំរាមបានយ៉ាងរហ័ស និងអាចទុកចិត្ត",
     GREEN_DARK, WHITE, 11)
footer(s, 2)
add_notes(s, "The problem: manual waste sorting is slow and inconsistent, and simple image classification cannot localize "
             "or count multiple objects. Our solution uses YOLO26n object detection to localize every object with a "
             "bounding box, classify it, show confidence, and summarize counts by material. (45 seconds)")

# ============================================================
# 3. OBJECTIVES & RESEARCH QUESTIONS
# ============================================================
s = new_slide()
header(s, "០២ • គោលបំណង", "គោលបំណង និងសំណួរស្រាវជ្រាវ",
       "Objectives ដែលអាចវាស់វែងបាន និង Research Questions", 3)

card(s, 0.65, 1.7, 7.3, 4.55)
txt(s, 0.95, 1.92, 6.7, 0.38, "គោលបំណង (Objectives)", 16, GREEN, bold=True)
obj_items = [
    "រៀបចំ **Dataset** សំរាម 6 Class ជាទម្រង់ YOLO និងអនុវត្ត **Data Preprocessing**",
    "**Fine-tune** ម៉ូដែល **YOLO26n** ពី Pretrained COCO ទៅលើទិន្នន័យសំរាម",
    "វាយតម្លៃដោយ **Precision, Recall, F1-score, mAP@0.5, mAP@0.5:0.95**",
    "អភិវឌ្ឍកម្មវិធី Desktop គាំទ្រ **Image, Video, Webcam និង History**",
    "វិភាគលទ្ធផល ដែនកំណត់ និងការដាក់ឱ្យប្រើប្រាស់ជាក់ស្តែង",
]
bullets(s, 0.95, 2.45, 6.7, 3.6, obj_items, size=13, gap=12)

card(s, 8.18, 1.7, 4.5, 4.55, MINT, BORDER)
txt(s, 8.48, 1.92, 3.9, 0.38, "Research Questions", 16, GREEN, bold=True)
rqs = [
    "**RQ1:** តើ YOLO26n ដែល Fine-tune អាចរកឃើញសំរាម 6 Class បានល្អប៉ុណ្ណា?",
    "**RQ2:** Precision, Recall, F1-score និង mAP លើ Test Set មានតម្លៃប៉ុន្មាន?",
    "**RQ3:** តើល្បឿន Inference គ្រប់គ្រាន់សម្រាប់ Image / Video / Webcam លើ CPU ដែរឬទេ?",
]
bullets(s, 8.48, 2.45, 3.9, 3.6, rqs, size=12.3, gap=14, bullet_color=GREEN)
footer(s, 3)
add_notes(s, "Objectives are measurable: prepare a labeled dataset, fine-tune YOLO26n, evaluate with standard metrics, "
             "build the desktop system, and analyze deployment. Research questions cover model effectiveness, quantitative "
             "metrics, and CPU usability. (40 seconds)")

# ============================================================
# 4. RELATED WORK / BACKGROUND
# ============================================================
s = new_slide()
header(s, "០៣ • ទ្រឹស្តី និងការងារពាក់ព័ន្ធ", "Object Detection និងគ្រួសារ YOLO",
       "Related Work  •  Deep Learning  •  Computer Vision", 4)

card(s, 0.65, 1.7, 5.9, 4.55, BLUE_BG, BORDER)
txt(s, 0.95, 1.92, 5.3, 0.38, "Object Detection ជាអ្វី?", 16, BLUE, bold=True)
bullets(s, 0.95, 2.45, 5.3, 3.6, [
    "**Two-stage** (Faster R-CNN)៖ ត្រឹមត្រូវខ្ពស់ តែយឺត និងស្មុគស្មាញ",
    "**One-stage** (YOLO)៖ ទស្សន៍ទាយ Box + Class ក្នុងជំហានតែមួយ — ល្បឿនលឿន",
    "ត្រូវការ **Localization** (Bounding Box) + **Classification** + Confidence",
    "YOLO ប្រើ **CNN Deep Learning** ដើម្បីរៀនលក្ខណៈពីរូបភាពដោយស្វ័យប្រវត្តិ",
    "**Transfer Learning**៖ ចាប់ផ្តើមពី COCO Pretrained រួច Fine-tune លើទិន្នន័យសំរាម",
], size=12.6, gap=11, bullet_color=BLUE)

card(s, 6.78, 1.7, 5.9, 4.55, MINT, BORDER)
txt(s, 7.08, 1.92, 5.3, 0.38, "ចំណុចថ្មីរបស់ YOLO26", 16, GREEN, bold=True)
bullets(s, 7.08, 2.45, 5.3, 3.6, [
    "**DFL-free** box regression — Detection Head សាមញ្ញជាង",
    "**End-to-end NMS-free** inference (ជម្រើស)",
    "**ProgLoss + STAL** ជួយវត្ថុតូច (Small-Target-Aware)",
    "**MuSGD Optimizer** និង Training Recipe ថ្មី",
    "ស្រាល៖ ប្រហែល **2.4M parameters, 5.5 GFLOPs** (YOLO26n)",
], size=12.6, gap=11)
footer(s, 4)
add_notes(s, "Related work: two-stage detectors are accurate but slow; one-stage YOLO predicts boxes and classes in one pass. "
             "YOLO26 adds DFL-free regression, optional NMS-free inference, ProgLoss, STAL and MuSGD, making the nano model "
             "accurate and lightweight. We use transfer learning from COCO-pretrained YOLO26n. (50 seconds)")

# ============================================================
# 5. METHODOLOGY / PIPELINE
# ============================================================
s = new_slide()
header(s, "០៤ • វិធីសាស្ត្រ", "Methodology — System Pipeline",
       "ពី Input ទៅ Output ជាជំហានៗ (Architecture / Flowchart)", 5)

stages = [
    ("1", "Input", "Image / Video\nWebcam", BLUE, BLUE_BG),
    ("2", "Preprocessing", "Resize 640 / 480\nRGB • Normalize", GREEN, MINT),
    ("3", "YOLO26n Detector", "Fine-tuned\n6 Classes", GREEN_DARK, MINT2),
    ("4", "Post-processing", "Confidence ≥ 0.25\nNMS • Parse Boxes", AMBER, AMBER_BG),
    ("5", "Material Mapping\n& Output", "6 Categories\nBoxes • Counts", GREEN, MINT),
]
x0, y0, bw, bh, gap = 0.65, 2.0, 2.22, 1.62, 0.22
for i, (num, title, desc, accent, bg) in enumerate(stages):
    x = x0 + i * (bw + gap)
    card(s, x, y0, bw, bh, bg, BORDER)
    rect(s, x, y0, 0.08, bh, accent, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
    txt(s, x + 0.2, y0 + 0.14, 0.4, 0.3, num, 11, accent, bold=True)
    txt(s, x + 0.2, y0 + 0.42, bw - 0.3, 0.5, title, 12.5, TEXT, bold=True, spacing=1.05)
    txt(s, x + 0.2, y0 + 0.98, bw - 0.3, 0.55, desc, 9.5, MUTED, spacing=1.15)
    if i < len(stages) - 1:
        txt(s, x + bw - 0.02, y0 + 0.55, gap + 0.04, 0.4, "→", 18, GREEN_BRIGHT, bold=True,
            align=PP_ALIGN.CENTER)

card(s, 0.65, 3.95, 12.03, 1.2, CARD)
txt(s, 0.95, 4.12, 2.2, 0.35, "Transfer Learning", 12.5, GREEN, bold=True)
flow = "COCO Pretrained YOLO26n  →  Fine-tune លើ Dataset សំរាម  →  Validation / Test  →  Deploy ក្នុង App"
txt(s, 0.95, 4.52, 11.4, 0.42, flow, 14, TEXT, bold=True)

card(s, 0.65, 5.4, 5.9, 1.28, MINT, BORDER)
txt(s, 0.95, 5.55, 5.3, 0.3, "Application Flow", 11.5, GREEN, bold=True)
txt(s, 0.95, 5.88, 5.35, 0.65,
    "Image / Video Frame / Webcam Frame  →  YOLO Detect  →  Draw Boxes  →  UI + History (JSON / CSV)",
    10.5, TEXT, spacing=1.2)
card(s, 6.78, 5.4, 5.9, 1.28, CARD, BORDER)
txt(s, 7.08, 5.55, 5.3, 0.3, "Outputs", 11.5, GREEN, bold=True)
txt(s, 7.08, 5.88, 5.35, 0.65,
    "Bounding Box • Class • Confidence % • Total Objects • Material Summary • Inference Time / FPS",
    10.5, TEXT, spacing=1.2)
footer(s, 5)
add_notes(s, "Pipeline: input goes through preprocessing, YOLO26n predicts boxes, post-processing filters by confidence and "
             "NMS, then results are mapped to six material categories and shown in the UI with history. The model is trained "
             "by transfer learning from COCO-pretrained YOLO26n. (60 seconds)")

# ============================================================
# 6. DATASET & PREPROCESSING
# ============================================================
s = new_slide()
header(s, "០៥ • DATASET", "Dataset និង Data Preprocessing",
       "GARBAGE CLASSIFICATION 3  •  CC BY 4.0  •  10,464 Images", 6)

stats = [
    ("Images", "10,464", "Roboflow / Hugging Face"),
    ("Bounding Boxes", "74,090", "COCO → YOLO labels"),
    ("Classes", "6", "biodegradable … plastic"),
    ("Image Size", "416 × 416", "Resized source images"),
]
for i, (lab, val, note) in enumerate(stats):
    stat_card(s, 0.65 + i * 3.08, 1.68, 2.86, 1.28, lab, val, note,
              accent=[GREEN, BLUE, AMBER, GREEN_BRIGHT][i])

card(s, 0.65, 3.2, 5.9, 3.32)
txt(s, 0.95, 3.38, 5.3, 0.32, "Class Distribution (Boxes)", 13.5, TEXT, bold=True)
rows = [
    ["biodegradable", "45,407", "61.3%"],
    ["glass", "7,809", "10.5%"],
    ["plastic", "5,945", "8.0%"],
    ["metal", "5,841", "7.9%"],
    ["cardboard", "4,698", "6.3%"],
    ["paper", "4,390", "5.9%"],
]
draw_table(s, 0.95, 3.82, 5.3, [2.8, 1.3, 1.2], ["Class", "Boxes", "Share"], rows,
           row_h=0.33, head_h=0.34, size=10.5,
           aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT])

card(s, 6.78, 3.2, 5.9, 3.32, MINT, BORDER)
txt(s, 7.08, 3.38, 5.3, 0.32, "Data Preprocessing", 13.5, GREEN, bold=True)
bullets(s, 7.08, 3.82, 5.3, 2.55, [
    "**COCO JSON → YOLO TXT**៖ class cx cy w h (normalized 0–1)",
    "Clip / Drop Invalid Boxes • **Stratified 70 / 15 / 15 Split**",
    "Augmentation៖ **Mosaic, Flip, Scale, Color Jitter**",
    "Material mapping៖ biodegradable → Organic; cardboard / paper → Paper & Cardboard",
    "Class Imbalance៖ biodegradable មាន 61% នៃ Boxes",
], size=10.8, gap=7)
footer(s, 6)
add_notes(s, "Dataset: GARBAGE CLASSIFICATION 3 from Roboflow, distributed by Hugging Face, CC BY 4.0, 10,464 images "
             "and 74,090 boxes, six classes. We convert COCO boxes to normalized YOLO format, drop invalid boxes, and "
             "re-split stratified 70/15/15 because the original test split had no glass. Limitation: boxes are imbalanced, "
             "biodegradable is 61 percent. (60 seconds)")

# ============================================================
# 7. MODEL SELECTION
# ============================================================
s = new_slide()
header(s, "០៦ • MODEL", "Model Selection — YOLO26n",
       "Nano Detector សម្រាប់ Real-time Object Detection លើកុំព្យូទ័រធម្មតា", 7)

card(s, 0.65, 1.7, 5.9, 4.45)
txt(s, 0.95, 1.9, 5.3, 0.36, "YOLO26n Specifications", 15.5, GREEN, bold=True)
specs = [
    ["Architecture", "YOLO26n (Ultralytics)"],
    ["Task", "Object Detection"],
    ["Parameters", "≈ 2.4 M"],
    ["GFLOPs", "5.5 (640 px)"],
    ["COCO mAP (official)", "≈ 40.9"],
    ["Input (Fine-tune)", "416 × 416"],
    ["Base Weights", "COCO Pretrained → Fine-tune"],
]
draw_table(s, 0.95, 2.38, 5.3, [2.3, 3.0], ["Item", "Value"], specs,
           row_h=0.4, head_h=0.36, size=10.5)

card(s, 6.78, 1.7, 5.9, 4.45, MINT, BORDER)
txt(s, 7.08, 1.9, 5.3, 0.36, "ហេតុអ្វីជ្រើសរើស YOLO26n?", 15.5, GREEN, bold=True)
bullets(s, 7.08, 2.42, 5.3, 3.5, [
    "**ទំនើប និងល្បឿនលឿន** — Single-stage Object Detection",
    "**ស្រាល** — សមស្របសម្រាប់ CPU / Edge Device",
    "រកឃើញ **វត្ថុច្រើន** ក្នុងរូបតែមួយ ជាមួយ Bounding Box",
    "**Transfer Learning**៖ ចំណេះដឹងទូទៅពី COCO → សំរាម",
    "ងាយស្រួល Export ទៅ ONNX / OpenVINO នាពេលអនាគត",
], size=12.2, gap=11)

card(s, 0.65, 6.32, 12.03, 0.48, GREEN_DARK, None)
txt(s, 0.95, 6.32, 11.4, 0.48,
    "Baseline ចាស់៖ YOLO11n 42 Class   →   គម្រោងថ្មី៖ YOLO26n 6 Class (Fine-tuned)   •   App ជ្រើសម៉ូដែលដែលមានស្រាប់ដោយស្វ័យប្រវត្តិ",
    10.8, WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 7)
add_notes(s, "Why YOLO26n: it is the latest lightweight single-stage detector, about 2.4 million parameters and 5.5 GFLOPs, "
             "suitable for laptop and edge deployment, detects multiple objects with boxes, and is easy to fine-tune. "
             "The old bundled model was YOLO11n with 42 classes; the project title requires YOLO26n, so we set up a fine-tune. "
             "(55 seconds)")

# ============================================================
# 8. TRAINING PROCESS
# ============================================================
s = new_slide()
header(s, "០៧ • TRAINING", "Training Process",
       "Fine-tune COCO-pretrained YOLO26n លើ Dataset សំរាម", 8)

card(s, 0.65, 1.7, 6.3, 4.65)
txt(s, 0.95, 1.9, 5.7, 0.34, "Training Setup", 15, GREEN, bold=True)
setup_rows = [
    ["Base weights", "yolo26n.pt (COCO)"],
    ["Dataset", "garbage6 (6 classes)"],
    ["Train / Val", "10,464 (resplit 70/15/15)"],
    ["Input size", "416 × 416"],
    ["Epochs", "50 (early stop patience 15)"],
    ["Batch size", "32"],
    ["Optimizer", "YOLO26 default (MuSGD recipe)"],
    ["Hardware", "NVIDIA T4 (Google Colab)"],
    ["Seed", "42"],
]
draw_table(s, 0.95, 2.35, 5.7, [1.9, 3.8], ["Setting", "Value"], setup_rows,
           row_h=0.4, head_h=0.34, size=10)

card(s, 7.18, 1.7, 5.5, 4.65, MINT, BORDER)
txt(s, 7.48, 1.9, 4.9, 0.34, "Training Practice", 15, GREEN, bold=True)
bullets(s, 7.48, 2.4, 4.9, 2.5, [
    "Fine-tune ពី **COCO Pretrained** ដើម្បីសន្សំពេល និងទិន្នន័យ",
    "រក្សា **best.pt** តាម Validation និងប្រើ **Early Stopping**",
    "រក្សាទុក **results.csv, Loss Curve, PR Curve, Confusion Matrix**",
    "**Reproducible**៖ Seed, Script និង Colab Notebook",
], size=11.4, gap=10)
card(s, 7.48, 5.0, 4.9, 1.08, CARD, BORDER)
txt(s, 7.68, 5.12, 4.5, 0.3, "Local CPU Preliminary Run", 10.5, AMBER, bold=True)
txt(s, 7.68, 5.42, 4.55, 0.6,
    "600 train / 240 val • 12 epochs • 320 px • freeze 10 layers (pipeline validation)",
    9.6, TEXT, spacing=1.15)
footer(s, 8)
add_notes(s, "Training: we start from COCO-pretrained YOLO26n and fine-tune on the 6-class dataset, 416 pixels, batch 32, "
             "50 epochs with early stopping on a Colab T4 GPU. A smaller 12-epoch run on this CPU validates the full pipeline. "
             "All training curves and metrics are saved for reproducibility. (50 seconds)")

# ============================================================
# 9. EVALUATION METRICS
# ============================================================
s = new_slide()
header(s, "០៨ • METRICS", "Evaluation Metrics",
       "របៀបវាស់ភាពត្រឹមត្រូវនៃ Object Detection", 9)

metric_cards = [
    ("Precision", "TP / (TP + FP)", "ក្នុងចំណោមអ្វីដែលរកឃើញ មានប៉ុន្មានត្រឹមត្រូវ?", GREEN, MINT),
    ("Recall", "TP / (TP + FN)", "ក្នុងចំណោមវត្ថុពិត រកឃើញបានប៉ុន្មាន?", BLUE, BLUE_BG),
    ("F1-score", "2 × P × R / (P + R)", "តុល្យភាពរវាង Precision និង Recall", AMBER, AMBER_BG),
]
for i, (name, formula, desc, accent, bg) in enumerate(metric_cards):
    x = 0.65 + i * 4.08
    card(s, x, 1.7, 3.87, 2.05, bg, BORDER)
    rect(s, x, 1.7, 3.87, 0.07, accent, None, radius=0, shape=MSO_SHAPE.RECTANGLE)
    txt(s, x + 0.22, 1.95, 3.4, 0.38, name, 18, accent, bold=True)
    txt(s, x + 0.22, 2.42, 3.4, 0.4, formula, 14, TEXT, bold=True)
    txt(s, x + 0.22, 2.92, 3.45, 0.62, desc, 11, MUTED, spacing=1.15)

card(s, 0.65, 3.95, 5.9, 2.55)
txt(s, 0.95, 4.12, 5.3, 0.35, "mAP & IoU", 15, GREEN, bold=True)
bullets(s, 0.95, 4.58, 5.3, 1.8, [
    "**IoU** = ផ្ទៃប្រសព្វ / ផ្ទៃរួម — វាស់ភាពត្រឹមត្រូវនៃ Bounding Box",
    "**mAP@0.5** = Mean Average Precision នៅ IoU ≥ 0.50",
    "**mAP@0.5:0.95** = មធ្យមលើ IoU 0.50 → 0.95 (កាន់តែតឹងរ៉ឹង)",
], size=11.5, gap=8)

card(s, 6.78, 3.95, 5.9, 2.55, MINT, BORDER)
txt(s, 7.08, 4.12, 5.3, 0.35, "Confusion Matrix", 15, GREEN, bold=True)
txt(s, 7.08, 4.58, 5.35, 1.75,
    "បង្ហាញថា Class ណាត្រូវបានទស្សន៍ទាយត្រូវ និង Class ណាច្រើនត្រូវច្រឡំគ្នា (False Positive / False Negative)។ "
    "យើងវិភាគរួមគ្នាជាមួយ Precision, Recall និង mAP ដើម្បីដឹងថាម៉ូដែលខ្សោយលើវត្ថុណា។",
    11.2, TEXT, spacing=1.3)
footer(s, 9)
add_notes(s, "Metrics: Precision measures how many detections are correct; Recall measures how many real objects were found; "
             "F1 balances both. mAP at IoU 0.5 is the main detection metric, and mAP 0.5 to 0.95 is stricter. The confusion "
             "matrix shows which classes are confused. (50 seconds)")

# ============================================================
# 10. RESULTS & ANALYSIS
# ============================================================
s = new_slide()
header(s, "០៩ • RESULTS", "Results និងការវិភាគ",
       "លទ្ធផលវាយតម្លៃលើ Validation / Test Set", 10)

if METRICS:
    m = METRICS["metrics"]
    per = METRICS.get("per_class", [])
    mname = str(METRICS.get("model_name", ""))
    if "yolo26n" in mname.lower():
        mname = "YOLO26n fine-tune (CPU preliminary)"
    split_label = (f"{mname} • {METRICS.get('split', '')} split • imgsz {METRICS.get('imgsz', '')} "
                   f"• {METRICS.get('images', '')} images • {METRICS.get('instances', '')} boxes")
    cards_data = [
        ("Precision", f"{m['precision']:.3f}"),
        ("Recall", f"{m['recall']:.3f}"),
        ("F1-score", f"{m['f1']:.3f}"),
        ("mAP@0.50", f"{m['mAP50']:.3f}"),
        ("mAP@0.50:0.95", f"{m['mAP50_95']:.3f}"),
    ]
    for i, (lab, val) in enumerate(cards_data):
        stat_card(s, 0.65 + i * 2.43, 1.62, 2.25, 1.12, lab, val, "", accent=[GREEN, BLUE, AMBER, GREEN_DARK, GREEN_BRIGHT][i])
    txt(s, 0.65, 2.84, 12.0, 0.28, split_label, 9.5, MUTED)

    # left: per-class table
    card(s, 0.65, 3.18, 6.25, 3.55)
    txt(s, 0.9, 3.3, 5.7, 0.28, "Per-class Metrics", 12, GREEN, bold=True)
    rows = [[r["class"], f"{r['precision']:.2f}", f"{r['recall']:.2f}", f"{r['f1']:.2f}", f"{r['mAP50']:.2f}"] for r in per]
    if rows:
        draw_table(s, 0.9, 3.66, 5.75, [2.0, 0.95, 0.9, 0.9, 1.0],
                   ["Class", "P", "R", "F1", "mAP50"], rows,
                   row_h=0.36, head_h=0.34, size=9.6, head_size=9.2,
                   aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT])

    # right: chart or confusion matrix
    chart = make_per_class_chart(METRICS)
    img_path = chart or find_confusion_matrix()
    if img_path and img_path.exists():
        rect(s, 7.12, 3.18, 5.56, 3.55, CARD, BORDER, radius=0.05)
        s.shapes.add_picture(str(img_path), Inches(7.22), Inches(3.32), width=Inches(5.36))
    else:
        card(s, 7.12, 3.18, 5.56, 3.55, MINT, BORDER)
        txt(s, 7.4, 3.6, 5.0, 0.4, "See reports/eval/ for plots", 13, GREEN, bold=True)

    # analysis strip at bottom? content ends 6.73; footer at 7.08. Add small note inside left card? skip.
else:
    card(s, 0.65, 1.7, 12.03, 4.55, MINT, BORDER)
    txt(s, 0.95, 2.1, 11.4, 0.5, "Final YOLO26n metrics pending", 22, GREEN, bold=True)
    txt(s, 0.95, 2.8, 11.4, 2.5,
        "ដំណើរការ Training/Eval រួចរាល់ក្នុង scripts/ និង notebooks/។ បន្ទាប់ពីបញ្ចប់ការ Fine-tune លើ Colab GPU "
        "សូមដំណើរការ scripts/evaluate.py ដើម្បីបញ្ចូល Precision, Recall, F1-score, mAP@0.5, mAP@0.5:0.95 "
        "និង Per-class metrics ចូល Slide នេះដោយស្វ័យប្រវត្តិ (រត់ python make_slides.py ម្តងទៀត)។",
        13, TEXT, spacing=1.4)
footer(s, 10)
add_notes(s, "Results slide: replace with the latest numbers from scripts/evaluate.py. Highlight best and weakest classes, "
             "explain class imbalance and annotation noise, and mention CPU latency. (60–90 seconds)")

# ============================================================
# 11. SYSTEM IMPLEMENTATION (5 screens)
# ============================================================
s = new_slide()
header(s, "១០ • SYSTEM", "System Implementation — ReSort AI",
       "Desktop App 5 មុខងារសំខាន់៖ Dashboard • Image • Video • Live Webcam • History", 11)

screen_files = [
    ("Dashboard", ASSETS / "figma_dashboard.png", "សង្ខេបស្ថិតិ និង Recent Activity"),
    ("Image Detection", ASSETS / "figma_image_detection.png", "Upload រូបភាព → Boxes + Confidence + Counts"),
    ("Video Detection", ASSETS / "figma_video_detection.png", "Upload វីដេអូ → Progress + Peak Objects"),
    ("Live Webcam", ASSETS / "figma_live_webcam.png", "Real-time Detection + FPS + Recording"),
    ("Detection History", ASSETS / "figma_detection_history.png", "Search • Filter • Details • Export CSV"),
]
cell_w = 3.4
cell_h = cell_w / 1.5  # Figma screenshots are 1440x960 (3:2)
x0 = 0.65 + (12.03 - (3 * cell_w + 2 * 0.22)) / 2
for i, (name, path, caption) in enumerate(screen_files):
    col, row = i % 3, i // 3
    x = x0 + col * (cell_w + 0.22)
    y = 1.5 + row * (cell_h + 0.46)
    if path.exists():
        rect(s, x - 0.02, y - 0.02, cell_w + 0.04, cell_h + 0.04, CARD, BORDER, radius=0.04)
        s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(cell_w))
    txt(s, x, y + cell_h + 0.03, cell_w, 0.22, name, 10.5, GREEN, bold=True)
    txt(s, x, y + cell_h + 0.24, cell_w, 0.2, caption, 8.4, MUTED)

# 6th cell = feature summary
x = x0 + 2 * (cell_w + 0.22)
y = 1.5 + (cell_h + 0.46)
card(s, x, y, cell_w, cell_h, MINT, BORDER)
txt(s, x + 0.18, y + 0.13, cell_w - 0.3, 0.26, "Key Features", 11, GREEN, bold=True)
bullets(s, x + 0.18, y + 0.46, cell_w - 0.3, cell_h - 0.55, [
    "Multi-object detection",
    "6 material categories",
    "Confidence + inference time",
    "History JSON / CSV export",
    "CPU & GPU auto-select",
], size=9.2, gap=3, spacing=1.1)
footer(s, 11)
add_notes(s, "System implementation: five screens matching the Figma design — Dashboard, Image Detection, Video Detection, "
             "Live Webcam and Detection History. All screens are implemented in app.py and were smoke-tested. The live demo "
             "will show Image, Video, Webcam and History. (60 seconds)")

# ============================================================
# 12. LIMITATIONS & FUTURE WORK
# ============================================================
s = new_slide()
header(s, "១១ • LIMITATIONS", "ដែនកំណត់ និងការអភិវឌ្ឍបន្ថែម",
       "Limitations & Future Improvements", 12)

card(s, 0.65, 1.7, 5.9, 4.55, RED_BG, BORDER)
txt(s, 0.95, 1.92, 5.3, 0.38, "ដែនកំណត់ (Limitations)", 16, RED, bold=True)
bullets(s, 0.95, 2.45, 5.3, 3.6, [
    "**Class Imbalance**៖ biodegradable មាន 61% នៃ Boxes",
    "**Domain Shift**៖ រូបភាពពីអ៊ីនធឺណិតខុសពីសំរាមពិតក្នុងបន្ទប់/កាមេរ៉ា",
    "**Annotation Noise**៖ Boxes ត្រួតគ្នា ឬមិនពេញលេញក្នុង Dataset សាធារណៈ",
    "គ្មាន **Object Tracking**៖ ចំនួនក្នុងវីដេអូជា Peak ក្នុង Frame មួយ",
    "**CPU Latency**៖ យឺតជាង GPU ពេលកុំព្យូទ័រមានការងារច្រើន",
    "6 Class គ្រប់គ្រាន់សម្រាប់ Demo តែមិនលម្អិតដូច 42 Class",
], size=11.8, gap=9, bullet_color=RED)

card(s, 6.78, 1.7, 5.9, 4.55, MINT, BORDER)
txt(s, 7.08, 1.92, 5.3, 0.38, "ការអភិវឌ្ឍបន្ថែម (Future Work)", 16, GREEN, bold=True)
bullets(s, 7.08, 2.45, 5.3, 3.6, [
    "Train យូរជាងលើ GPU • TTA / Ensemble • បន្ថែមទិន្នន័យ Class តិច",
    "**Export** ទៅ ONNX / OpenVINO / TensorRT / INT8 សម្រាប់ Edge",
    "សាកល្បង **NMS-free End-to-end** inference របស់ YOLO26",
    "បន្ថែម **Object Tracking** (ByteTrack) រាប់វត្ថុតែមួយ",
    "ប្រមូលទិន្នន័យសំរាមក្នុងស្រុក ដើម្បីកាត់បន្ថយ Domain Shift",
    "បន្ថែម Web / Mobile App និង Threshold Slider",
], size=11.8, gap=9)
footer(s, 12)
add_notes(s, "Limitations: class imbalance, domain shift between web images and the demo room, annotation noise, no "
             "tracking, CPU latency, and only six coarse classes. Future work: longer GPU training, TTA/ensemble, ONNX / "
             "OpenVINO / INT8 export, NMS-free mode, tracking, local Khmer waste data, and a web/mobile version. (50 seconds)")

# ============================================================
# 13. CONCLUSION & THANK YOU
# ============================================================
s = new_slide(GREEN_DARK)
rect(s, 9.0, -1.6, 5.6, 5.6, RGBColor(0x1A, 0x4A, 0x3C), None, radius=0, shape=MSO_SHAPE.OVAL)
rect(s, 10.4, 2.3, 3.8, 3.8, RGBColor(0x1F, 0x5A, 0x48), None, radius=0, shape=MSO_SHAPE.OVAL)
txt(s, 0.65, 0.45, 8.0, 0.28, "១២ • CONCLUSION", 9.5, RGBColor(0x8F, 0xE0, 0xBB), bold=True)
txt(s, 0.65, 0.78, 8.6, 0.6, "សេចក្តីសន្និដ្ឋាន", 30, WHITE, bold=True)
txt(s, 0.65, 1.45, 8.6, 0.36, "Conclusion  •  Q&A  •  Live Demo", 13, RGBColor(0xB9, 0xD8, 0xCA))

bullets(s, 0.65, 2.05, 8.3, 3.2, [
    "**ReSort AI** ប្រើ **YOLO26n Object Detection** សម្រាប់ចាត់ថ្នាក់សំរាម 6 Class",
    "គាំទ្រ **Image, Video, Live Webcam, Multi-object Detection និង History/CSV**",
    "មាន **Dataset → Preprocessing → Training → Validation → Evaluation** ជាប្រព័ន្ធ",
    "វាយតម្លៃដោយ **Precision, Recall, F1-score, mAP@0.5, mAP@0.5:0.95**",
    "ដំណើរការលើ **CPU និង GPU** ដោយមិនចាំបាច់អ៊ីនធឺណិត",
], size=13.2, color=WHITE, gap=12, bullet_color=RGBColor(0x8F, 0xE0, 0xBB))

card(s, 9.1, 2.15, 3.6, 2.55, RGBColor(0x1A, 0x4A, 0x3C), None)
txt(s, 9.35, 2.45, 3.1, 0.7, "សូមអរគុណ!", 30, WHITE, bold=True)
txt(s, 9.35, 3.3, 3.1, 0.4, "Questions & Answers", 14, RGBColor(0x8F, 0xE0, 0xBB), bold=True)
txt(s, 9.35, 3.78, 3.1, 0.7, "Live Demo\nReSort AI Desktop App", 11.5, RGBColor(0xD5, 0xEE, 0xE2), spacing=1.25)

txt(s, 0.65, 5.75, 8.3, 0.8,
    "Loun Siven  •  Class 32/41\nNational University of Management  •  Faculty of Information Technology",
    11, RGBColor(0xB9, 0xD8, 0xCA), spacing=1.35)
pill(s, 0.65, 6.65, 3.0, 0.36, "YOLO26n  •  6 Classes", RGBColor(0x2E, 0xA8, 0x7A), GREEN_DARK, 9.5)
footer(s, 13, dark=True)
add_notes(s, "Conclusion: ReSort AI uses fine-tuned YOLO26n to detect and classify six garbage classes from image, video and "
             "webcam, with history and CSV export. It covers the full dataset, training, validation and evaluation pipeline "
             "and runs offline on CPU or GPU. Thank you — now I am happy to answer questions and give a live demo. (40 seconds)")

prs.save(OUT)
print(f"Saved: {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")

# Optional PDF preview (helps verify Khmer rendering and gives a demo backup)
try:
    import shutil, subprocess
    if shutil.which("libreoffice") or shutil.which("soffice"):
        soffice = shutil.which("soffice") or "libreoffice"
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(BASE), str(OUT)],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        if OUT_PDF.exists():
            print(f"Saved PDF preview: {OUT_PDF}")
except Exception as exc:
    print(f"PDF preview skipped: {exc}")
