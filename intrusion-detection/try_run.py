"""try_run.py — กดปุ่ม Run ใน VS Code เพื่อทดสอบ pipeline กับวิดีโอของคุณ
แก้ชื่อไฟล์วิดีโอและพิกัดโซน (หน่วยพิกเซลของวิดีโอ) ให้ตรงกับของจริง แล้ววางวิดีโอไว้ในโฟลเดอร์นี้"""
import sys

from run_cli import main

VIDEO = "clip01.mp4"
POLYGON = "100,100;500,100;500,400;100,400"   # "x1,y1;x2,y2;x3,y3;..."

sys.argv = ["run_cli.py", VIDEO, "--polygon", POLYGON]
main()
