"""demo/make_demo_video.py — สร้างวิดีโอทดสอบสังเคราะห์จากภาพนิ่ง (ใช้ตรวจว่า pipeline ทำงานครบ)

หลักการ: เลื่อนหน้าต่างมุมกล้องข้ามภาพที่มีคนหลายคน ทำให้คนดูเหมือนเดินเข้าเฟรมจากซ้ายไปขวา
หมายเหตุ: เป็นการเคลื่อนไหวจำลองจากภาพนิ่ง ใช้ทดสอบระบบเท่านั้น ไม่ใช่ข้อมูลสำหรับประเมินผลจริง

วิธีใช้:  python demo/make_demo_video.py bus.jpg demo/demo_pan.mp4
(ภาพ bus.jpg ดาวน์โหลดได้จาก https://github.com/ultralytics/assets/releases/download/v0.0.0/bus.jpg)
"""
import sys

import cv2

src, out = sys.argv[1], sys.argv[2]
img = cv2.imread(src)
H, W = img.shape[:2]
WIN_W, TOP = 560, 300                  # หน้าต่างกว้าง 560 พิกเซล ตัดส่วนบนทิ้ง
FPS, SECONDS = 15, 10
frames = FPS * SECONDS
start_x, end_x = W - WIN_W, 0          # เลื่อนจากขวาไปซ้าย (คนในภาพจึงเคลื่อนไปทางขวา)

vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (WIN_W, H - TOP))
for i in range(frames):
    x0 = round(start_x + (end_x - start_x) * i / (frames - 1))
    vw.write(img[TOP:, x0:x0 + WIN_W])
vw.release()
print(f"สร้าง {out}: {WIN_W}x{H - TOP}, {FPS} fps, {SECONDS} วินาที")
