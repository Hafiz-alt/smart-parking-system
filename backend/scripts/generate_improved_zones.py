import sys
import os
import cv2
import json
import numpy as np
from ultralytics import YOLO

# Adjust path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from engine.auto_slot_detector import AutoSlotDetector

def generate():
    print("=== Generating Improved Zones (With YOLO) ===")
    
    # Paths
    IMAGE_PATH = os.path.join(os.path.dirname(__file__), '..', 'api', 'parking.jpg')
    # Save to main JSON so App picks it up
    OUTPUT_JSON = os.path.join(os.path.dirname(__file__), '..', 'api', 'parking_zones.json') 
    DEBUG_IMG = os.path.join(os.path.dirname(__file__), '..', 'api', 'debug_auto_zones.jpg')
    MODEL_PATH = "yolov8n.pt" # Standard path

    detector = AutoSlotDetector()
    
    # Load Image
    if not os.path.exists(IMAGE_PATH):
        print(f"Error: {IMAGE_PATH} not found.")
        return
        
    frame = cv2.imread(IMAGE_PATH)
    if frame is None:
        print("Error reading image.")
        return
        
    print(f"Processing image {frame.shape}...")
    
    # 1. Run YOLO to find cars (to constrain height)
    print("Running YOLO for context...")
    model = YOLO(MODEL_PATH)
    results = model(frame, verbose=False, classes=[2, 3, 5, 7], conf=0.1)
    
    detections = []
    for result in results:
        for box_data in result.boxes:
            x1, y1, x2, y2 = box_data.xyxy[0].tolist()
            cls_id = int(box_data.cls[0])
            conf = float(box_data.conf[0])
            detections.append({
                "bbox": [x1, y1, x2, y2],
                "class": model.names[cls_id],
                "score": conf
            })
    print(f"Found {len(detections)} context vehicles.")

    # 2. Infer Slots
    slots = detector.infer_slots(frame, detections)
    print(f"Detected {len(slots)} slots.")
    
    # 3. Save JSON
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(slots, f, indent=4)
    print(f"Saved to {OUTPUT_JSON}")
    
    # 4. Visualize
    vis = frame.copy()
    for slot in slots:
        pts = np.array(slot['points'], np.int32)
        pts = pts.reshape((-1, 1, 2))
        cv2.polylines(vis, [pts], True, (0, 255, 255), 2)
        
        # ID
        M = cv2.moments(pts)
        if M["m00"] != 0:
            cX = int(M["m10"] / M["m00"])
            cY = int(M["m01"] / M["m00"])
            cv2.putText(vis, slot['id'], (cX - 10, cY), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    cv2.imwrite(DEBUG_IMG, vis)
    print(f"Saved debug image to {DEBUG_IMG}")

if __name__ == "__main__":
    generate()
