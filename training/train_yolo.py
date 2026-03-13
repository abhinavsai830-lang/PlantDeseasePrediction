import os
import argparse
import torch
from ultralytics import YOLO


def get_device():
    if torch.backends.mps.is_available():
        return "mps"
    elif torch.cuda.is_available():
        return "cuda"
    return "cpu"


def main():
    parser = argparse.ArgumentParser(description="Train YOLOv8n on Plant Disease Dataset")
    parser.add_argument("--data", type=str, default="../data.yaml", help="Path to data.yaml")
    parser.add_argument("--epochs", type=int, default=80, help="Number of training epochs")
    parser.add_argument("--batch", type=int, default=8, help="Batch size")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size")
    args = parser.parse_args()

    device = get_device()
    print(f"Using device: {device}")

    # Load pretrained YOLOv8n
    model = YOLO("yolov8n.pt")

    # Train
    model.train(
        data=args.data,
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        device=device,
        project="../models",
        name="yolov8n_plantdoc",
        exist_ok=True,
        optimizer="SGD",
        patience=20
    )

    # Save best weights to models folder
    best_path = "../models/yolov8n_plantdoc/weights/best.pt"
    if os.path.exists(best_path):
        os.makedirs("../models", exist_ok=True)
        os.system(f"cp {best_path} ../models/yolov8n_plantdoc.pt")
        print("Best YOLO model saved as models/yolov8n_plantdoc.pt")


if __name__ == "__main__":
    main()