import cv2
import json
import os
import argparse
import sys
import numpy as np

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from engine.auto_slot_detector import AutoSlotDetector

def main():
    parser = argparse.ArgumentParser(description="Auto-detect parking slots from video/image.")
    parser.add_argument("--video", type=str, default="../api/parking_video.mp4", help="Path to video file")
    parser.add_argument("--output", type=str, default="../api/parking_zones.json", help="Path to save JSON")
    parser.add_argument("--preview", action="store_true", help="Show preview window")
    
    args = parser.parse_args()
    
    video_path = args.video
    if not os.path.exists(video_path):
        print(f"Error: Video file not found at {video_path}")
        # Try finding it relative to script if default
        alt_path = os.path.join(os.path.dirname(__file__), args.video)
        if os.path.exists(alt_path):
             video_path = alt_path
        else:
             return

    cap = cv2.VideoCapture(video_path)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        print("Failed to read video frame.")
        return

    print("Running auto-detection...")
    detector = AutoSlotDetector()
    slots = detector.infer_slots(frame)
    
    print(f"Detected {len(slots)} slots.")
    
    # Save to JSON
    output_path = args.output
    # Ensure dir exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(slots, f, indent=4)
    
    print(f"Saved zones to {output_path}")

    # Visualizer
    for slot in slots:
        pts = np.array(slot["points"], np.int32)
        pts = pts.reshape((-1, 1, 2))
        cv2.polylines(frame, [pts], True, (0, 255, 0), 2)
        
        # Draw ID
        x, y = slot["points"][0]
        cv2.putText(frame, slot["id"], (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    # Save visualization
    vis_path = os.path.join(os.path.dirname(output_path), "calculated_zones.jpg")
    cv2.imwrite(vis_path, frame)
    print(f"Saved visualization to {vis_path}")
    
    if args.preview:
        cv2.imshow("Detected Slots", frame)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
