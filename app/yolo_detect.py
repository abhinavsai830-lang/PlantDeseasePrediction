from ultralytics import YOLO
import torch
import cv2

def get_device():
    if torch.backends.mps.is_available():
        return 'mps'
    elif torch.cuda.is_available():
        return 'cuda'
    return 'cpu'


class YOLODetector:
    def __init__(self, model_path):
        self.device = get_device()
        self.model = YOLO(model_path)

    def detect(self, image_path):
        results = self.model(image_path, device=self.device)[0]
        detections = []

        for box in results.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])

            detections.append({
                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                "confidence": conf,
                "class_id": cls_id
            })

        return detections

    def crop_first(self, image_path, bbox):
        img = cv2.imread(image_path)
        x1, y1, x2, y2 = bbox
        return img[y1:y2, x1:x2]