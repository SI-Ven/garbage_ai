#!/usr/bin/env python3
"""Fast pre-commit / pre-demo smoke test (headless, no GUI window required).

Checks:
  1. Python + required packages + model file exist.
  2. Model loads and reports task/classes/device.
  3. Inference on all bundled sample images works and is reasonably fast.
  4. Detection -> material mapping covers every model class.
  5. history.json entries are internally consistent.
  6. Optional Tkinter import check.

Run:
  python scripts/smoke_test.py
  python scripts/smoke_test.py --model models/waste_classification_yolo26n.pt
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None, help="Override model path")
    ap.add_argument("--device", default=None, help="cpu or cuda:0")
    ap.add_argument("--max-ms", type=float, default=1500.0, help="Max acceptable mean inference ms/image")
    args = ap.parse_args()

    # Importing app validates ultralytics/torch/cv2/PIL and loads helper functions.
    import app as app_mod  # noqa: E402

    if args.model:
        model_path = Path(args.model)
        if not model_path.is_absolute():
            model_path = (BASE / model_path).resolve()
    else:
        model_path = app_mod.MODEL_PATH
    device = args.device or app_mod.DEVICE
    print(f"[1] Python {sys.version.split()[0]} | app.py import OK | model={model_path.name} | device={device}")

    if not model_path.exists():
        print(f"FAIL: model not found: {model_path}")
        return 1

    from ultralytics import YOLO
    model = YOLO(str(model_path))
    names = getattr(model, "names", {})
    params = sum(p.numel() for p in model.model.parameters()) / 1e6
    print(f"[2] Model loaded: task={model.task} classes={len(names)} params={params:.2f}M")

    unmapped = [n for n in names.values() if str(n).strip().lower() not in app_mod.CLASS_TO_MATERIAL]
    if unmapped:
        print(f"WARN: classes defaulting to 'Other' via fallback: {unmapped[:10]}"
              f"{' ...' if len(unmapped) > 10 else ''}")
    else:
        print("[3] All model classes map explicitly to a material category")

    samples = sorted((BASE / "samples").glob("demo_*.png"))
    if not samples:
        print("FAIL: no samples/demo_*.png found")
        return 1
    # Warm-up
    import cv2
    import numpy as np
    model.predict(np.zeros((480, 640, 3), dtype=np.uint8), imgsz=app_mod.IMGSZ_STREAM,
                  verbose=False, device=device)
    times = []
    ok = True
    print("[4] Sample image inference:")
    for p in samples:
        frame = cv2.imread(str(p))
        if frame is None:
            print(f"  - {p.name}: unreadable")
            ok = False
            continue
        t0 = time.perf_counter()
        dets, ms = app_mod.detect_objects(model, frame, app_mod.IMGSZ_IMAGE, device=device)
        times.append(ms)
        counts, avg = app_mod.summarize(dets)
        print(f"  - {p.name}: {len(dets)} objects | {counts} | avg_conf={avg:.2f} | {ms:.0f} ms")
    mean_ms = sum(times) / len(times) if times else 0
    print(f"    mean: {mean_ms:.0f} ms/image ({1000 / max(mean_ms, 1e-6):.1f} FPS)")
    if mean_ms > args.max_ms:
        print(f"WARN: mean latency {mean_ms:.0f} ms exceeds --max-ms {args.max_ms:.0f} on {device}")

    hist_path = BASE / "history.json"
    if hist_path.exists():
        entries = json.loads(hist_path.read_text(encoding="utf-8"))
        bad = [e.get("id") for e in entries
               if sum(e.get("categories", {}).values()) != e.get("total_objects", 0)]
        if bad:
            print(f"FAIL: inconsistent history entries (categories != total_objects): {bad}")
            ok = False
        else:
            print(f"[5] history.json OK ({len(entries)} entries, all totals consistent)")

    try:
        import tkinter  # noqa: F401
        print("[6] Tkinter import OK")
    except Exception as exc:
        print(f"WARN: Tkinter not importable in this shell: {exc}")

    print("SMOKE TEST", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
