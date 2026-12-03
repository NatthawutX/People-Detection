"""run_cli.py — รัน pipeline จาก command line (ใช้ทดสอบแกนหลักและรันชุดวิดีโอทดสอบเป็นชุด)

ตัวอย่าง:
  python run_cli.py clip01.mp4 --polygon "100,100;500,100;500,400;100,400"
"""
import argparse
import shutil
import sys
import uuid
from pathlib import Path

import config
from core.processor import process_video
from core.video_utils import register_video
from database import models


def parse_polygon(text):
    return [[int(v) for v in p.split(",")] for p in text.split(";")]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--polygon", required=True, help='"x1,y1;x2,y2;x3,y3;..." พิกัดในหน่วยพิกเซลของวิดีโอ')
    ap.add_argument("--zone-name", default="zone_A")
    ap.add_argument("--model", help="น้ำหนักโมเดล เช่น runs/train/yolov8n_ft/weights/best.pt (ค่าตั้งต้นอ่านจาก config)")
    args = ap.parse_args()

    if args.model:
        config.MODEL_PATH = args.model
    models.init_db()
    src = Path(args.video)
    dest = config.UPLOAD_DIR / f"{uuid.uuid4().hex}{src.suffix.lower()}"
    shutil.copy(src, dest)
    video_id = register_video(dest, src.name)
    if video_id is None:
        raise SystemExit("เปิดไฟล์วิดีโอไม่ได้")

    models.save_zone(video_id, args.zone_name, parse_polygon(args.polygon))
    summary = process_video(video_id, dest, models.get_zone(video_id),
                            models.get_settings(),
                            progress_cb=lambda p: print(f"\r{p:5.1f}%", end="", flush=True))
    models.update_video(video_id, status="done", progress=100)
    print("\nสรุป:", summary)
    for e in models.list_events(video_id):
        print(f"  event #{e['id']} track={e['track_id']} t={e['event_time']:.1f}s -> {e['image_path']}")


if __name__ == "__main__":
    main()
