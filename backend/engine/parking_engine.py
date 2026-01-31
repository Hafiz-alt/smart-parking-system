import cv2
import numpy as np
import time
import json
import os
from typing import List, Dict, Any, Optional
from shapely.geometry import Polygon, box

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

from .vehicle_type import VehicleClassifier

class OccupancyFilter:
    """
    Manages temporal smoothing and HISTORY tracking for zone status.
    """
    def __init__(self, persistence_frames=3, clear_frames=5, persistence_seconds=1.5):
        self.persistence_frames = persistence_frames
        self.clear_frames = clear_frames
        self.persistence_seconds = persistence_seconds
        
        # State: { 'zone_id': { 'occupied_count': int, 'free_count': int, 'status': str, 'last_change': float, 'first_seen': float } }
        self.states = {}
        
        # History: List of closed sessions { zone_id, start_time, end_time, duration, vehicle_type }
        self.history = []

    def update(self, zone_id: str, is_instantly_occupied: bool, current_time: float, vehicle_info: Dict = None) -> Dict[str, Any]:
        if zone_id not in self.states:
            self.states[zone_id] = {
                'occupied_count': 0,
                'free_count': 0,
                'status': 'free',
                'last_change': 0,
                'first_seen': None,
                'last_seen': None,
                'duration': 0,
                'vehicle_type': 'unknown'
            }
        
        state = self.states[zone_id]
        
        if is_instantly_occupied:
            state['occupied_count'] += 1
            state['free_count'] = 0
            state['last_seen'] = current_time
            # Update best guess for vehicle type (most recent)
            if vehicle_info:
                 state['vehicle_type'] = vehicle_info.get('type', 'unknown')
        else:
            state['free_count'] += 1
            state['occupied_count'] = 0
            
        previous_status = state['status']
        
        # Transition logic
        if state['status'] == 'free':
            if state['occupied_count'] >= self.persistence_frames:
                state['status'] = 'occupied'
                state['last_change'] = current_time
                state['first_seen'] = current_time
        
        elif state['status'] == 'occupied':
            time_since_change = current_time - state['last_change']
            # Must satisfy both frame count AND time duration to prevent quick flickering
            if state['free_count'] >= self.clear_frames and time_since_change >= self.persistence_seconds:
                # SESSION CLOSED
                duration = 0
                if state['first_seen']:
                    duration = state['last_seen'] - state['first_seen']
                
                # Record History
                self.history.append({
                    "zone_id": zone_id,
                    "start_time": state['first_seen'],
                    "end_time": state['last_seen'],
                    "duration": duration,
                    "vehicle_type": state['vehicle_type']
                })
                
                state['status'] = 'free'
                state['last_change'] = current_time
                state['duration'] = 0
                state['first_seen'] = None
                state['vehicle_type'] = 'unknown'

        return state

class MotionFilter:
    """
    Filters out moving vehicles by tracking centroid movement between frames.
    Useful for snapshot mode to ignore cars driving through the lot.
    """
    def __init__(self, threshold_pixels=20.0):
        self.threshold = threshold_pixels
        self.last_centroids = [] # List of (x, y)

    def is_moving(self, bbox: List[float], current_centroids: List[Any]) -> bool:
        # Stub implementation
        pass
        return False

    def update(self, detections: List[Dict[str, Any]]):
        # Store centroids for next frame
        self.last_centroids = []
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            self.last_centroids.append((cx, cy))


