"""app.py — Flask Web Application: อัปโหลด, วาดโซน, สั่งประมวลผล, Dashboard, รายละเอียดเหตุการณ์"""
import json
import threading
import uuid
from pathlib import Path

from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, url_for)

import config
from core.processor import process_video
from core.video_utils import register_video
from database import models
from services.evidence import mmss

app = Flask(__name__)
app.secret_key = "change-me-in-production"
app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_MB * 1024 * 1024
app.jinja_env.filters["mmss"] = mmss

models.init_db()
_job_lock = threading.Semaphore(1)   # ประมวลผลทีละวิดีโอ ที่เหลือรอคิว


# ---------- งานเบื้องหลัง ----------
def _run_job(video_id):
    with _job_lock:
        try:
            video = models.get_video(video_id)
            models.update_video(video_id, status="processing", progress=0)
            summary = process_video(
                video_id, video["path"], models.get_zone(video_id), models.get_settings(),
                progress_cb=lambda p: models.update_video(video_id, progress=p))
            models.update_video(video_id, status="done", progress=100,
                                summary=json.dumps(summary))
        except Exception as e:  # noqa: BLE001 — แสดงสาเหตุให้ผู้ใช้เห็น
            models.update_video(video_id, status="error",
                                summary=json.dumps({"error": str(e)}))


# ---------- หน้าอัปโหลด ----------
@app.get("/")
def index():
    return render_template("index.html", videos=models.list_videos())


@app.post("/upload")
def upload():
    f = request.files.get("video")
    if not f or not f.filename:
        flash("กรุณาเลือกไฟล์วิดีโอ", "error")
        return redirect(url_for("index"))
    ext = Path(f.filename).suffix.lower()
    if ext not in config.ALLOWED_EXT:
        flash(f"รองรับเฉพาะไฟล์ {', '.join(sorted(config.ALLOWED_EXT))}", "error")
        return redirect(url_for("index"))

    dest = config.UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
    f.save(dest)
    video_id = register_video(dest, f.filename)
    if video_id is None:
        dest.unlink(missing_ok=True)
        flash("เปิดไฟล์วิดีโอนี้ไม่ได้ ไฟล์อาจเสียหรือใช้โคเดกที่ไม่รองรับ", "error")
        return redirect(url_for("index"))
    return redirect(url_for("zone_editor", video_id=video_id))


# ---------- หน้ากำหนดพื้นที่หวงห้าม ----------
@app.get("/zone/<int:video_id>")
def zone_editor(video_id):
    video = models.get_video(video_id) or abort(404)
    return render_template("zone_editor.html", video=video, zone=models.get_zone(video_id))


@app.post("/zone/<int:video_id>")
def save_zone(video_id):
    models.get_video(video_id) or abort(404)
    data = request.get_json(silent=True) or {}
    try:
        polygon = [[int(round(float(x))), int(round(float(y)))] for x, y in data["polygon"]]
    except (KeyError, TypeError, ValueError):
        return jsonify(error="รูปแบบพิกัดไม่ถูกต้อง"), 400
    if len(polygon) < 3:
        return jsonify(error="ต้องมีอย่างน้อย 3 จุด"), 400
    name = (data.get("name") or "zone_A").strip()[:60]
    zone_id = models.save_zone(video_id, name, polygon)
    return jsonify(ok=True, zone_id=zone_id)


# ---------- ประมวลผล ----------
@app.post("/process/<int:video_id>")
def start_process(video_id):
    video = models.get_video(video_id) or abort(404)
    if not models.get_zone(video_id):
        return jsonify(error="ยังไม่ได้กำหนดพื้นที่หวงห้าม"), 400
    if video["status"] in ("queued", "processing"):
        return jsonify(error="วิดีโอนี้กำลังประมวลผลอยู่"), 409
    models.update_video(video_id, status="queued", progress=0, summary=None)
    threading.Thread(target=_run_job, args=(video_id,), daemon=True).start()
    return jsonify(ok=True)


@app.get("/video/<int:video_id>")
def video_status_page(video_id):
    video = models.get_video(video_id) or abort(404)
    return render_template("video.html", video=video)


@app.get("/status/<int:video_id>")
def status(video_id):
    video = models.get_video(video_id) or abort(404)
    summary = json.loads(video["summary"]) if video["summary"] else None
    return jsonify(status=video["status"], progress=round(video["progress"] or 0, 1),
                   summary=summary, events=len(models.list_events(video_id)))


# ---------- Dashboard ----------
@app.get("/dashboard")
def dashboard():
    video_id = request.args.get("video_id", type=int)
    return render_template("dashboard.html", events=models.list_events(video_id),
                           stats=models.stats(), settings=models.get_settings(),
                           video_id=video_id)


@app.post("/settings")
def update_settings():
    try:
        conf = float(request.form["conf_threshold"])
        dwell = float(request.form["min_dwell_seconds"])
        cooldown = float(request.form["cooldown_seconds"])
        stride = int(request.form["frame_stride"])
        assert 0.05 <= conf <= 0.99 and 0 <= dwell <= 60 and 0 <= cooldown <= 3600 and 1 <= stride <= 30
    except (KeyError, ValueError, AssertionError):
        flash("ค่าที่กรอกอยู่นอกช่วงที่รองรับ", "error")
        return redirect(url_for("dashboard"))
    models.save_settings(conf, dwell, cooldown, stride)
    flash("บันทึกการตั้งค่าแล้ว (มีผลกับการประมวลผลครั้งถัดไป)", "ok")
    return redirect(url_for("dashboard"))


@app.get("/event/<int:event_id>")
def event_detail(event_id):
    return render_template("event_detail.html", event=models.get_event(event_id) or abort(404))


if __name__ == "__main__":
    # ไม่ใช้ debug reloader เพราะจะรีสตาร์ตงานเบื้องหลัง
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
