"""evaluation/compare_e2e.py — เปรียบเทียบโมเดลในระดับ "ระบบ": เหตุการณ์บุกรุกถูกต้องแค่ไหน (เทียบ Ground Truth)
ใช้ pipeline เดียวกัน (ติดตาม + โซน + dwell time) เปลี่ยนเฉพาะน้ำหนักโมเดล จึงเทียบโมเดลได้ตรงที่สุด

ตัวอย่าง:
  python evaluation/compare_e2e.py --videos-dir videos --zones evaluation/zones.json \
      --gt evaluation/ground_truth/ground_truth.csv \
      --weights coco_n=yolov8n.pt ft_n=runs/train/yolov8n_ft/weights/best.pt

zones.json: {"clip01.mp4": [[x,y],[x,y],[x,y],...], ...}  ใส่ทุกคลิปที่ต้องการทดสอบ
  (คลิปที่ไม่มีเหตุการณ์บุกรุกก็ใส่ได้ ไม่ต้องมีแถวใน Ground Truth จะนับเป็นคลิปควบคุมเพื่อวัด FP)
"""
import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from core.processor import process_video  # noqa: E402
from evaluation.evaluate import load_ground_truth, match, safe_div  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--weights", nargs="+", required=True, help="ชื่อเรียก=path/to/weights.pt")
    ap.add_argument("--videos-dir", required=True)
    ap.add_argument("--zones", required=True)
    ap.add_argument("--gt", required=True)
    ap.add_argument("--tolerance", type=float, default=2.0)
    ap.add_argument("--conf", type=float)
    ap.add_argument("--dwell", type=float)
    ap.add_argument("--cooldown", type=float)
    ap.add_argument("--stride", type=int)
    ap.add_argument("--out", default="e2e_results.csv")
    args = ap.parse_args()

    zones = json.loads(Path(args.zones).read_text(encoding="utf-8"))
    gt = load_ground_truth(args.gt)
    settings = dict(config.DEFAULT_SETTINGS)
    for key, val in (("conf_threshold", args.conf), ("min_dwell_seconds", args.dwell),
                     ("cooldown_seconds", args.cooldown), ("frame_stride", args.stride)):
        if val is not None:
            settings[key] = val

    vdir = Path(args.videos_dir)
    videos = [v for v in sorted(zones) if (vdir / v).exists()]
    for v in sorted(set(zones) - set(videos)):
        print(f"ข้าม {v}: ไม่พบไฟล์ใน {vdir}")
    if not videos:
        sys.exit("ไม่พบวิดีโอที่ระบุใน zones.json")

    rows = []
    for spec in args.weights:
        label, path = spec.split("=", 1)
        config.MODEL_PATH = path          # processor อ่านค่านี้ตอนสร้างตัวตรวจจับ
        TP = FP = FN = frames = 0
        secs, delays = 0.0, []
        for v in videos:
            s = process_video(0, vdir / v, {"id": 0, "name": "zone", "polygon": zones[v]},
                              settings, record=False)
            pairs, fp, fn = match(gt.get(v, []), s["event_list"], args.tolerance)
            TP, FP, FN = TP + len(pairs), FP + fp, FN + fn
            delays += [e["alert"] - g["start"] for g, e in pairs]
            frames += s["frames_processed"]
            secs += s["seconds"]
        p, r = safe_div(TP, TP + FP), safe_div(TP, TP + FN)
        rows.append({"model": label, "TP": TP, "FP": FP, "FN": FN,
                     "precision": round(p, 3), "recall": round(r, 3), "F1": round(safe_div(2 * p * r, p + r), 3),
                     "mean_alert_latency_s": round(statistics.mean(delays), 2) if delays else "",
                     "pipeline_fps": round(frames / secs, 2) if secs else ""})
        print(f"{label}: TP={TP} FP={FP} FN={FN}")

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
