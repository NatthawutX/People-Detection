"""core/detector.py — ตรวจจับคนด้วย YOLO และติดตามด้วย ByteTrack"""


class PersonDetector:
    PERSON_CLASS = 0  # คลาส person ของ COCO

    def __init__(self, model_path="yolov8n.pt", conf=0.5, imgsz=640):
        from ultralytics import YOLO   # import ที่นี่ เพื่อให้ส่วนอื่นของระบบรันได้แม้ยังไม่ติดตั้ง
        self.model = YOLO(model_path)
        self.conf = conf
        self.imgsz = imgsz

    def track(self, frame):
        """คืน list ของ {'id', 'xyxy', 'conf'} เฉพาะคนที่ tracker กำหนด ID แล้ว"""
        res = self.model.track(frame, classes=[self.PERSON_CLASS], conf=self.conf,
                               imgsz=self.imgsz, persist=True,
                               tracker="bytetrack.yaml", verbose=False)[0]
        boxes = res.boxes
        if boxes is None or boxes.id is None:
            return []
        xyxy = boxes.xyxy.cpu().numpy()
        ids = boxes.id.int().cpu().tolist()
        confs = boxes.conf.cpu().numpy()
        return [{"id": i, "xyxy": b.tolist(), "conf": float(c)}
                for i, b, c in zip(ids, xyxy, confs)]
