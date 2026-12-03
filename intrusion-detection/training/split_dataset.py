"""training/split_dataset.py — แบ่งชุดข้อมูลเป็น train/val/test "ตามวิดีโอ" และสร้าง data.yaml

ทำไมต้องแบ่งตามวิดีโอ: เฟรมจากวิดีโอเดียวกันหน้าตาเกือบเหมือนกัน ถ้าปล่อยให้ปนอยู่ทั้งชุดฝึกและชุดทดสอบ
ผลจะดีเกินจริง (data leakage)

ตัวอย่าง:
  python training/split_dataset.py --images dataset_raw/images --labels dataset_raw/labels --out dataset
"""
import argparse
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def video_of(path):
    return path.stem.split("__f")[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--images", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", default="dataset")
    ap.add_argument("--ratios", type=float, nargs=3, default=[0.6, 0.2, 0.2], metavar=("TRAIN", "VAL", "TEST"))
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    labels_dir, out = Path(args.labels), Path(args.out)
    groups, no_label = defaultdict(list), 0
    for img in sorted(p for p in Path(args.images).iterdir() if p.suffix.lower() in IMG_EXT):
        if (labels_dir / f"{img.stem}.txt").exists():
            groups[video_of(img)].append(img)
        else:
            no_label += 1   # ไม่มีไฟล์ป้าย จะถูกมองเป็นภาพพื้นหลัง จึงข้ามไว้ก่อนเพื่อไม่ให้ปนโดยไม่ตั้งใจ
    vids = sorted(groups)
    if len(vids) < 3:
        sys.exit(f"ต้องมีอย่างน้อย 3 วิดีโอ (พบ {len(vids)}) เพื่อแบ่ง train/val/test ตามวิดีโอ")
    random.Random(args.seed).shuffle(vids)

    n = len(vids)
    n_val = max(1, round(n * args.ratios[1]))
    n_test = max(1, round(n * args.ratios[2]))
    n_train = n - n_val - n_test
    if n_train < 1:
        sys.exit("วิดีโอน้อยเกินไปสำหรับสัดส่วนนี้")
    split_of = {}
    for i, v in enumerate(vids):
        split_of[v] = "train" if i < n_train else ("val" if i < n_train + n_val else "test")

    if out.exists():
        shutil.rmtree(out)
    counts = defaultdict(int)
    for v, imgs in groups.items():
        sp = split_of[v]
        (out / "images" / sp).mkdir(parents=True, exist_ok=True)
        (out / "labels" / sp).mkdir(parents=True, exist_ok=True)
        for img in imgs:
            shutil.copy2(img, out / "images" / sp / img.name)
            shutil.copy2(labels_dir / f"{img.stem}.txt", out / "labels" / sp / f"{img.stem}.txt")
            counts[sp] += 1

    (out / "data.yaml").write_text(
        f"path: {out.resolve().as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "names:\n  0: person\n", encoding="utf-8")
    print(f"วิดีโอ: train={n_train} val={n_val} test={n_test}")
    print(f"ภาพ: train={counts['train']} val={counts['val']} test={counts['test']}  (ข้ามภาพที่ไม่มีป้าย {no_label})")
    print(f"data.yaml -> {out / 'data.yaml'}")
    for sp in ("train", "val", "test"):
        print(f"  {sp}: {', '.join(sorted(v for v in groups if split_of[v] == sp))}")


if __name__ == "__main__":
    main()
