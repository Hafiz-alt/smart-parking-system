import sys
import os
import json
import cv2
import numpy as np
from shapely.geometry import Polygon, box

# Adjust path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from engine.parking_engine import ParkingEngine

def debug_iou():
    print("=== Debugging IoU & Occupancy ===")
    
    # 1. Load Engine
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    engine = ParkingEngine(config_path=config_path)
    
    # 2. Load Image
    img_path = os.path.join(os.path.dirname(__file__), '..', 'api', 'parking.jpg')
    if not os.path.exists(img_path):
        print(f"Error: {img_path} not found.")
        return
    frame = cv2.imread(img_path)
    
    # 3. Load Zones
    zones_path = os.path.join(os.path.dirname(__file__), '..', 'api', 'parking_zones.json')
    with open(zones_path, 'r') as f:
        zones = json.load(f)
        
    print(f"Loaded {len(zones)} zones.")

    # 4. Run Detection directly
    results = engine.model(frame, verbose=False, classes=[2, 3, 5, 7], conf=0.1) # Low conf to see trash
    detections = []
    for result in results:
        for box_data in result.boxes:
            x1, y1, x2, y2 = box_data.xyxy[0].tolist()
            cls_id = int(box_data.cls[0])
            conf = float(box_data.conf[0])
            detections.append({
                "bbox": [x1, y1, x2, y2],
                "conf": conf,
                "poly": box(x1, y1, x2, y2)
            })
    
    print(f"Found {len(detections)} detections.")
    
    # 5. Check IoUs
    for zone in zones:
        zid = zone['id']
        poly = Polygon(zone['points'])
        if not poly.is_valid: poly = poly.buffer(0)
        z_area = poly.area
        
        print(f"\nZone {zid}: Area={z_area:.0f}")
        
        max_iou = 0
        best_det = None
        
        for i, car in enumerate(detections):
            if poly.intersects(car['poly']):
                inter = poly.intersection(car['poly']).area
                iou = inter / z_area
                print(f"  - Overlap with Car {i} (Conf={car['conf']:.2f}): Inter={inter:.0f}, IoU={iou:.4f}")
                if iou > max_iou:
                    max_iou = iou
                    best_det = car
        
        status = "OCCUPIED" if max_iou > 0.4 else "FREE"
        print(f"  => RESULT: {status} (Max IoU: {max_iou:.4f})")

if __name__ == "__main__":
    debug_iou()
