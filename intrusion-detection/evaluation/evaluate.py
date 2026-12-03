"""evaluation/evaluate.py — เทียบเหตุการณ์ที่ระบบตรวจพบ (SQLite) กับ Ground Truth (CSV)
คำนวณ TP / FP / FN, Precision, Recall, F1 และเวลาหน่วงการตรวจจับ

ตัวอย่าง:
  python evaluation/evaluate.py --gt evaluation/ground_truth/ground_truth.csv --tolerance 2
รูปแบบ CSV: video,event_id,start_sec,end_sec,zone,note   (ชื่อ video ต้องตรงกับชื่อไฟล์ที่อัปโหลด)
"""
import argparse
import csv
import sqlite3
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_ground_truth(path):
    gt = defaultdict(list)
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            gt[r["video"].strip()].append(
                {"id": r["event_id"], "start": float(r["start_sec"]), "end": float(r["end_sec"])})
    return gt


def load_events(db_path):
    ev = defaultdict(list)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    for r in conn.execute("""SELECT v.filename, e.event_time, e.entered_sec
                             FROM events e JOIN videos v ON v.id = e.video_id
                             ORDER BY e.event_time"""):
        ev[r["filename"]].append({"alert": r["event_time"], "entered": r["entered_sec"]})
    conn.close()
    return ev


def match(gt_list, events, tol):
    """จับคู่แบบ greedy: เหตุการณ์ของระบบ 1 รายการ จับคู่ได้กับ Ground Truth ไม่เกิน 1 รายการ
    เงื่อนไข: เวลาแจ้งเหตุอยู่ใน [start - tol, end + tol]"""
    used, pairs, fp = set(), [], 0
    for e in sorted(events, key=lambda x: x["alert"]):
        hit = next((i for i, g in enumerate(sorted(gt_list, key=lambda x: x["start"]))
                    if i not in used and g["start"] - tol <= e["alert"] <= g["end"] + tol), None)
        if hit is None:
            fp += 1
        else:
            used.add(hit)
            pairs.append((sorted(gt_list, key=lambda x: x["start"])[hit], e))
    return pairs, fp, len(gt_list) - len(used)


def safe_div(a, b):
    return a / b if b else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--gt", required=True)
    ap.add_argument("--db", default=str(ROOT / "database" / "intrusion.db"))
    ap.add_argument("--tolerance", type=float, default=2.0, help="เวลาเผื่อ (วินาที) ในการจับคู่")
    ap.add_argument("--out", help="บันทึกผลรายวิดีโอเป็น CSV")
    args = ap.parse_args()

    gt, events = load_ground_truth(args.gt), load_events(args.db)
    rows, delays, entry_err = [], [], []
    TP = FP = FN = 0
    for video in sorted(set(gt) | set(events)):
        pairs, fp, fn = match(gt.get(video, []), events.get(video, []), args.tolerance)
        tp = len(pairs)
        TP, FP, FN = TP + tp, FP + fp, FN + fn
        delays += [e["alert"] - g["start"] for g, e in pairs]
        entry_err += [e["entered"] - g["start"] for g, e in pairs]
        rows.append([video, tp, fp, fn])

    p, r = safe_div(TP, TP + FP), safe_div(TP, TP + FN)
    f1 = safe_div(2 * p * r, p + r)

    print(f"{'video':30s} {'TP':>4s} {'FP':>4s} {'FN':>4s}")
    for v, tp, fp, fn in rows:
        print(f"{v:30s} {tp:4d} {fp:4d} {fn:4d}")
    print("-" * 46)
    print(f"รวม  TP={TP}  FP={FP}  FN={FN}")
    print(f"Precision={p:.3f}  Recall={r:.3f}  F1={f1:.3f}")
    if delays:
        print(f"Alert latency (แจ้งเหตุ - คนเริ่มเข้าโซน): เฉลี่ย {statistics.mean(delays):.2f}s, "
              f"มัธยฐาน {statistics.median(delays):.2f}s, สูงสุด {max(delays):.2f}s")
        print(f"Entry detection error (เวลาที่ระบบมองว่าเข้าโซน - จริง): เฉลี่ย {statistics.mean(entry_err):.2f}s")
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["video", "TP", "FP", "FN"])
            w.writerows(rows)
            w.writerow(["TOTAL", TP, FP, FN])
        print(f"บันทึกผลที่ {args.out}")


if __name__ == "__main__":
    main()
