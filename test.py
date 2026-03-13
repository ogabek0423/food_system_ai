from ultralytics import YOLO

model = YOLO("runs/classify/train/weights/best.pt")

result = model("test.png")

print(result[0].names[result[0].probs.top1])