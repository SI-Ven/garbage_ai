#!/usr/bin/env python3
"""Create clean report figures from training results.csv and evaluation metrics JSON."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent.parent


def training_plot(run_dir: Path, out_path: Path):
    rows = list(csv.DictReader(open(run_dir / "results.csv", encoding="utf-8")))
    ep = [int(r["epoch"]) for r in rows]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.4), dpi=160)
    ax = axes[0, 0]
    ax.plot(ep, [float(r["train/box_loss"]) for r in rows], label="train", marker="o", ms=3, color="#1e7a5a")
    ax.plot(ep, [float(r["val/box_loss"]) for r in rows], label="val", marker="o", ms=3, color="#2b8fd6")
    ax.set_title("Box loss"); ax.legend(frameon=False, fontsize=8)
    ax = axes[0, 1]
    ax.plot(ep, [float(r["train/cls_loss"]) for r in rows], label="train", marker="o", ms=3, color="#1e7a5a")
    ax.plot(ep, [float(r["val/cls_loss"]) for r in rows], label="val", marker="o", ms=3, color="#2b8fd6")
    ax.set_title("Classification loss"); ax.legend(frameon=False, fontsize=8)
    ax = axes[0, 2]
    ax.plot(ep, [float(r["train/l1_loss"]) for r in rows], label="train", marker="o", ms=3, color="#1e7a5a")
    ax.plot(ep, [float(r["val/l1_loss"]) for r in rows], label="val", marker="o", ms=3, color="#2b8fd6")
    ax.set_title("L1 loss"); ax.legend(frameon=False, fontsize=8)

    ax = axes[1, 0]
    ax.plot(ep, [float(r["metrics/precision(B)"]) for r in rows], label="Precision", marker="o", ms=3, color="#d97706")
    ax.plot(ep, [float(r["metrics/recall(B)"]) for r in rows], label="Recall", marker="o", ms=3, color="#2b8fd6")
    ax.set_title("Precision / Recall"); ax.legend(frameon=False, fontsize=8); ax.set_ylim(0, 0.7)
    ax = axes[1, 1]
    ax.plot(ep, [float(r["metrics/mAP50(B)"]) for r in rows], label="mAP@0.50", marker="o", ms=3, color="#1e7a5a")
    ax.plot(ep, [float(r["metrics/mAP50-95(B)"]) for r in rows], label="mAP@0.50:0.95", marker="o", ms=3, color="#64748b")
    ax.set_title("mAP"); ax.legend(frameon=False, fontsize=8); ax.set_ylim(0, 0.6)
    ax = axes[1, 2]
    ax.plot(ep, [float(r["metrics/mAP50(B)"]) for r in rows], label="mAP@0.50", marker="o", ms=3, color="#1e7a5a")
    ax.fill_between(ep, [float(r["metrics/mAP50(B)"]) for r in rows], alpha=0.12, color="#1e7a5a")
    ax.set_title("Validation mAP@0.50 trend"); ax.set_ylim(0, 0.6)

    for a in axes.flat:
        a.set_xlabel("Epoch"); a.grid(alpha=0.25)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    fig.suptitle("YOLO26n fine-tuning — 12 epochs (600 train / 240 val, 320 px, CPU preliminary)", fontsize=12, color="#16241f")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def per_class_plot(metrics_json: Path, out_path: Path):
    data = json.loads(metrics_json.read_text(encoding="utf-8"))
    per = data["per_class"]
    names = [r["class"] for r in per]
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.0), dpi=160)
    ax = axes[0]
    w = 0.26
    ax.bar(x - w, [r["precision"] for r in per], w, label="Precision", color="#1e7a5a")
    ax.bar(x, [r["recall"] for r in per], w, label="Recall", color="#2b8fd6")
    ax.bar(x + w, [r["f1"] for r in per], w, label="F1-score", color="#d97706")
    ax.set_title("Precision / Recall / F1 by class"); ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=8, ncol=3)
    ax = axes[1]
    w = 0.35
    ax.bar(x - w / 2, [r["mAP50"] for r in per], w, label="mAP@0.50", color="#1e7a5a")
    ax.bar(x + w / 2, [r["mAP50_95"] for r in per], w, label="mAP@0.50:0.95", color="#64748b")
    ax.set_title("mAP by class"); ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=8)
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=20, ha="right", fontsize=8)
        ax.grid(axis="y", alpha=0.25)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    m = data["metrics"]
    fig.suptitle(
        f"Validation metrics — {data.get('split','val')} split ({data.get('images','?')} images, "
        f"{data.get('instances','?')} boxes) | P={m['precision']:.3f} R={m['recall']:.3f} "
        f"F1={m['f1']:.3f} mAP50={m['mAP50']:.3f} mAP50-95={m['mAP50_95']:.3f}",
        fontsize=10, color="#16241f")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", default=str(BASE / "runs" / "yolo26n_cpu_prelim"))
    ap.add_argument("--metrics", default=str(BASE / "reports" / "eval" / "yolo26n_val_metrics.json"))
    ap.add_argument("--out", default=str(BASE / "reports" / "figures"))
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    run_dir = Path(args.run_dir)
    if (run_dir / "results.csv").exists():
        training_plot(run_dir, out / "training_curves.png")
        print("saved", out / "training_curves.png")
    if Path(args.metrics).exists():
        per_class_plot(Path(args.metrics), out / "per_class_metrics.png")
        print("saved", out / "per_class_metrics.png")


if __name__ == "__main__":
    main()
