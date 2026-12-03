"""services/evidence.py — สร้างและบันทึกภาพหลักฐาน (วาดโซน กรอบคน วัน-เวลา)"""
import cv2

import config
from core.zone import draw_zone

MAX_WIDTH = 1280  # ลดขนาดภาพหลักฐานให้ไม่ใหญ่เกินไป


def mmss(sec):
    sec = int(sec or 0)
    return f"{sec // 60:02d}:{sec % 60:02d}"


def save_evidence(frame, polygon, det, video_id, t_sec, detected_at):
    """วาดหลักฐานลงภาพแล้วบันทึก คืน path แบบ relative ใต้ static/ (เช่น 'evidence/xxx.jpg')
    หมายเหตุ: cv2.putText วาดอักษรไทยไม่ได้ ข้อความบนภาพจึงใช้ภาษาอังกฤษ/ตัวเลข"""
    img = frame.copy()
    draw_zone(img, polygon)
    x1, y1, x2, y2 = (int(v) for v in det["xyxy"])
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 255), 3)
    cv2.putText(img, f"ID {det['id']}  {det['conf']:.2f}", (x1, max(y1 - 8, 18)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    h, w = img.shape[:2]
    bar = max(28, h // 22)
    cv2.rectangle(img, (0, 0), (w, bar), (0, 0, 0), -1)
    cv2.putText(img, f"INTRUSION  {detected_at:%Y-%m-%d %H:%M:%S}  video {mmss(t_sec)}",
                (10, int(bar * 0.72)), cv2.FONT_HERSHEY_SIMPLEX, bar / 45, (255, 255, 255), 2)

    if w > MAX_WIDTH:
        img = cv2.resize(img, (MAX_WIDTH, int(h * MAX_WIDTH / w)))
    name = f"event_{video_id}_{det['id']}_{detected_at:%Y%m%d%H%M%S}.jpg"
    cv2.imwrite(str(config.EVIDENCE_DIR / name), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return f"evidence/{name}"
