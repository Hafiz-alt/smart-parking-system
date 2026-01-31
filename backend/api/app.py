import os
import threading
# Force reload for zones update
import time
import cv2
import uvicorn
import numpy as np
import json
from contextlib import asynccontextmanager
from typing import Dict, Any, List
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Adjust path to import engine if running from api folder
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from engine.parking_engine import ParkingEngine

load_dotenv()

# Global state
current_status: Dict[str, Any] = {
    "timestamp": 0,
    "detections": [],
    "status": "Initializing",
    "free_slot_count": 0
}
status_lock = threading.Lock()

parking_engine: ParkingEngine = None
VIDEO_PATH = os.path.join(os.path.dirname(__file__), "parking_video.mp4")
ZONES_PATH = os.path.join(os.path.dirname(__file__), "parking_zones.json")
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config.json")
PARKING_IMAGE_PATH = os.path.join(os.path.dirname(__file__), "parking.jpg")
DEBUG_IMAGE_PATH = os.path.join(os.path.dirname(__file__), "debug_phase1.jpg") # For checking output

ZONES = []

def load_zones():
    global ZONES
    if os.path.exists(ZONES_PATH):
        try:
            with open(ZONES_PATH, 'r') as f:
                ZONES = json.load(f)
            print(f"Loaded {len(ZONES)} parking zones.")
        except Exception as e:
            print(f"Error loading zones: {e}")
            ZONES = []
    else:
        print("Warning: parking_zones.json not found.")

def process_loop():
    """
    Unified processing thread.
    """
    global parking_engine, latest_frame_jpg
    
    print("Starting Main Processing Loop...")
    
    # Load config to check snapshot mode preference
    use_snapshot = True # Default for Phase 1
    
    # Simple Video/Cam persistence state
    cap = None
    
    while True:
        try:
            frame = None
            source_name = "Unknown"
            
            # 1. Check for Snapshot (Priority)
            if os.path.exists(PARKING_IMAGE_PATH):
               source_name = "Snapshot"
               frame = cv2.imread(PARKING_IMAGE_PATH)
               if frame is None:
                   print("Error reading snapshot. Retrying...")
                   time.sleep(1)
                   continue
               
               # Snapshot throttle (1.0s or config)
               # For responsiveness, we can poll faster but only process if file mtime changed?
               # For Phase 1 simplicity: Poll every 1s
               time.sleep(1.0)
               
            # 2. Fallback to Video (if snapshot missing)
            elif os.path.exists(VIDEO_PATH):
                source_name = "Video"
                if cap is None or not cap.isOpened():
                    cap = cv2.VideoCapture(VIDEO_PATH)
                
                ret, buf_frame = cap.read()
                if not ret:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                frame = buf_frame
                
                # Video Throttle
                time.sleep(0.05)
                
            else:
                 # 3. Fallback to Mock/Wait
                 print("No input source found (snapshot or video). Waiting...")
                 time.sleep(5)
                 continue

            if frame is None: continue

            # --- PROCESS ---
            # Resize if needed? Engine handles scaling if we implemented it, 
            # but currently Engine assumes frame matches zone coordinates.
            # We assume input images are consistent size or we might need to standardise.
            
            result = parking_engine.process_frame(frame, ZONES)
            
            # result = { "detections": [...], "zones": [...] }
            detections = result.get("detections", [])
            occupied_zones = result.get("zones", ZONES)
            
            # --- VISUALIZATION (Debug) ---
            vis_frame = frame.copy()
            
            # Draw Zones
            free_count = 0
            for zone in occupied_zones:
                pts = np.array(zone['points'], np.int32)
                pts = pts.reshape((-1, 1, 2))
                status = zone.get('status', 'free')
                
                color = (0, 255, 0) # Green
                if status == 'occupied':
                    color = (0, 0, 255) # Red
                else:
                    free_count += 1
                
                cv2.polylines(vis_frame, [pts], True, color, 2)
                
                # Fill transparent
                overlay = vis_frame.copy()
                cv2.fillPoly(overlay, [pts], color)
                cv2.addWeighted(overlay, 0.3, vis_frame, 0.7, 0, vis_frame)
                
                # Draw ID
                M = cv2.moments(pts)
                if M["m00"] != 0:
                    cX = int(M["m10"] / M["m00"])
                    cY = int(M["m01"] / M["m00"])
                    cv2.putText(vis_frame, str(zone['id']), (cX - 10, cY), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 2)
            
            # Draw Detections
            for det in detections:
                 x1, y1, x2, y2 = map(int, det['bbox'])
                 cv2.rectangle(vis_frame, (x1, y1), (x2, y2), (255, 255, 0), 2)

            # Save Debug Image
            try:
                cv2.imwrite(DEBUG_IMAGE_PATH, vis_frame)
            except:
                pass

            # Update Global State
            with status_lock:
                current_status["timestamp"] = time.time()
                current_status["detections"] = detections # JSON serializable? check
                current_status["zones"] = occupied_zones
                current_status["free_slot_count"] = free_count
                current_status["status"] = f"Running ({source_name})"
                
                # Encode for streaming
                ret, buffer = cv2.imencode('.jpg', vis_frame)
                if ret:
                    latest_frame_jpg = buffer.tobytes()
        
        except Exception as e:
            print(f"Loop error: {e}")
            time.sleep(1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global parking_engine
    print("Initializing ParkingEngine...")
    load_zones()
    parking_engine = ParkingEngine(config_path=CONFIG_PATH)
    
    # Start background thread
    t = threading.Thread(target=process_loop, daemon=True)
    t.start()
    
    yield
    # Shutdown

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

latest_frame_jpg = None

@app.get("/video_feed")
def video_feed():
    return StreamingResponse(gen_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

def gen_frames():
    global latest_frame_jpg
    while True:
        with status_lock:
            if latest_frame_jpg is None:
                continue
            frame_data = latest_frame_jpg
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_data + b'\r\n')
        time.sleep(0.05)

@app.get("/status")
def get_status():
    with status_lock:
        return current_status

@app.get("/history")
def get_history():
    if parking_engine:
        return parking_engine.get_history()
    return []

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)