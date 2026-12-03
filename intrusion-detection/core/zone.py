"""core/zone.py — ตรรกะพื้นที่หวงห้าม: จุดอ้างอิงของคน, ตรวจว่าอยู่ใน Polygon, วาดโซน"""
import cv2
import numpy as np


def foot_point(xyxy):
    """จุดกึ่งกลางขอบล่างของกรอบ (ตำแหน่งเท้า) แม่นกว่าจุดกลางกล่องสำหรับพื้นที่บนพื้น"""
    x1, _, x2, y2 = xyxy
    return (float((x1 + x2) / 2), float(y2))


def in_zone(point, polygon):
    """True ถ้าจุดอยู่ใน Polygon หรือบนขอบ"""
    poly = np.array(polygon, dtype=np.int32)
    return cv2.pointPolygonTest(poly, (float(point[0]), float(point[1])), False) >= 0


def draw_zone(img, polygon, color=(0, 0, 255), alpha=0.25):
    """วาดโซนแบบโปร่งแสงพร้อมเส้นขอบลงบนภาพ (แก้ภาพโดยตรง)"""
    pts = np.array(polygon, dtype=np.int32)
    overlay = img.copy()
    cv2.fillPoly(overlay, [pts], color)
    cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)
    cv2.polylines(img, [pts], True, color, 2)
    return img
