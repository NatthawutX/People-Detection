"""training/compare_detection.py — เปรียบเทียบโมเดลตรวจจับบนชุด test (ระดับโมเดล)
ตัวชี้วัด: Precision, Recall, mAP@0.5, mAP@0.5:0.95, ความเร็ว (ms/ภาพ), จำนวนพารามิเตอร์

ตัวอย่าง:
  python training/compare_detection.py --data dataset/data.yaml --device 0 --weights \
      coco_n=yolov8n.pt ft_n=runs/train/yolov8n_ft/weights/best.pt scratch_n=runs/train/yolov8n_scratch/weights/best.pt
รูปแบบ --weights คือ ชื่อเรียก=path ผลบันทึกเป็น CSV
หมายเหตุ: ต้องวัดความเร็วทุกโมเดลบนเครื่องเดียวกัน และโมเดล COCO ที่ไม่ได้ฝึกจะถูกประเมินเฉพาะคลาส person
"""
import argparse
import csv


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--weights", nargs="+", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default=None)
    ap.add_argument("--out", default="detection_results.csv")
    args = ap.parse_args()

    from ultralytics import YOLO
    rows = []
    for spec in args.weights:
        label, path = spec.split("=", 1)
        model = YOLO(path)
        kw = dict(data=args.data, split=args.split, imgsz=args.imgsz, classes=[0],
                  conf=0.001, iou=0.6, plots=False, verbose=False, workers=0)
        if args.device is not None:
            kw["device"] = args.device
        r = model.val(**kw)
        params = sum(p.numel() for p in model.model.parameters()) / 1e6
        rows.append({"model": label, "precision": round(float(r.box.mp), 4), "recall": round(float(r.box.mr), 4),
                     "mAP50": round(float(r.box.map50), 4), "mAP50_95": round(float(r.box.map), 4),
                     "infer_ms": round(float(r.speed["inference"]), 1), "params_M": round(params, 2)})

    cols = list(rows[0])
    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print("\n| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
    for row in rows:
        print("| " + " | ".join(str(row[c]) for c in cols) + " |")
    print(f"\nบันทึกที่ {args.out}")


if __name__ == "__main__":
    main()