class PrivacyMask:
    """
    Stub for blurring license plates and faces.
    """
    def blur(self, frame: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
        return frame


class ParkingEngine:
    def __init__(self, config_path="config.json"):
        self.load_config(config_path)
        
        # Load Model
        self.model = None
        if YOLO:
            model_path = self.config['detection']['model_path']
            print(f"Loading YOLO model: {model_path}")
            self.model = YOLO(model_path)
        
        # Filters
        self.occupancy_filter = OccupancyFilter(
            persistence_frames=self.config['occupancy']['persistence_frames'],
            clear_frames=self.config['occupancy']['clear_frames'],
            persistence_seconds=self.config['occupancy']['persistence_seconds']
        )
        self.motion_filter = MotionFilter(
            threshold_pixels=self.config['snapshot_mode']['motion_threshold_pixels']
        )
        self.privacy = PrivacyMask()
        self.classifier = VehicleClassifier()

    def load_config(self, path):
        # Defaults
        self.config = {
            "detection": {"model_path": "yolov8n.pt", "iou_threshold": 0.4, "confidence_threshold": 0.3},
            "occupancy": {"persistence_frames": 3, "clear_frames": 5, "persistence_seconds": 1.5},
            "snapshot_mode": {"motion_threshold_pixels": 20.0},
            "privacy": {"blur_plates": True}
        }
        
        try:
            if os.path.exists(path):
                with open(path, 'r') as f:
                    self.config.update(json.load(f))
            else:
                base_dir = os.path.dirname(os.path.abspath(__file__))
                alt_path = os.path.join(base_dir, "..", path)
                if os.path.exists(alt_path):
                    with open(alt_path, 'r') as f:
                        self.config.update(json.load(f))
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")

    def process_frame(self, frame: np.ndarray, zones: List[Dict[str, Any]]) -> Dict[str, Any]:
        if self.model is None:
            return {"detections": [], "zones": zones}

        # 1. Detection
        detections = []
        try:
            results = self.model(frame, verbose=False, classes=[2, 3, 5, 7], conf=self.config['detection']['confidence_threshold'])
            
            for result in results:
                for box_data in result.boxes:
                    x1, y1, x2, y2 = box_data.xyxy[0].tolist()
                    cls_id = int(box_data.cls[0])
                    conf = float(box_data.conf[0])
                    cls_name = self.model.names[cls_id]
                    
                    detections.append({
                        "bbox": [x1, y1, x2, y2],
                        "class": cls_name,
                        "score": conf
                    })
        except Exception as e:
            print(f"Inference Error: {e}")
            return {"zones": zones, "error": str(e)}

        # 2. Check Occupancy
        occupied_zones = self._check_occupancy(detections, zones)
        
        # 3. Motion Filtering
        self.motion_filter.update(detections)
        
        return {
            "detections": detections,
            "zones": occupied_zones
        }

    def _check_occupancy(self, detections: List[Dict[str, Any]], zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        current_time = time.time()
        final_zones = []
        
        car_polys = []
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            car_polys.append({
                "poly": box(x1, y1, x2, y2),
                "data": det
            })

        for zone in zones:
            zone_id = str(zone['id'])
            zone_poly = Polygon(zone['points'])
            if not zone_poly.is_valid:
                zone_poly = zone_poly.buffer(0)
            
            zone_area = zone_poly.area
            is_occupied_instant = False
            overlap_car = None
            detected_type = "unknown"

            if zone_area > 0:
                for car in car_polys:
                    if zone_poly.intersects(car['poly']):
                        inter_area = zone_poly.intersection(car['poly']).area
                        iou = inter_area / zone_area
                        if iou > self.config['detection']['iou_threshold']:
                            is_occupied_instant = True
                            overlap_car = car['data']
                            break
            
            if overlap_car:
                 detected_type = self.classifier.classify(overlap_car['bbox'], overlap_car['class'])

            # Temporal Smoothing & History
            state = self.occupancy_filter.update(
                zone_id, 
                is_occupied_instant, 
                current_time,
                vehicle_info={'type': detected_type} if is_occupied_instant else None
            )
            
            # Merge state
            z_out = zone.copy()
            z_out['status'] = state['status']
            z_out['vehicle_type'] = state['vehicle_type']
            z_out['occupancy_details'] = {
                "occupied_count": state['occupied_count'],
                "free_count": state['free_count'],
                "last_change": state['last_change'],
                "first_seen": state['first_seen'],
                "duration": state['duration']
            }
            
            final_zones.append(z_out)
            
        return final_zones

    def get_history(self) -> List[Dict[str, Any]]:
        return self.occupancy_filter.history

