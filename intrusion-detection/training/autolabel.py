"""training/autolabel.py — สร้างป้ายตั้งต้น (pseudo-label) ด้วยโมเดลใหญ่ เพื่อลดงานติดป้ายด้วยมือ

ตัวอย่าง:  python training/autolabel.py --images dataset_raw/images --labels dataset_raw/labels --model yolov8x.pt

คำเตือนสำคัญ: ป้ายจากโมเดลใหญ่ "ไม่ใช่เฉลยจริง" และเอนเอียงเข้าข้างโมเดล COCO
 - ต้องนำไปตรวจและแก้ด้วยมือ (CVAT / Label Studio / Roboflow นำเข้าฟอร์แมต YOLO ได้)
 - ชุด test ต้องเป็นป้ายที่คนตรวจแล้วทั้งหมด ไม่เช่นนั้นการเปรียบเทียบจะลำเอียงและไม่น่าเชื่อถือ
"""
import argparse
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--images", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--model", default="yolov8x.pt")
    ap.add_argument("--conf", type=float, default=0.3)
    args = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(args.model)
    out = Path(args.labels)
    out.mkdir(parents=True, exist_ok=True)
    images = sorted(p for p in Path(args.images).iterdir() if p.suffix.lower() in IMG_EXT)
    boxes_total = 0
    for img in images:
        r = model(str(img), classes=[0], conf=args.conf, verbose=False)[0]
        lines = [f"0 {x:.6f} {y:.6f} {w:.6f} {h:.6f}" for x, y, w, h in r.boxes.xywhn.tolist()]
        boxes_total += len(lines)
        (out / f"{img.stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    print(f"สร้างป้าย {len(images)} ภาพ ({boxes_total} กรอบ) -> {out}  (อย่าลืมตรวจแก้ด้วยมือ)")


if __name__ == "__main__":
    main()
