import sys
import os
import time
import json
import numpy as np

# Adjust path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from engine.parking_engine import ParkingEngine

def run_test():
    print("=== Phase 3 Test: History & Classification ===")
    
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    engine = ParkingEngine(config_path=config_path)
    
    # Patch Config/Filter for fast test
    engine.occupancy_filter.persistence_frames = 2
    engine.occupancy_filter.clear_frames = 2
    engine.occupancy_filter.persistence_seconds = 0.0
    
    zones = [{"id": "Z1", "points": [[0,0], [100,0], [100,100], [0,100]]}]
    
    # 1. Car Enters (Sedan-like Aspect Ratio)
    # 100x100 zone. Car 100x50 (AR=2.0 -> Sedan)
    print("\n[Step 1] Car Enters (Sedan)...")
    bbox = [0, 25, 100, 75] # 100w x 50h
    det_sedan = {"bbox": bbox, "class": "car", "score": 0.9}
    
    # Frame 1
    engine.process_frame(np.zeros((200,200,3)), []) # Dummy frame, manually passing detections to internal if possible?
    # Actually process_frame calls _check_occupancy with internal detections.
    # We must MOCK the model or call _check_occupancy directly.
    # Let's call _check_occupancy directly as we did in Phase 1.
    
    engine._check_occupancy([det_sedan], zones)
    time.sleep(0.01)
    engine._check_occupancy([det_sedan], zones) # Frame 2 (Occupied)
    
    z_status = engine._check_occupancy([det_sedan], zones)[0] # Frame 3
    print(f"Zone Status: {z_status['status']}")
    print(f"Vehicle Type: {z_status['vehicle_type']}")
    
    if z_status['status'] == 'occupied' and z_status['vehicle_type'] == 'sedan':
        print("PASS: Detection & Classification")
    else:
        print(f"FAIL: {z_status}")

    # 2. Car Leaves
    print("\n[Step 2] Car Leaves...")
    engine._check_occupancy([], zones)
    engine._check_occupancy([], zones) # Clear counts up
    engine._check_occupancy([], zones) # Cleared
    
    # 3. Check History
    print("\n[Step 3] Checking History...")
    hist = engine.get_history()
    print(f"History Records: {len(hist)}")
    if len(hist) > 0:
        rec = hist[0]
        print(f"Record: {rec}")
        if rec['vehicle_type'] == 'sedan' and rec['zone_id'] == 'Z1':
            print("PASS: History saved correctly.")
        else:
            print("FAIL: Incorrect history data.")
    else:
        print("FAIL: No history.")

if __name__ == "__main__":
    run_test()
