import sys
import os
import time
import json
import cv2
import numpy as np

# Adjust path to find engine
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from engine.parking_engine import ParkingEngine

def run_test():
    print("=== Phase 1 Test Logic ===")
    
    # Setup paths
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    engine = ParkingEngine(config_path=config_path)

    # Mock Config for faster testing (Patch the filter instance directly)
    engine.occupancy_filter.persistence_frames = 3
    engine.occupancy_filter.clear_frames = 5
    engine.occupancy_filter.persistence_seconds = 0.0
    zones = [
        {"id": "A1", "points": [[0,0], [100,0], [100,100], [0,100]]},
        {"id": "A2", "points": [[200,200], [300,200], [300,300], [200,300]]}
    ]
    
    # 1. Empty Frame
    print("\n--- Test 1: Empty Frame ---")
    frame_empty = np.zeros((500, 500, 3), dtype=np.uint8)
    res = engine.process_frame(frame_empty, zones)
    z1 = res['zones'][0]
    print(f"Zone A1 Status: {z1['status']} (Expected: free)")
    if z1['status'] != 'free':
        print("FAIL")
    else:
        print("PASS")

    # 2. Occupied Frame (Simulate Car in A1)
    print("\n--- Test 2: Occupied Frame (A1) - Initial ---")
    # Draw a white rectangle in A1
    frame_car = frame_empty.copy()
    cv2.rectangle(frame_car, (10, 10), (90, 90), (255, 255, 255), -1) # Overlap A1
    
    # NOTE: Since we don't have a real YOLO model running in this mocked test environment 
    # (or if we do, it won't detect a white box as a car), we must MOCK the detection manually 
    # if we want to test just the LOGIC. 
    # HOWEVER, the valid integration test SHOULD run the model.
    # If standard YOLO is present, it won't detect white box.
    # So we should ideally have a real image.
    
    # For logic verification without model dependency, we can inject detections manually
    # into the internal method or just verify the 'process_frame' handles empty list correctly (Test 1).
    
    # Let's trust Test 1 for basic wiring and rely on manual verifying with real images for detection.
    # OR we can manually call check_occupancy.
    
    detections = [{"bbox": [10, 10, 90, 90], "class": "car", "score": 0.9}]
    
    print("Mocking detection impact on 'occupancy logic' directly...")
    
    # Run persistence check
    # Frame 1
    stats = engine._check_occupancy(detections, zones)
    print(f"Frame 1 Status: {stats[0]['status']} (Expected: free, due to persistence 3)")
    
    time.sleep(0.1)
    
    # Frame 2
    stats = engine._check_occupancy(detections, zones)
    print(f"Frame 2 Status: {stats[0]['status']}")
    
    time.sleep(0.1)
    
    # Frame 3
    stats = engine._check_occupancy(detections, zones)
    print(f"Frame 3 Status: {stats[0]['status']} (Expected: occupied, if persistence=3)")
    
    if stats[0]['status'] == 'occupied':
        print("PASS: Persistence worked")
    else:
        print(f"FAIL: Status is {stats[0]['status']}")

    # 3. Clear (Exit)
    print("\n--- Test 3: Car Leaves ---")
    # Empty detections
    stats = engine._check_occupancy([], zones)
    print(f"Exit Frame 1: {stats[0]['status']} (Expected: occupied, due to clear frames)")
    
    for i in range(5):
        stats = engine._check_occupancy([], zones)
        
    print(f"Exit Frame 6: {stats[0]['status']} (Expected: free)")
    
    if stats[0]['status'] == 'free':
         print("PASS: Clear persistence worked")
    else:
         print("FAIL")

if __name__ == "__main__":
    run_test()
