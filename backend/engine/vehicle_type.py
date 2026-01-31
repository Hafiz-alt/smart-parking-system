from typing import List, Tuple

class VehicleClassifier:
    """
    Classifies vehicle type based on bounding box properties and YOLO class.
    """
    def __init__(self):
        # Mappings
        self.yolo_map = {
            2: 'car',
            3: 'motorcycle',
            5: 'bus',
            7: 'truck'
        }

    def classify(self, bbox: List[float], cls_name: str) -> str:
        """
        Returns specific type: hatchback, sedan, suv, two_wheeler, auto, truck, bus.
        """
        x1, y1, x2, y2 = bbox
        width = x2 - x1
        height = y2 - y1
        if height == 0: return cls_name
        
        ratio = width / height # Aspect Ratio
        
        # 1. Two Wheeler
        if cls_name == 'motorcycle' or cls_name == 'bicycle':
            return 'two_wheeler'
            
        # 2. Heavy Vehicles
        if cls_name == 'truck': return 'truck'
        if cls_name == 'bus': return 'bus'
        
        # 3. Cars (Heuristic based on Aspect Ratio and Size)
        # Note: In a top-down view (drone/camera), perspective matters.
        # Assuming standard CCTV angle:
        # SUVs are taller/boxier (lower AR or specific size) ?? 
        # Actually in side view: Sedan is long (High AR), Hatchback is short.
        # In Front/Back view: SUV is tall (Low AR), Sedan is wide/short (High AR).
        
        # Let's assume a generic oblique view.
        if cls_name == 'car':
            # This is a rough stub.
            # If width is essentially small -> maybe Auto-rickshaw (if we had a class for it)
            # But YOLO sees Autos as 'car' or 'truck' sometimes.
            
            # Simple Stub:
            if ratio > 1.6:
                return 'sedan'
            elif ratio > 1.2:
                return 'hatchback'
            else:
                return 'suv'
                
        return cls_name
