"""training/train.py — ฝึก (fine-tune) YOLO หลายโมเดล/หลายเงื่อนไขเพื่อนำไปเปรียบเทียบ

ตัวอย่าง:
  # fine-tune จากน้ำหนัก COCO (Transfer Learning) หลายขนาด
  python training/train.py --data dataset/data.yaml --models yolov8n.pt yolov8s.pt yolov8m.pt --epochs 50 --device 0
  # ฝึกจากศูนย์ (สุ่มน้ำหนักเริ่มต้น) เพื่อเทียบว่า Transfer Learning ช่วยแค่ไหน
  python training/train.py --data dataset/data.yaml --models yolov8n.pt --scratch --epochs 50 --device 0
ผลอยู่ที่ runs/train/<ชื่อโมเดล>_ft หรือ _scratch/weights/best.pt
แนะนำให้ฝึกบน GPU (เช่น Google Colab) ถ้าฝึกบน CPU จะช้ามาก
"""
import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--models", nargs="+", default=["yolov8n.pt"])
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None, help='เช่น "0" (GPU) หรือ "cpu"')
    ap.add_argument("--scratch", action="store_true", help="ฝึกจากศูนย์ ไม่ใช้น้ำหนัก pretrained")
    ap.add_argument("--freeze", type=int, default=0, help="ตรึงกี่เลเยอร์แรก (0 = ฝึกทั้งหมด)")
    ap.add_argument("--project", default="runs/train")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tag", default="", help="ต่อท้ายชื่อการทดลอง เช่น mydata, plusllvip")
    args = ap.parse_args()

    from ultralytics import YOLO
    for model in args.models:
        stem = Path(model).stem
        name = stem + ("_scratch" if args.scratch else "_ft") + (f"_{args.tag}" if args.tag else "")
        net = YOLO(f"{stem}.yaml" if args.scratch else model)
        kw = dict(data=args.data, epochs=args.epochs, imgsz=args.imgsz, batch=args.batch,
                  project=str(Path(args.project).resolve()), name=name, seed=args.seed, workers=args.workers,
                  pretrained=not args.scratch, exist_ok=True)
        if args.device is not None:
            kw["device"] = args.device
        if args.freeze:
            kw["freeze"] = args.freeze
        print(f"\n=== เริ่มฝึก {name} ===")
        net.train(**kw)
        print(f"เสร็จ {name}: {net.trainer.best}")


if __name__ == "__main__":
    main()
