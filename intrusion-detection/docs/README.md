# ระบบตรวจจับการบุกรุกพื้นที่หวงห้าม (YOLO + Dashboard)

## ติดตั้ง (Windows PowerShell, แนะนำ Python 3.12)
```powershell
cd <โฟลเดอร์โปรเจกต์>            # โฟลเดอร์ที่มี app.py
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -c "import ultralytics; print(ultralytics.__version__)"
```
(ไม่ต้อง Activate venv ถ้าเรียก `.\venv\Scripts\python.exe` ตรง ๆ  ส่วน Mac/Linux ใช้ `python3 -m venv venv` และ `venv/bin/python`)

ครั้งแรกที่รันจะดาวน์โหลดโมเดล `yolov8n.pt` อัตโนมัติ ต้องมีอินเทอร์เน็ต
ใน VS Code ให้เลือก Interpreter เป็น `.\venv\Scripts\python.exe` (Ctrl+Shift+P → Python: Select Interpreter)

## รันเว็บ
```powershell
.\venv\Scripts\python.exe app.py        # เปิด http://localhost:5000
```
ขั้นตอนบนเว็บ: อัปโหลดวิดีโอ → คลิกวาดพื้นที่หวงห้าม → บันทึกและเริ่มตรวจจับ → ดูผลที่ Dashboard

## รันจาก command line (ทดสอบแกนหลัก / รันชุดวิดีโอทดสอบ)
```powershell
.\venv\Scripts\python.exe run_cli.py clip01.mp4 --polygon "100,100;500,100;500,400;100,400"
.\venv\Scripts\python.exe evaluation\evaluate.py --gt evaluation\ground_truth\ground_truth.csv --out result.csv
```
หรือแก้ค่าในไฟล์ `try_run.py` แล้วกดปุ่ม Run ใน VS Code

## เดโม (วิดีโอสังเคราะห์จากภาพนิ่ง)
```powershell
# ดาวน์โหลด https://github.com/ultralytics/assets/releases/download/v0.0.0/bus.jpg ไว้ที่ demo\bus.jpg
.\venv\Scripts\python.exe demo\make_demo_video.py demo\bus.jpg demo\demo_pan.mp4
.\venv\Scripts\python.exe run_cli.py demo\demo_pan.mp4 --polygon "180,450;420,450;420,700;180,700"
.\venv\Scripts\python.exe evaluation\evaluate.py --gt evaluation\ground_truth\demo_ground_truth.csv --tolerance 2
```
ผลที่ทดสอบได้ (YOLOv8n, CPU 1 คอร์, ประมวลผลทุก 2 เฟรม, Python 3.12 บน Linux): พบ 1 เหตุการณ์ ตรงกับเฉลย (TP=1, FP=0, FN=0), เฉลี่ย ~11 เฟรม/วินาที
ตัวอย่างภาพหลักฐาน: `docs/sample_evidence.jpg`

> เดโมนี้เป็นการเคลื่อนไหวจำลองจากภาพนิ่ง 1 ภาพ ใช้ยืนยันว่าระบบทำงานครบทุกขั้นเท่านั้น ไม่ใช่ผลประเมินประสิทธิภาพของโครงงาน
> ส่วนแจ้งเตือน LINE ถูกตัดออกชั่วคราว ผลการตรวจจับแสดงบน Dashboard เท่านั้น

---

# ฝึกโมเดลเองและเปรียบเทียบ (ส่วนวิจัยหลักของโครงงาน)

## ภาพรวมขั้นตอน
```
วิดีโอจริง ──► extract_frames ──► autolabel (ป้ายตั้งต้น) ──► ตรวจแก้ด้วยมือ (CVAT/Label Studio/Roboflow)
                                                                   │
                      split_dataset (แบ่งตามวิดีโอ) ◄──────────────┘
                              │
                        train.py (หลายโมเดล/หลายเงื่อนไข)
                              │
        compare_detection.py (ระดับโมเดล)   compare_e2e.py (ระดับระบบบุกรุก)
```

