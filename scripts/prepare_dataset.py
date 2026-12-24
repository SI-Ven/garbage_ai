#!/usr/bin/env python3
"""Download/prepare the 6-class garbage object-detection dataset in YOLO format.

Dataset: keremberke/garbage-object-detection (Hugging Face)
Source : GARBAGE CLASSIFICATION 3 (Roboflow Universe, Material Identification)
License: CC BY 4.0
Classes: biodegradable, cardboard, glass, metal, paper, plastic
         10,464 images with COCO bounding-box annotations (416x416).

This script:
  1. downloads the three COCO zip files from Hugging Face (unless already extracted),
  2. converts COCO bboxes to YOLO txt labels,
  3. writes a portable data.yaml (no hard-coded absolute path),
  4. optionally re-splits all images with a stratified 70/15/15 split (--resplit),
     because the original Roboflow splits are heavily imbalanced per class
     (its test split has zero glass images),
  5. optionally sub-samples each split for fast CPU experiments.

Output layout:
  dataset/garbage6/
    data.yaml
    images/train/*.jpg  images/val/*.jpg  images/test/*.jpg
    labels/train/*.txt  labels/val/*.txt  labels/test/*.txt

Examples:
  python scripts/prepare_dataset.py --resplit                # full dataset, stratified split
  python scripts/prepare_dataset.py --out dataset/garbage6_small --max-train 600 --max-val 240 --max-test 240
  python scripts/prepare_dataset.py --source-dir /tmp/opencode/garbage_dataset/extracted
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import shutil
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
HF_BASE = "https://huggingface.co/datasets/keremberke/garbage-object-detection/resolve/main/data"
SPLITS = {"train": "train", "valid": "val", "test": "test"}


def download_and_extract(raw_dir: Path) -> Path:
    """Download train/valid/test zips from Hugging Face and extract them."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:
        zip_path = raw_dir / f"{split}.zip"
        if not zip_path.exists() or zip_path.stat().st_size < 1024:
            url = f"{HF_BASE}/{split}.zip"
            print(f"[download] {url}")
            urllib.request.urlretrieve(url, zip_path)
        out_dir = raw_dir / "extracted" / split
        if not (out_dir.exists() and glob.glob(str(out_dir / "*.json"))):
            print(f"[unzip] {zip_path.name}")
            out_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(out_dir)
    return raw_dir / "extracted"


def load_records(src_dir: Path, split_name: str, names: list[str]) -> list[dict]:
    """Read one COCO split into lightweight records."""
    json_files = glob.glob(str(src_dir / "*.json"))
    if not json_files:
        raise FileNotFoundError(f"No COCO json found in {src_dir}")
    data = json.loads(Path(json_files[0]).read_text(encoding="utf-8"))
    categories = sorted(data["categories"], key=lambda c: c["id"])
    names[:] = [c["name"] for c in categories]
    cat_id_to_yolo = {c["id"]: i for i, c in enumerate(categories)}
    cat_id_to_name = {c["id"]: c["name"] for c in categories}

    anns_by_image: dict[int, list] = {}
    for ann in data.get("annotations", []):
        if "bbox" in ann:
            anns_by_image.setdefault(ann["image_id"], []).append(ann)

    records = []
    for im in data["images"]:
        anns = anns_by_image.get(im["id"], [])
        if not anns:
            continue
        anns_clean = [(cat_id_to_yolo[a["category_id"]], cat_id_to_name[a["category_id"]], a["bbox"])
                      for a in anns]
        dominant = Counter(a[1] for a in anns_clean).most_common(1)[0][0]
        records.append({
            "src": src_dir / im["file_name"],
            "file_name": im["file_name"],
            "width": float(im["width"]),
            "height": float(im["height"]),
            "anns": anns_clean,
            "dominant": dominant,
            "orig_split": split_name,
        })
    return records


def stratified_subset(records: list[dict], limit: int, seed: int) -> list[dict]:
    """Pick up to `limit` records, balanced across dominant classes."""
    if not limit or limit >= len(records):
        return records
    rng = random.Random(seed)
    buckets: dict[str, list] = {}
    for r in records:
        buckets.setdefault(r["dominant"], []).append(r)
    for b in buckets.values():
        rng.shuffle(b)
    picked: list = []
    keys = sorted(buckets)
    while len(picked) < limit:
        progressed = False
        for k in keys:
            if buckets[k] and len(picked) < limit:
                picked.append(buckets[k].pop())
                progressed = True
        if not progressed:
            break
    rng.shuffle(picked)
    return picked


