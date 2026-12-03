"""training/extract_frames.py — ตัดเฟรมจากวิดีโอทุก N วินาที เพื่อนำไปติดป้ายและฝึกโมเดล

ตัวอย่าง:  python training/extract_frames.py --videos videos --out dataset_raw/images --every 1.0
ชื่อไฟล์ภาพ = <ชื่อวิดีโอ>__f<เลขเฟรม>.jpg  (ใช้จัดกลุ่มตามวิดีโอตอนแบ่งชุดข้อมูล)
"""
import argparse
from pathlib import Path

import cv2

VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--videos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--every", type=float, default=1.0, help="ตัดทุกกี่วินาที")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for video in sorted(p for p in Path(args.videos).iterdir() if p.suffix.lower() in VIDEO_EXT):
        cap = cv2.VideoCapture(str(video))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(1, int(round(fps * args.every)))
        i = n = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if i % step == 0:
                path = out / f"{video.stem}__f{i:06d}.jpg"
                cv2.imencode(".jpg", frame)[1].tofile(str(path))   # รองรับ path ที่มีอักษรไทยบน Windows
                n += 1
            i += 1
        cap.release()
        print(f"{video.name}: {n} เฟรม")
        total += n
    print(f"รวม {total} เฟรม -> {out}")


if __name__ == "__main__":
    main()
