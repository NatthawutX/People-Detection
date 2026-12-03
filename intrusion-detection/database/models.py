"""database/models.py — สร้างตาราง SQLite และฟังก์ชันอ่าน/เขียนข้อมูลทั้งหมด"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS videos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT, path TEXT, frame_path TEXT, upload_time TEXT,
    fps REAL, width INTEGER, height INTEGER, duration REAL,
    status TEXT DEFAULT 'uploaded', progress REAL DEFAULT 0, summary TEXT
);
CREATE TABLE IF NOT EXISTS zones(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER, name TEXT, polygon_json TEXT, created_at TEXT,
    FOREIGN KEY(video_id) REFERENCES videos(id)
);
CREATE TABLE IF NOT EXISTS events(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER, zone_id INTEGER, track_id INTEGER,
    event_time REAL,            -- วินาทีในวิดีโอที่ระบบแจ้งเหตุ
    entered_sec REAL,           -- วินาทีในวิดีโอที่คนเริ่มเข้าโซน
    detected_at TEXT,           -- วัน-เวลาจริงที่เกิดเหตุการณ์ในระบบ
    confidence REAL, image_path TEXT,
    FOREIGN KEY(video_id) REFERENCES videos(id),
    FOREIGN KEY(zone_id) REFERENCES zones(id)
);
CREATE TABLE IF NOT EXISTS settings(
    id INTEGER PRIMARY KEY CHECK(id = 1),
    conf_threshold REAL, min_dwell_seconds REAL,
    cooldown_seconds REAL, frame_stride INTEGER
);
"""

_VIDEO_FIELDS = {"fps", "width", "height", "duration", "status",
                 "progress", "summary", "frame_path"}


@contextmanager
def db():
    """เปิดการเชื่อมต่อใหม่ต่อการใช้งาน (ปลอดภัยกับ Thread)"""
    conn = sqlite3.connect(config.DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _now():
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def init_db():
    with db() as c:
        c.executescript(SCHEMA)
        if not c.execute("SELECT 1 FROM settings WHERE id=1").fetchone():
            d = config.DEFAULT_SETTINGS
            c.execute("INSERT INTO settings VALUES(1,?,?,?,?)",
                      (d["conf_threshold"], d["min_dwell_seconds"],
                       d["cooldown_seconds"], d["frame_stride"]))


# ---------- videos ----------
def add_video(filename, path):
    with db() as c:
        cur = c.execute("INSERT INTO videos(filename,path,upload_time) VALUES(?,?,?)",
                        (filename, str(path), _now()))
        return cur.lastrowid


def update_video(video_id, **fields):
    fields = {k: v for k, v in fields.items() if k in _VIDEO_FIELDS}
    if not fields:
        return
    sets = ", ".join(f"{k}=?" for k in fields)
    with db() as c:
        c.execute(f"UPDATE videos SET {sets} WHERE id=?", (*fields.values(), video_id))


def get_video(video_id):
    with db() as c:
        r = c.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
        return dict(r) if r else None


def list_videos(limit=50):
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM videos ORDER BY id DESC LIMIT ?", (limit,))]


# ---------- zones ----------
def save_zone(video_id, name, polygon):
    with db() as c:
        cur = c.execute(
            "INSERT INTO zones(video_id,name,polygon_json,created_at) VALUES(?,?,?,?)",
            (video_id, name, json.dumps(polygon), _now()))
        return cur.lastrowid


def get_zone(video_id):
    """คืนโซนล่าสุดของวิดีโอ (polygon เป็น list ของ [x, y])"""
    with db() as c:
        r = c.execute("SELECT * FROM zones WHERE video_id=? ORDER BY id DESC LIMIT 1",
                      (video_id,)).fetchone()
    if not r:
        return None
    z = dict(r)
    z["polygon"] = json.loads(z["polygon_json"])
    return z


# ---------- events ----------
def add_event(video_id, zone_id, track_id, event_time, entered_sec,
              confidence, image_path, detected_at=None):
    with db() as c:
        cur = c.execute(
            """INSERT INTO events(video_id,zone_id,track_id,event_time,entered_sec,
               detected_at,confidence,image_path) VALUES(?,?,?,?,?,?,?,?)""",
            (video_id, zone_id, track_id, event_time, entered_sec,
             detected_at or _now(), confidence, image_path))
        return cur.lastrowid


_EVENT_SELECT = """SELECT e.*, v.filename AS video_name, z.name AS zone_name
                   FROM events e
                   LEFT JOIN videos v ON v.id = e.video_id
                   LEFT JOIN zones z ON z.id = e.zone_id"""


def get_event(event_id):
    with db() as c:
        r = c.execute(_EVENT_SELECT + " WHERE e.id=?", (event_id,)).fetchone()
        return dict(r) if r else None


def list_events(video_id=None, limit=200):
    sql, args = _EVENT_SELECT, []
    if video_id:
        sql += " WHERE e.video_id=?"
        args.append(video_id)
    sql += " ORDER BY e.id DESC LIMIT ?"
    args.append(limit)
    with db() as c:
        return [dict(r) for r in c.execute(sql, args)]


def stats():
    with db() as c:
        total = c.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        flagged = c.execute("SELECT COUNT(DISTINCT video_id) FROM events").fetchone()[0]
        videos = c.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        per_video = [dict(r) for r in c.execute(
            """SELECT v.id, v.filename, COUNT(e.id) AS n FROM videos v
               LEFT JOIN events e ON e.video_id = v.id
               GROUP BY v.id ORDER BY v.id DESC LIMIT 12""")]
    return {"total": total, "flagged": flagged, "videos": videos, "per_video": per_video[::-1]}


# ---------- settings ----------
def get_settings():
    with db() as c:
        return dict(c.execute("SELECT * FROM settings WHERE id=1").fetchone())


def save_settings(conf_threshold, min_dwell_seconds, cooldown_seconds, frame_stride):
    with db() as c:
        c.execute("""UPDATE settings SET conf_threshold=?, min_dwell_seconds=?,
                     cooldown_seconds=?, frame_stride=? WHERE id=1""",
                  (conf_threshold, min_dwell_seconds, cooldown_seconds, frame_stride))
