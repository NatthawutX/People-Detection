"""config.py — ค่าตั้งต้นและเส้นทางไฟล์ทั้งโปรเจกต์"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR = BASE_DIR / "static" / "uploads"
EVIDENCE_DIR = BASE_DIR / "static" / "evidence"
FRAMES_DIR = BASE_DIR / "static" / "frames"
DB_PATH = BASE_DIR / "database" / "intrusion.db"
for _d in (UPLOAD_DIR, EVIDENCE_DIR, FRAMES_DIR, DB_PATH.parent):
    _d.mkdir(parents=True, exist_ok=True)

MODEL_PATH = os.getenv("YOLO_MODEL", "yolov8n.pt")

ALLOWED_EXT = {".mp4", ".avi", ".mov", ".mkv"}
MAX_UPLOAD_MB = 500

# ค่าเริ่มต้นของการตรวจจับ (แก้ได้ภายหลังจากหน้า Dashboard)
DEFAULT_SETTINGS = {
    "conf_threshold": 0.5,      # ความมั่นใจขั้นต่ำของ YOLO
    "min_dwell_seconds": 1.5,   # ต้องอยู่ในโซนต่อเนื่องอย่างน้อยกี่วินาทีจึงนับเป็นการบุกรุก
    "cooldown_seconds": 30,     # ห้ามแจ้งซ้ำคนเดิมภายในกี่วินาที
    "frame_stride": 2,          # ประมวลผลทุก N เฟรม (เพิ่มความเร็ว)
}
