import cv2
import numpy as np
from sklearn.cluster import DBSCAN
from typing import List, Dict, Any, Tuple
from shapely.geometry import Polygon, box

class AutoSlotDetector:
    """
    Detects parking slots automatically using computer vision techniques.
    IMPROVED: Snaps to grid/rectangles and filters outliers.
    """
    def __init__(self):
        pass

    def detect_parking_lines(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocesses frame and detects lines using Hough Transform.
        """
        # 1. Grayscale
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame
        
        # 2. Blur to reduce noise
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # 3. Edge Detection (Canny)
        edges = cv2.Canny(blur, 50, 150, apertureSize=3)
        
        # 4. Hough Line Transform (Probabilistic)
        lines = cv2.HoughLinesP(
            edges, 
            rho=1, 
            theta=np.pi/180, 
            threshold=50, 
            minLineLength=50, 
            maxLineGap=10
        )
        
        if lines is None:
            return np.array([])
            
        return lines[:, 0, :]

    def filter_lines(self, lines: np.ndarray, angle_threshold: float = 15.0) -> Tuple[np.ndarray, np.ndarray]:
        print(f"Filtering {len(lines)} lines...")
        vertical_lines = []
        horizontal_lines = []
        
        for x1, y1, x2, y2 in lines:
            if x2 == x1: # Vertical
                vertical_lines.append([x1, y1, x2, y2])
                continue
                
            angle = np.degrees(np.arctan(abs((y2 - y1) / (x2 - x1))))
            
            # Vertical-ish
            if angle > (90 - angle_threshold): 
                vertical_lines.append([x1, y1, x2, y2])
            # Horizontal-ish
            elif angle < angle_threshold:
                horizontal_lines.append([x1, y1, x2, y2])
                
        print(f"Found {len(vertical_lines)} vertical, {len(horizontal_lines)} horizontal.")
        return np.array(vertical_lines), np.array(horizontal_lines)

    def cluster_lines(self, lines: np.ndarray, eps: float = 20, min_samples: int = 1) -> List[int]:
        if len(lines) == 0:
            return []
            
        # For vertical lines, we care about X position.
        mid_x = (lines[:, 0] + lines[:, 2]) / 2
        X = mid_x.reshape(-1, 1)
        
        clustering = DBSCAN(eps=eps, min_samples=min_samples).fit(X)
        labels = clustering.labels_
        
        centers = []
        unique_labels = set(labels)
        for label in unique_labels:
            if label == -1: continue 
            cluster_indices = np.where(labels == label)
            avg_x = np.mean(mid_x[cluster_indices])
            centers.append(int(avg_x))
            
        centers.sort()
        return centers

    def clean_slot(self, points: List[List[int]]) -> List[List[int]]:
        """
        Takes raw 4 points and snaps them to a proper rectangle (axis aligned or rotated).
        For simplicity, we force axis-aligned bounding box (AABB) if the rotation is small.
        """
        poly = Polygon(points)
        minx, miny, maxx, maxy = poly.bounds
        
        # Check alignment
        width = maxx - minx
        height = maxy - miny
        
        # Enforce minimum size logic
        if width < 30 or height < 30: return None
        
        return [[minx, miny], [maxx, miny], [maxx, maxy], [minx, maxy]]

    def infer_slots(self, frame: np.ndarray, detections: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        links = self.detect_parking_lines(frame)
        if len(links) == 0:
            print("No lines detected.")
            # Fallback for demo: Generate a grid
            h, w = frame.shape[:2]
            return self._generate_fallback_grid(w, h)
            
        verticals, horizontals = self.filter_lines(links)
        v_centers = self.cluster_lines(verticals, eps=30)
        
        if len(v_centers) < 2:
             print("Not enough vertical separators.")
             h, w = frame.shape[:2]
             return self._generate_fallback_grid(w, h)

        # Determine Top/Bottom Y
        # Strategy: Use Car Detections if available (Best), else Horizontals, else Image Bounds
        y_top = 100
        y_bottom = frame.shape[0] - 100
        
        if detections and len(detections) > 0:
            print("Using Detections to constrain Slot Height...")
            all_y1 = [d['bbox'][1] for d in detections if d['class'] in ['car', 'truck', 'bus']]
            all_y2 = [d['bbox'][3] for d in detections if d['class'] in ['car', 'truck', 'bus']]
            
            if all_y1:
                # Add padding
                y_top = max(0, int(min(all_y1)) - 20)
                y_bottom = min(frame.shape[0], int(max(all_y2)) + 20)
                print(f"Constrained Y: {y_top} to {y_bottom}")
        elif len(horizontals) > 0:
             ys = horizontals[:, 1]
             # Try to find two dominant horizontal clusters
             # cluster ys
             y_clustering = DBSCAN(eps=50, min_samples=2).fit(ys.reshape(-1, 1))
             unique_labels = set(y_clustering.labels_)
             cluster_ys = []
             for l in unique_labels:
                 if l == -1: continue
                 mean_y = np.mean(ys[y_clustering.labels_ == l])
                 cluster_ys.append(mean_y)
             cluster_ys.sort()
             
             if len(cluster_ys) >= 2:
                 # Take the two that define the largest central strip
                 y_top = int(cluster_ys[0])
                 y_bottom = int(cluster_ys[-1])
                 
        slots = []
        count = 1
        
        for i in range(len(v_centers) - 1):
            x1 = v_centers[i]
            x2 = v_centers[i+1]
            
            width = x2 - x1
            # Filter huge or tiny widths
            if 40 < width < 400:
                raw_points = [[x1, y_top], [x2, y_top], [x2, y_bottom], [x1, y_bottom]]
                clean_points = self.clean_slot(raw_points)
                
                if clean_points:
                    slots.append({
                        "id": str(count),
                        "points": clean_points,
                        "status": "free"
                    })
                    count += 1
        return slots

    def _generate_fallback_grid(self, w, h) -> List[Dict[str, Any]]:
        # Create a simple 1x5 grid in the center
        slots = []
        margin_x = 50
        margin_y = 100
        slot_w = (w - 2*margin_x) // 5
        slot_h = h - 2*margin_y
        
        for i in range(5):
            x = margin_x + i * slot_w
            slots.append({
                "id": str(i+1),
                "points": [
                     [x, margin_y],
                     [x + slot_w - 10, margin_y], 
                     [x + slot_w - 10, margin_y + slot_h],
                     [x, margin_y + slot_h]
                ],
                "status": "free"
            })
        return slots
