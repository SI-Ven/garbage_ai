#!/usr/bin/env python3
"""Build curated demo images + a short demo video that match the trained model's classes.

Instead of generic web photos, this script scans a YOLO-format dataset split
(e.g. the held-out val/test images), runs the same prediction settings as the
app (conf=0.25, imgsz=640), and keeps only images where the model's detections
match the ground-truth labels with no false class and high confidence.
It then writes:

  demo_media/images/*.jpg           originals to upload into ReSort AI
  demo_media/previews/*.jpg         same images with model boxes drawn (for reference)
  demo_media/demo_garbage.mp4       short video made from the best images
  demo_media/contact_sheet.jpg      overview of selected demo images
  demo_media/README.md              expected classes / counts and demo order

Example:
  python scripts/build_demo_media.py \
    --model models/waste_classification_yolo26n.pt \
    --data dataset/garbage6/data.yaml --splits val test --limit 12
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np
import yaml
from ultralytics import YOLO

BASE = Path(__file__).resolve().parent.parent


def iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    ua = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1) + max(0.0, bx2 - bx1) * max(0.0, by2 - by1) - inter
    return inter / ua if ua > 0 else 0.0


def load_ground_truth(label_path: Path, w: int, h: int):
    gts = []
    if not label_path.exists():
        return gts
    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        c = int(float(parts[0]))
        cx, cy, bw, bh = map(float, parts[1:5])
        gts.append((c, ((cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h)))
    return gts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(BASE / "models" / "waste_classification_yolo26n.pt"))
    ap.add_argument("--data", default=str(BASE / "dataset" / "garbage6" / "data.yaml"))
    ap.add_argument("--splits", nargs="+", default=["val", "test"])
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", default=str(BASE / "demo_media"))
    ap.add_argument("--scan-max", type=int, default=0, help="Max images per split to scan (0 = all)")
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

    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True)
    (out / "previews").mkdir(parents=True)

    data = yaml.safe_load(data_path.read_text(encoding="utf-8"))
    names = {int(k): v for k, v in data["names"].items()}
    model = YOLO(str(model_path))

    candidates = []
    for split in args.splits:
        split_rel = data.get(split)
        if not split_rel:
            continue
        img_dir = (data_path.parent / split_rel).resolve()
        lbl_dir = (data_path.parent / str(split_rel).replace("images", "labels")).resolve()
        img_files = sorted([p for p in img_dir.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"}])
        if args.scan_max:
            img_files = img_files[:args.scan_max]
        print(f"[scan] {split}: {len(img_files)} images")
        for idx, img_path in enumerate(img_files, 1):
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            h, w = img.shape[:2]
            # Same inference call as app.detect_objects (keep default iou=0.7).
            res = model.predict(img, conf=args.conf, imgsz=args.imgsz, device=args.device,
                                verbose=False)[0]
            if res.boxes is None or len(res.boxes) == 0:
                continue
            boxes = res.boxes
            pred = []
            for xy, cf, cl in zip(boxes.xyxy.cpu().numpy(), boxes.conf.cpu().numpy(), boxes.cls.cpu().numpy()):
                pred.append((int(cl), float(cf), tuple(float(v) for v in xy)))
            gts = load_ground_truth(lbl_dir / f"{img_path.stem}.txt", w, h)
            if not gts:
                continue
            # greedy class-aware IoU matching at 0.5
            used = set()
            tp = fp = 0
            matched_gts = set()
            confs = []
            for cl, cf, xy in sorted(pred, key=lambda x: -x[1]):
                best_i, best_iou = -1, 0.0
                for gi, (gc, gxy) in enumerate(gts):
                    if gi in used or gc != cl:
                        continue
                    v = iou(xy, gxy)
                    if v > best_iou:
                        best_iou, best_i = v, gi
                if best_i > -1 and best_iou >= 0.5:
                    used.add(best_i); matched_gts.add(best_i); tp += 1; confs.append(cf)
                else:
                    fp += 1
            fn = len(gts) - len(matched_gts)
            if tp == 0 or fp > 0:
                continue  # need clean, correct detections for a demo
            recall = tp / max(1, len(gts))
            if recall < 0.34:
                continue
            mean_conf = float(np.mean(confs))
            min_conf = float(np.min(confs))
            # require reasonably confident boxes and prefer full recall + more objects
            if min_conf < 0.35:
                continue
            class_counts = {}
            for cl, cf, xy in pred:
                nm = str(names.get(cl, cl))
                class_counts[nm] = class_counts.get(nm, 0) + 1
            signature = tuple(sorted(class_counts))
            score = recall * 2.0 + mean_conf + 0.08 * min(tp, 6) + (0.25 if fn == 0 else 0.0)
            candidates.append({
                "path": img_path, "split": split, "img": img, "pred": pred, "res": res,
                "gts": gts, "tp": tp, "fp": fp, "fn": fn, "recall": recall,
                "mean_conf": mean_conf, "min_conf": min_conf,
                "classes": class_counts, "signature": signature, "score": score,
            })
            if idx % 40 == 0:
                print(f"  {split}: scanned {idx}/{len(img_files)} | candidates={len(candidates)}")

    if not candidates:
        raise SystemExit("No clean demo candidates found. Loosen --conf/--imgsz or scan more data.")

    # pick diverse candidates: at least one per class, then best unique signatures / multi-object
    candidates.sort(key=lambda c: -c["score"])
    selected = []
    seen_names = set()

    def add(c):
        if c["path"].name not in seen_names:
            selected.append(c); seen_names.add(c["path"].name)

    # 1) one clean single-class image per class (prefer single-object, high conf)
    for cls_name in names.values():
        pool = [c for c in candidates if list(c["signature"]) == [cls_name]]
        if not pool:
            pool = [c for c in candidates if cls_name in c["signature"]]
        if pool:
            add(sorted(pool, key=lambda c: (-len([p for p in c["pred"] if names.get(p[0]) == cls_name]),
                                            -c["min_conf"], -c["score"]))[0])
    # 2) multi-object images with different class combos
    multi = [c for c in candidates if len(c["signature"]) >= 2]
    sigs = set()
    for c in multi:
        if c["signature"] in sigs:
            continue
        if len(selected) >= args.limit:
            break
        add(c); sigs.add(c["signature"])
    # 3) fill with remaining best
    for c in candidates:
        if len(selected) >= args.limit:
            break
        add(c)
    selected = selected[:args.limit]

    # write files + previews + contact sheet
    lines = [
        "# Curated Demo Media (matches the trained model's 6 classes)",
        "",
        f"- Model used: `{model_path.name}` ({len(names)} classes: {', '.join(str(n) for n in names.values())})",
        f"- Prediction settings: conf={args.conf}, imgsz={args.imgsz}, device={args.device}",
        "- Source images: held-out dataset split(s) " + ", ".join(args.splits) + " (CC BY 4.0 — GARBAGE CLASSIFICATION 3, Roboflow / Hugging Face `keremberke/garbage-object-detection`).",
        "- Only images where every prediction matched a ground-truth box (same class, IoU ≥ 0.5, no false positives) were kept.",
        "",
        "## Images to upload in **Image Detection**",
        "",
        "| # | File | Split | Detected classes (count) | Avg conf | All GT matched? |",
        "|---|---|---|---|---|---|",
    ]
    tiles = []
    video_frames = []
    for i, c in enumerate(selected, 1):
        cls_tag = "-".join(f"{k}x{v}" for k, v in sorted(c["classes"].items()))
        safe = cls_tag.replace(" ", "_")[:60]
        fname = f"demo_{i:02d}_{safe}.jpg"
        orig_path = out / "images" / fname
        # Copy original bytes (no recompression) so app predictions match exactly.
        shutil.copy2(c["path"], orig_path)
        # preview using Ultralytics plot
        preview = c["res"].plot(line_width=2, font_size=10)
        cv2.imwrite(str(out / "previews" / fname.replace(".jpg", "_pred.jpg")), preview,
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
        match_txt = "Yes" if c["fn"] == 0 else "Partial (%d/%d)" % (c["tp"], len(c["gts"]))
        lines.append(
            f"| {i} | `images/{fname}` | {c['split']} | "
            + ", ".join(f"{k} ×{v}" for k, v in sorted(c["classes"].items()))
            + f" | {c['mean_conf'] * 100:.0f}% | {match_txt} |"
        )
        tile = cv2.resize(preview, (400, 300))
        cv2.putText(tile, f"{i}. {cls_tag}", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(tile, f"{i}. {cls_tag}", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 60, 40), 1, cv2.LINE_AA)
        tiles.append(tile)
        video_frames.append(c)

    # contact sheet 4 columns
    cols = 4
    rows = int(np.ceil(len(tiles) / cols))
    sheet = np.zeros((rows * 300, cols * 400, 3), dtype=np.uint8)
    for idx, tile in enumerate(tiles):
        r, col = divmod(idx, cols)
        sheet[r * 300:(r + 1) * 300, col * 400:(col + 1) * 400] = tile
    cv2.imwrite(str(out / "contact_sheet.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])

    # demo video: 3 seconds per selected image with slow zoom; 1280x720 @ 24 fps
    vw, vh, fps, sec_per_img = 1280, 720, 24, 3.0
    vid_path = out / "demo_garbage.mp4"
    writer = cv2.VideoWriter(str(vid_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (vw, vh))
    n_frames = int(fps * sec_per_img)
    for c in video_frames:
        img = c["img"]
        h, w = img.shape[:2]
        for f in range(n_frames):
            scale = 1.0 + 0.08 * (f / max(1, n_frames - 1))
            cw, ch = w / scale, h / scale
            x0 = (w - cw) / 2
            y0 = (h - ch) / 2
            crop = img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
            frame = cv2.resize(crop, (vw, vh), interpolation=cv2.INTER_LINEAR)
            writer.write(frame)
    writer.release()

    lines += [
        "",
        "## Video for **Video Detection**",
        "",
        f"- `demo_garbage.mp4` — {len(selected)} curated images, ~{len(selected) * int(sec_per_img)} s, 1280×720, 24 fps, slow zoom. Each image stays on screen ~3 s so the app (~6 analysed frames/s) detects it clearly.",
        "- File size: %.1f MB" % (vid_path.stat().st_size / 1e6),
        "",
        "## Suggested demo order",
        "",
        "1. Start with a single-object image (e.g. plastic/glass/metal) and point out box + confidence + count.",
        "2. Show a multi-object image (several boxes + material chips + total count).",
        "3. Run `demo_garbage.mp4` in Video Detection (progress + peak objects + history entry).",
        "4. Live Webcam: use real plastic bottle / can / paper / cardboard in good light.",
        "5. Detection History: show the new sessions, details and Export CSV.",
        "",
        "> If you retrain with new weights (e.g. Colab full YOLO26n), re-run this script so the selected demos are guaranteed to match the final model.",
        "",
    ]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nSelected {len(selected)} demo images.")
    for i, c in enumerate(selected, 1):
        print(f"  {i:02d}. {c['path'].name} | {c['classes']} | conf {c['mean_conf']:.2f} | GT {c['tp']}/{len(c['gts'])}")
    print(f"Saved: {out}/images ({len(selected)}), {out}/contact_sheet.jpg, {vid_path} ({vid_path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
