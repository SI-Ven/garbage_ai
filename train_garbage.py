"""
Fine-tune YOLO26n on a labeled garbage detection dataset.
==========================================================

Project title: Smart Garbage Classification Using YOLO26n

The app prefers models/waste_classification_yolo26n.pt and falls back to the
bundled 42-class YOLO11n weights (models/waste_classification_yolo11n.pt) when
the YOLO26n weights have not been trained/copied yet.

Dataset format (YOLO detection):
    dataset/garbage6/
      data.yaml
      images/train/*.jpg  images/val/*.jpg  images/test/*.jpg
      labels/train/*.txt  labels/val/*.txt  labels/test/*.txt

Prepare the public 6-class dataset (10,464 images, CC BY 4.0):
    python scripts/prepare_dataset.py

Run examples:
    # Fine-tune COCO-pretrained YOLO26n (recommended; use a GPU / Colab T4)
    python train_garbage.py --data dataset/garbage6/data.yaml --epochs 50 --imgsz 416 --batch 32 --device 0 --copy-best

    # CPU-only laptop: use a small subset (see README) and fewer epochs
    python train_garbage.py --data dataset/garbage6_small/data.yaml --epochs 10 --imgsz 320 --batch 16 --device cpu --copy-best

    # Fine-tune the bundled 42-class YOLO11n model instead (legacy baseline)
    python train_garbage.py --model models/waste_classification_yolo11n.pt --data dataset/data.yaml --epochs 20 --device 0

After training, --copy-best copies runs/<name>/weights/best.pt to
models/waste_classification_yolo26n.pt. Restart app.py to use it.
"""

import argparse
import shutil
from pathlib import Path

import torch
from ultralytics import YOLO

BASE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Fine-tune YOLO26n for garbage detection")
    parser.add_argument("--data", required=True, help="Path to dataset data.yaml")
    default_base = BASE / "models" / "yolo26n.pt"
    parser.add_argument("--model", default=str(default_base) if default_base.exists() else "yolo26n.pt",
                        help="Starting weights: yolo26n.pt (auto-downloads) or a local .pt file")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=416)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu",
                        help="0 for first GPU, cpu for CPU (auto-detected by default)")
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--name", default="yolo26n_garbage6")
    parser.add_argument("--patience", type=int, default=20,
                        help="Early-stopping patience in epochs (0 disables)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--freeze", type=int, default=0,
                        help="Freeze first N layers (e.g. 10 = backbone only; faster small-data fine-tune)")
    parser.add_argument("--copy-best", action="store_true",
                        help="Copy best.pt to models/waste_classification_yolo26n.pt")
    args = parser.parse_args()

    data_path = Path(args.data)
    if not data_path.is_absolute():
        data_path = (Path.cwd() / data_path).resolve()
    if not data_path.exists():
        raise SystemExit(f"data.yaml not found: {data_path}\nRun: python scripts/prepare_dataset.py")

    model_arg = args.model
    if Path(model_arg).exists():
        model_arg = str(Path(model_arg).resolve())

    print(f"Starting weights : {model_arg}")
    print(f"Dataset YAML     : {data_path}")
    print(f"Epochs           : {args.epochs} | imgsz {args.imgsz} | batch {args.batch} | device {args.device}")

    model = YOLO(model_arg)
    model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=args.workers,
        project=str(BASE / "runs"),
        name=args.name,
        exist_ok=True,
        pretrained=True,
        plots=True,
        patience=args.patience,
        seed=args.seed,
        freeze=args.freeze or None,
    )

    save_dir = Path(getattr(model.trainer, "save_dir", BASE / "runs" / args.name)).resolve()
    best = save_dir / "weights" / "best.pt"
    print("\nFine-tuning finished.")
    print(f"Run directory: {save_dir}")
    print(f"Best weights : {best}")
    if args.copy_best and best.exists():
        dst = BASE / "models" / "waste_classification_yolo26n.pt"
        shutil.copy2(best, dst)
        print(f"Copied best weights to: {dst}")
        print("Restart app.py to load the new model.")


if __name__ == "__main__":
    main()
