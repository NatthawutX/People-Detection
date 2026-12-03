"""core/event_manager.py — ตัดสินว่าเมื่อไรนับเป็นการบุกรุก (dwell time, cooldown)"""


class EventManager:
    def __init__(self, min_dwell=1.5, cooldown=30.0, lost_grace=1.0):
        self.min_dwell = min_dwell      # วินาทีขั้นต่ำที่ต้องอยู่ในโซนต่อเนื่อง
        self.cooldown = cooldown        # วินาทีที่ห้ามแจ้งซ้ำคนเดิม
        self.lost_grace = lost_grace    # หายจากภาพไม่เกินกี่วินาทีให้ถือว่ายังอยู่ต่อเนื่อง
        self.enter_time = {}            # track_id -> วินาทีที่เข้าโซน
        self.last_alert = {}            # track_id -> วินาทีที่แจ้งล่าสุด
        self.last_seen = {}             # track_id -> วินาทีที่พบล่าสุด

    def update(self, track_id, inside, t):
        """เรียกต่อคนต่อเฟรม คืน True เมื่อควรสร้างเหตุการณ์บุกรุก"""
        self.last_seen[track_id] = t
        if not inside:
            self.enter_time.pop(track_id, None)
            return False
        self.enter_time.setdefault(track_id, t)
        dwell = t - self.enter_time[track_id]
        since_alert = t - self.last_alert.get(track_id, float("-inf"))
        if dwell >= self.min_dwell and since_alert >= self.cooldown:
            self.last_alert[track_id] = t
            return True
        return False

    def prune(self, t):
        """ลบสถานะของคนที่หายจากภาพนานเกิน lost_grace (เรียกหลังจบแต่ละเฟรมที่ประมวลผล)"""
        for tid in [k for k, s in self.last_seen.items() if t - s > self.lost_grace]:
            self.enter_time.pop(tid, None)
            del self.last_seen[tid]

    def entered_at(self, track_id):
        return self.enter_time.get(track_id)