def write_split(records: list[dict], out_dir: Path, split_name: str, names: list[str]) -> Counter:
    img_out = out_dir / "images" / split_name
    lbl_out = out_dir / "labels" / split_name
    img_out.mkdir(parents=True, exist_ok=True)
    lbl_out.mkdir(parents=True, exist_ok=True)
    counts: Counter = Counter()
    skipped = 0
    for rec in records:
        if not rec["src"].exists():
            skipped += 1
            continue
        w, h = rec["width"], rec["height"]
        if w <= 0 or h <= 0:
            skipped += 1
            continue
        lines = []
        for cls, cat_name, bbox in rec["anns"]:
            x, y, bw, bh = bbox
            if bw <= 1 or bh <= 1:
                continue
            x1, y1 = max(0.0, x), max(0.0, y)
            x2, y2 = min(w, x + bw), min(h, y + bh)
            bw, bh = x2 - x1, y2 - y1
            if bw <= 1 or bh <= 1:
                continue
            cx, cy = (x1 + bw / 2) / w, (y1 + bh / 2) / h
            lines.append(f"{cls} {cx:.6f} {cy:.6f} {bw / w:.6f} {bh / h:.6f}")
            counts[names[cls]] += 1
        if not lines:
            skipped += 1
            continue
        shutil.copy2(rec["src"], img_out / rec["file_name"])
        (lbl_out / f"{Path(rec['file_name']).stem}.txt").write_text(
            "\n".join(lines) + "\n", encoding="utf-8")
    print(f"[{split_name}] images={len(records) - skipped} boxes={sum(counts.values())} "
          f"skipped={skipped} labels={dict(counts)}")
    return counts


def write_yaml(out_dir: Path, names: list[str]) -> None:
    lines = [
        "# Generated by scripts/prepare_dataset.py",
        "# No absolute 'path' key: Ultralytics resolves paths relative to this file.",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "",
        "names:",
    ]
    lines += [f"  {i}: {n}" for i, n in enumerate(names)]
    (out_dir / "data.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Prepare 6-class garbage dataset in YOLO format")
    ap.add_argument("--out", default=str(BASE / "dataset" / "garbage6"))
    ap.add_argument("--raw-dir", default=str(BASE / "dataset" / "raw"))
    ap.add_argument("--source-dir", default=None, help="Already-extracted dir containing train/ valid/ test/")
    ap.add_argument("--resplit", action="store_true",
                    help="Re-split all images stratified by dominant class (70/15/15) to fix the skewed original splits")
    ap.add_argument("--val-frac", type=float, default=0.15)
    ap.add_argument("--test-frac", type=float, default=0.15)
    ap.add_argument("--max-train", type=int, default=0, help="0 = all images")
    ap.add_argument("--max-val", type=int, default=0)
    ap.add_argument("--max-test", type=int, default=0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out).resolve()
    if out_dir.exists() and any((out_dir / "images").glob("*/*")) and not args.overwrite:
        print(f"[skip] {out_dir} already contains images (use --overwrite to rebuild)")
        return
    if args.overwrite and out_dir.exists():
        shutil.rmtree(out_dir)

    src_root = Path(args.source_dir).resolve() if args.source_dir else download_and_extract(Path(args.raw_dir).resolve())
    names: list[str] = []
    split_records: dict[str, list[dict]] = {}
    for src_split, out_split in SPLITS.items():
        split_records[out_split] = load_records(src_root / src_split, out_split, names)

    if args.resplit:
        all_records = [r for recs in split_records.values() for r in recs]
        rng = random.Random(args.seed)
        split_records = {"train": [], "val": [], "test": []}
        by_class: dict[str, list] = {}
        for r in all_records:
            by_class.setdefault(r["dominant"], []).append(r)
        for cls in sorted(by_class):
            recs = by_class[cls]
            rng.shuffle(recs)
            n = len(recs)
            n_test = max(1, int(round(n * args.test_frac))) if n >= 3 else 0
            n_val = max(1, int(round(n * args.val_frac))) if n >= 3 else 0
            n_train = n - n_test - n_val
            split_records["test"].extend(recs[:n_test])
            split_records["val"].extend(recs[n_test:n_test + n_val])
            split_records["train"].extend(recs[n_test + n_val:])
        for k in split_records:
            rng.shuffle(split_records[k])
        print(f"[resplit] stratified 70/15/15 by dominant class -> "
              f"train={len(split_records['train'])} val={len(split_records['val'])} test={len(split_records['test'])}")

    limits = {"train": args.max_train, "val": args.max_val, "test": args.max_test}
    for out_split in ["train", "val", "test"]:
        recs = stratified_subset(split_records[out_split], limits[out_split], args.seed)
        write_split(recs, out_dir, out_split, names)

    write_yaml(out_dir, names)
    print(f"\nDataset ready: {out_dir / 'data.yaml'}")


if __name__ == "__main__":
    main()
