"""
Fine-tune the garbage detection model on your own labeled dataset.
==================================================================

The app works immediately with the bundled model:
    models/waste_classification_yolo11n.pt   (YOLO11n fine-tuned on 42 waste item classes)

Use this script if you want to CONTINUE TRAINING (fine-tune) with your own
labeled garbage images. Training does NOT happen automatically — you must
run epochs on a labeled dataset.

Dataset format (YOLO detection):
    dataset/
      data.yaml
      images/
        train/   *.jpg / *.png
        val/     *.jpg / *.png
      labels/
        train/   *.txt   (class x_center y_center width height, normalized 0-1)
        val/     *.txt

data.yaml:
    42 classes (see models names in app.py), e.g.
      24: Plastic bottle
      12: Glass bottle
       1: Aluminum can
       3: Cardboard

Run examples:
    # Continue fine-tuning the bundled 42-class waste model (best for this project)
    python train_garbage.py --data dataset/data.yaml --epochs 20 --batch 8 --device 0

    # Or fine-tune a YOLO26n detector from Ultralytics pretrained weights
    python train_garbage.py --data dataset/data.yaml --model yolo26n.pt --epochs 30 --device 0

    # On a CPU-only laptop (slower): use small dataset + fewer epochs
    python train_garbage.py --data dataset/data.yaml --epochs 5 --batch 4 --device cpu --imgsz 416

After training, copy the best weights to models/ and restart app.py:
    runs/detect/train/weights/best.pt  ->  models/waste_classification_yolo11n.pt
"""

import argparse
from pathlib import Path

from ultralytics import YOLO

BASE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Fine-tune garbage detection model")
    parser.add_argument("--data", required=True, help="Path to dataset data.yaml")
    parser.add_argument("--model", default=str(BASE / "models" / "waste_classification_yolo11n.pt"),
                        help="Starting weights: bundled model, or yolo26n.pt / yolo11n.pt")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="cpu", help="0 for first GPU (Colab), cpu for CPU")
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--name", default="train")
    args = parser.parse_args()

    data_path = Path(args.data)
    if not data_path.is_absolute():
        data_path = (Path.cwd() / data_path).resolve()
    if not data_path.exists():
        raise SystemExit(f"data.yaml not found: {data_path}")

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
    )
    best = BASE / "runs" / args.name / "weights" / "best.pt"
    print("\nFine-tuning finished.")
    print(f"Best weights: {best}")
    print("To use the new weights in the app, copy best.pt to:")
    print(f"  {BASE / 'models' / 'waste_classification_yolo11n.pt'}")


if __name__ == "__main__":
    main()
