"""core/processor.py — Pipeline หลัก: อ่านวิดีโอ → ตรวจจับ+ติดตาม → ตรวจโซน → เหตุการณ์ → หลักฐาน/DB"""
import time
from datetime import datetime

import cv2

import config
from core.event_manager import EventManager
from core.zone import foot_point, in_zone
from database import models
from services.evidence import save_evidence


def process_video(video_id, video_path, zone, settings,
                  progress_cb=None, detector=None, record=True):
    """ประมวลผลวิดีโอหนึ่งไฟล์ คืน dict สรุปผล
    zone = ผลจาก models.get_zone(); detector ส่งเข้ามาเองได้ (ใช้ทดสอบ)
    record=False: ไม่บันทึกภาพ/ฐานข้อมูล แต่คืนรายการเหตุการณ์ใน summary["event_list"] (ใช้เปรียบเทียบหลายโมเดล)"""
    polygon = zone["polygon"]
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError("เปิดไฟล์วิดีโอไม่ได้")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    if detector is None:
        from core.detector import PersonDetector
        detector = PersonDetector(config.MODEL_PATH, conf=float(settings["conf_threshold"]))
    manager = EventManager(float(settings["min_dwell_seconds"]),
                           float(settings["cooldown_seconds"]))
    stride = max(1, int(settings["frame_stride"]))

    frame_idx = processed = n_events = 0
    event_list = []
    started = time.time()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = frame_idx / fps
        if frame_idx % stride == 0:
            processed += 1
            for det in detector.track(frame):
                inside = in_zone(foot_point(det["xyxy"]), polygon)
                if manager.update(det["id"], inside, t):
                    n_events += 1
                    entered = manager.entered_at(det["id"])
                    event_list.append({"alert": round(t, 3), "track": det["id"],
                                       "entered": round(entered if entered is not None else t, 3)})
                    if record:
                        _create_event(video_id, zone, det, frame, t, entered)
            manager.prune(t)
        frame_idx += 1
        if progress_cb and total and frame_idx % 30 == 0:
            progress_cb(min(99.0, frame_idx * 100.0 / total))
    cap.release()

    elapsed = max(time.time() - started, 1e-6)
    if progress_cb:
        progress_cb(100.0)
    summary = {"events": n_events, "frames_total": frame_idx,
               "frames_processed": processed, "seconds": round(elapsed, 2),
               "avg_fps": round(processed / elapsed, 2)}
    if not record:
        summary["event_list"] = event_list
    return summary


def _create_event(video_id, zone, det, frame, t, entered_sec):
    detected_at = datetime.now()
    image_rel = save_evidence(frame, zone["polygon"], det, video_id, t, detected_at)
    models.add_event(video_id, zone["id"], det["id"], t,
                     entered_sec if entered_sec is not None else t,
                     det["conf"], image_rel,
                     detected_at.isoformat(sep=" ", timespec="seconds"))
