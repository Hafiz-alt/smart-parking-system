import unittest
import numpy as np
import sys
import os

# Ensure backend can be imported
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from engine.detector import ParkingDetector

class TestParkingDetector(unittest.TestCase):
    def test_process_frame_stub(self):
        """
        Test that process_frame returns a list for a dummy frame.
        """
        # Use a dummy model path that ultralytics might download or fail gracefully on.
        # For a unit test without the big model, we might mock YOLO. 
        # Here we just check the interface.
        detector = ParkingDetector(model_path="yolov8n.pt") 
        
        # Create a dummy black frame (HD res)
        dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        
        # We Mock the model behavior if we don't want to load real YOLO in tests, 
        # but for this stub requirement we execute it. 
        # Note: This might try to download yolov8n.pt if not present.
        
        # If ultralytics is not installed, it returns []
        detections = detector.process_frame(dummy_frame)
        
        self.assertIsInstance(detections, list)
        print("Test passed: process_frame returned a list.")

if __name__ == '__main__':
    unittest.main()
