"""core/video_utils.py — ลงทะเบียนวิดีโอ: อ่านข้อมูลวิดีโอและบันทึกเฟรมแรกสำหรับวาดโซน"""
import cv2

import config
from database import models


def register_video(path, original_name):
    """อ่านวิดีโอ, เพิ่มลงฐานข้อมูล, บันทึกเฟรมแรกเป็น JPEG
    คืน video_id หรือ None ถ้าเปิดไฟล์ไม่ได้"""
    cap = cv2.VideoCapture(str(path))
    ok, frame = cap.read() if cap.isOpened() else (False, None)
    if not ok:
        cap.release()
        return None
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    h, w = frame.shape[:2]
    cap.release()

    video_id = models.add_video(original_name, path)
    frame_file = config.FRAMES_DIR / f"{video_id}.jpg"
    cv2.imwrite(str(frame_file), frame)
    models.update_video(video_id, fps=fps, width=w, height=h,
                        duration=(total / fps if fps else 0),
                        frame_path=f"frames/{video_id}.jpg")
    return video_id