## คำสั่ง (PowerShell; แทน `python` ด้วย `.\venv\Scripts\python.exe` ถ้าไม่ได้ Activate)
```powershell
# 1) ตัดเฟรมจากวิดีโอที่ถ่ายไว้ในโฟลเดอร์ videos\ (ทุก 1 วินาที)
python training\extract_frames.py --videos videos --out dataset_raw\images --every 1.0

# 2) สร้างป้ายตั้งต้นด้วยโมเดลใหญ่ แล้วนำ dataset_raw ไปตรวจแก้ด้วยมือในเครื่องมือติดป้าย
python training\autolabel.py --images dataset_raw\images --labels dataset_raw\labels --model yolov8x.pt

# 3) แบ่ง train/val/test ตามวิดีโอ (ต้องมีอย่างน้อย 3 วิดีโอ)
python training\split_dataset.py --images dataset_raw\images --labels dataset_raw\labels --out dataset

# 4) ฝึก (แนะนำ GPU / Google Colab)
python training\train.py --data dataset\data.yaml --models yolov8n.pt yolov8s.pt yolov8m.pt --epochs 50 --device 0
python training\train.py --data dataset\data.yaml --models yolov8n.pt --scratch --epochs 50 --device 0

# 5) เปรียบเทียบระดับโมเดล (บนชุด test)
python training\compare_detection.py --data dataset\data.yaml --device 0 --weights coco_n=yolov8n.pt ft_n=runs\train\yolov8n_ft\weights\best.pt ft_s=runs\train\yolov8s_ft\weights\best.pt scratch_n=runs\train\yolov8n_scratch\weights\best.pt

# 6) เปรียบเทียบระดับระบบ (เหตุการณ์บุกรุกเทียบ Ground Truth) ต้องแก้ evaluation\zones.json ให้ตรงกับคลิปของคุณ
python evaluation\compare_e2e.py --videos-dir videos --zones evaluation\zones.json --gt evaluation\ground_truth\ground_truth.csv --weights coco_n=yolov8n.pt ft_n=runs\train\yolov8n_ft\weights\best.pt
```

## การทดลองที่แนะนำ
| รหัส | เปรียบเทียบ | ตอบคำถามว่า |
|---|---|---|
| E1 | COCO ที่ไม่ได้ฝึก vs fine-tune (ขนาดเดียวกัน) | การฝึกเพิ่มด้วยข้อมูลของเราช่วยจริงหรือไม่ |
| E2 | n / s / m ที่ fine-tune แล้ว | ความแม่นยำที่ได้เพิ่มคุ้มกับความเร็วที่เสียไปหรือไม่ |
| E3 | pretrained vs ฝึกจากศูนย์ (`--scratch`) | Transfer Learning ช่วยแค่ไหนเมื่อข้อมูลน้อย |
| E4 | ข้อมูลของเรา vs ข้อมูลของเรา + ชุดสาธารณะ (เช่น LLVIP สำหรับกลางคืน) | ข้อมูลเสริมช่วยสถานการณ์ใด |
| E5 | ทุกโมเดลข้างต้นผ่าน `compare_e2e.py` | ความแม่นยำของโมเดลสะท้อนเป็นเหตุการณ์บุกรุกที่ถูกต้องหรือไม่ |

## ข้อควรระวังเชิงวิธีการ (สำคัญต่อความน่าเชื่อถือของผล)
- **ป้ายของชุด test ต้องเป็นป้ายที่คนตรวจแล้วเท่านั้น** ป้ายจาก `autolabel.py` มาจากโมเดล COCO จึงเข้าข้างโมเดล COCO และทำให้การเปรียบเทียบเอนเอียง
- **แบ่งชุดข้อมูลตามวิดีโอเสมอ** (สคริปต์ทำให้แล้ว) เพื่อไม่ให้เฟรมใกล้เคียงกันปนอยู่ทั้งชุดฝึกและชุดทดสอบ
- วัดความเร็วทุกโมเดลบนเครื่องเดียวกัน และฝึกทุกการทดลองด้วย seed/epochs/imgsz เดียวกัน (ยกเว้นตัวแปรที่กำลังเปรียบเทียบ)
- ถ้าเป็นไปได้ ฝึกซ้ำหลาย seed แล้วรายงานค่าเฉลี่ยและส่วนเบี่ยงเบน เพราะข้อมูลน้อยทำให้ผลแกว่งได้
- สคริปต์เหล่านี้ทดสอบกับข้อมูลจิ๋ว (9 ภาพ) บน CPU เพื่อยืนยันว่ารันได้เท่านั้น ยังไม่เคยฝึกจริงกับข้อมูลของโครงงาน
