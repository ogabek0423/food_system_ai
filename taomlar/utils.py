from ultralytics import YOLO

model = YOLO("runs/classify/train/weights/best.pt")

def detect_food(image_path):
    results = model(image_path)
    if results and results[0].probs is not None:
        class_id = results[0].probs.top1
        class_name = results[0].names[class_id].strip().lower()
        return [class_name]
    return []