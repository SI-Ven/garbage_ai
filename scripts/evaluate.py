#!/usr/bin/env python3
"""Evaluate a YOLO model on a YOLO-format dataset split and save reproducible metrics.

Outputs (in reports/eval/):
  <run>_metrics.json   overall + per-class Precision, Recall, F1, mAP50, mAP50-95
  <run>_per_class.csv  one row per class
  <run>_summary.md     ready-to-paste Markdown table for the report
  plots are saved by Ultralytics under runs/detect/<run>/ when --plots is used.

Example:
  python scripts/evaluate.py --model models/waste_classification_yolo26n.pt \
      --data dataset/garbage6/data.yaml --split test --imgsz 416
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import yaml
from ultralytics import YOLO

BASE = Path(__file__).resolve().parent.parent


def default_model() -> Path:
    p26 = BASE / "models" / "waste_classification_yolo26n.pt"
    p11 = BASE / "models" / "waste_classification_yolo11n.pt"
    return p26 if p26.exists() else p11


def f1(p: float, r: float) -> float:
    return 2 * p * r / (p + r) if (p + r) > 0 else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(default_model()))
    ap.add_argument("--data", default=str(BASE / "dataset" / "garbage6" / "data.yaml"))
    ap.add_argument("--split", default="val", choices=["train", "val", "test"])
    ap.add_argument("--imgsz", type=int, default=416)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--run", default=None, help="Run name (default: <model>_<split>)")
    ap.add_argument("--out-dir", default=str(BASE / "reports" / "eval"))
    ap.add_argument("--plots", action="store_true", help="Save confusion matrix / PR curves")
    args = ap.parse_args()

    model_path = Path(args.model)
    if not model_path.is_absolute():
        model_path = (BASE / model_path).resolve()
    data_path = Path(args.data)
    if not data_path.is_absolute():
        data_path = (BASE / data_path).resolve()
    if not model_path.exists():
        raise SystemExit(f"Model not found: {model_path}")
    if not data_path.exists():
        raise SystemExit(f"data.yaml not found: {data_path}")

    run_name = args.run or f"{model_path.stem}_{args.split}"
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(model_path))
    metrics = model.val(
        data=str(data_path),
        split=args.split,
        imgsz=args.imgsz,
        device=args.device,
        project=str(BASE / "runs" / "eval"),
        name=run_name,
        exist_ok=True,
        plots=args.plots,
        verbose=True,
    )
    box = metrics.box
    names = metrics.names
    per_class = []
    for j, cls_idx in enumerate(box.ap_class_index.tolist()):
        p = float(box.p[j]); r = float(box.r[j])
        per_class.append({
            "class_id": int(cls_idx),
            "class": names.get(int(cls_idx), str(cls_idx)),
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1(p, r), 4),
            "mAP50": round(float(box.ap50[j]), 4),
            "mAP50_95": round(float(box.ap[j]), 4),
        })

    instances = int(metrics.nt_per_class.sum()) if getattr(metrics, "nt_per_class", None) is not None else None
    images = None
    try:
        data_cfg = yaml.safe_load(data_path.read_text(encoding="utf-8"))
        split_rel = data_cfg.get(args.split)
        if split_rel:
            img_dir = (data_path.parent / split_rel).resolve()
            images = len([p for p in img_dir.iterdir()
                          if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}])
    except Exception:
        pass
    speed = {}
    try:
        speed = {k: round(float(v), 2) for k, v in (metrics.speed or {}).items()}
    except Exception:
        pass

    model_name = model_path.stem
    if model_name == "best" and model_path.parent.name == "weights":
        model_name = model_path.parent.parent.name + "_best"
    elif "yolo26n" in model_path.name.lower():
        model_name = "yolo26n_cpu_prelim_best" if model_path.parent.name == "weights" else model_path.stem
    summary = {
        "model": str(model_path),
        "model_name": model_name,
        "data": str(data_path),
        "split": args.split,
        "imgsz": args.imgsz,
        "device": args.device,
        "images": images,
        "instances": instances,
        "speed_ms_per_image": speed,
        "metrics": {
            "precision": round(float(box.mp), 4),
            "recall": round(float(box.mr), 4),
            "f1": round(f1(float(box.mp), float(box.mr)), 4),
            "mAP50": round(float(box.map50), 4),
            "mAP75": round(float(box.map75), 4),
            "mAP50_95": round(float(box.map), 4),
        },
        "per_class": per_class,
    }

    (out_dir / f"{run_name}_metrics.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    with open(out_dir / f"{run_name}_per_class.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["class", "precision", "recall", "f1", "mAP50", "mAP50_95"])
        writer.writeheader()
        for row in per_class:
            writer.writerow({k: row[k] for k in ["class", "precision", "recall", "f1", "mAP50", "mAP50_95"]})

    md = [
        f"### Evaluation — `{model_path.name}` on **{args.split}** split (imgsz={args.imgsz})",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Precision | {summary['metrics']['precision']:.3f} |",
        f"| Recall | {summary['metrics']['recall']:.3f} |",
        f"| F1-score | {summary['metrics']['f1']:.3f} |",
        f"| mAP@0.50 | {summary['metrics']['mAP50']:.3f} |",
        f"| mAP@0.50:0.95 | {summary['metrics']['mAP50_95']:.3f} |",
        "",
        "| Class | Precision | Recall | F1 | mAP@0.50 | mAP@0.50:0.95 |",
        "|---|---|---|---|---|---|",
    ]
    for row in per_class:
        md.append(f"| {row['class']} | {row['precision']:.3f} | {row['recall']:.3f} | "
                  f"{row['f1']:.3f} | {row['mAP50']:.3f} | {row['mAP50_95']:.3f} |")
    (out_dir / f"{run_name}_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("\n" + "\n".join(md))
    print(f"\nSaved: {out_dir / (run_name + '_metrics.json')}")


if __name__ == "__main__":
    main()
