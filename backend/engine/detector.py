import os
import numpy as np
from typing import List, Dict, Any, Optional
try:
    from ultralytics import YOLO
except ImportError:
    # Fallback to None if not installed yet, or mock for scanning
    YOLO = None

class ParkingDetector:
    """
    ParkingDetector handles object detection using YOLOv8.
    """
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize the detector with a YOLO model.
        
        Args:
            model_path: Path to the .pt model file. If None, reads from env var YOLO_MODEL_PATH.
                        Defaults to 'yolov8n.pt' if neither is provided.
        """
        self.model_path = model_path or os.getenv("YOLO_MODEL_PATH", "yolov8n.pt") # Optimized to Nano model
        self.model = None
        self._load_model()
        
        # State tracking for robustness
        # Format: { 'zone_id': { 'occupied_count': int, 'free_count': int, 'status': str, 'last_change': float } }
        self.zone_states = {}
        import time
        self.time_module = time # Store reference or just use imported

    def _load_model(self):
        """Loads the YOLO model."""
        if YOLO:
            print(f"Loading YOLO model from {self.model_path}...")
            # verbose=False to reduce noise
            self.model = YOLO(self.model_path)
        else:
            print("Warning: ultralytics not installed. Detector will not work.")

    def process_frame(self, frame: np.ndarray, zones: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Runs inference on a single frame and optionally checks against parking zones.

        Args:
            frame: BGR numpy array from OpenCV.
            zones: Optional list of dicts with 'id' and 'points' (list of [x, y]).
                   zones = [{'id': '1', 'points': [[x1,y1], [x2,y2], ...]}, ...]

        Returns:
            List of dicts: {"bbox": [x1, y1, x2, y2], "class": str, "score": float}
        """
        if self.model is None:
            return []

        # Run inference
        try:
            results = self.model(frame, verbose=False, classes=[2, 3, 5, 7]) # Filter for vehicles
            
            detections = []
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    # Extract coordinates
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    cls_id = int(box.cls[0])
                    cls_name = self.model.names[cls_id]
                    score = float(box.conf[0])

                    detections.append({
                        "bbox": [x1, y1, x2, y2],
                        "class": cls_name,
                        "score": score
                    })
            
            return detections
        except Exception as e:
            print(f"Inference Error: {e}")
            return []

    def check_occupancy(self, detections: List[Dict[str, Any]], zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Determines which zones are occupied based on detections using robust IoU/IoA logic.
        Strategy: Intersection over Area (IoA).
        If the intersection area of a car and a zone is > X% of the zone's area, it's occupied.
        
        Args:
            detections: List of detections from process_frame
            zones: List of zone definitions
            
        Returns:
            List of zones with an added 'status' field ('occupied' or 'free')
        """
        from shapely.geometry import Polygon, box
        import time
        
        current_time = time.time()
        occupied_zones = []
        
        # Constants for Robustness
        OCCUPIED_FRAME_THRESH = 2   # Faster reaction
        FREE_FRAME_THRESH = 4       # Stable release
        PERSISTENCE_SEC = 1.0       # Minimum time to stay occupied
        AMBIGUITY_THRESHOLD = 0.30  # 30% overlap required to be "in" the spot
        
        # Convert valid detections to Shapely polygons once per frame
        car_polys = []
        for det in detections:
            if det['score'] < 0.3: continue # confidence threshold
            x1, y1, x2, y2 = det['bbox']
            # Create box polygon
            car_poly = box(x1, y1, x2, y2)
            car_polys.append(car_poly)

        for zone in zones:
            zone_id = str(zone['id'])
            
            # Initialize state if needed
            if zone_id not in self.zone_states:
                self.zone_states[zone_id] = {
                    'occupied_count': 0,
                    'free_count': 0,
                    'status': 'free',
                    'last_change': 0
                }
            
            state = self.zone_states[zone_id]
            zone_poly = Polygon(zone['points'])
            if not zone_poly.is_valid:
                zone_poly = zone_poly.buffer(0) # Fix invalid topology if any
            
            zone_area = zone_poly.area
            if zone_area == 0: continue

            # 1. Geometry Check (IoA)
            instantly_occupied = False
            
            for car_poly in car_polys:
                if zone_poly.intersects(car_poly):
                    intersection = zone_poly.intersection(car_poly)
                    overlap_ratio = intersection.area / zone_area
                    
                    if overlap_ratio > AMBIGUITY_THRESHOLD:
                        instantly_occupied = True
                        break # Found a car significantly overlapping this spot
            
            # 2. Temporal Smoothing / Hysteresis
            if instantly_occupied:
                state['occupied_count'] += 1
                state['free_count'] = 0
            else:
                state['free_count'] += 1
                state['occupied_count'] = 0
            
            # 3. State Transitions
            # Transition to OCCUPIED
            if state['status'] == 'free':
                if state['occupied_count'] >= OCCUPIED_FRAME_THRESH:
                    state['status'] = 'occupied'
                    state['last_change'] = current_time
            
            # Transition to FREE
            elif state['status'] == 'occupied':
                # Must be free for N frames AND satisfy time persistence
                time_since_change = current_time - state['last_change']
                if state['free_count'] >= FREE_FRAME_THRESH and time_since_change >= PERSISTENCE_SEC:
                    state['status'] = 'free'
                    state['last_change'] = current_time
            
            # Prepare result
            zone_status = zone.copy()
            zone_status['status'] = state['status']
            
            occupied_zones.append(zone_status)
            
        return occupied_zones

    def to_json(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Helper to produce JSON-serializable results.
        Actually process_frame already returns basic python types, 
        but this method ensures it if we had complex objects.
        """
        # In this implementation, detections is already a list of dicts with primitives.
        return detections