import json
import os

# Coordinates for a location in Kochi (e.g., near Marine Drive/High Court)
START_LAT = 9.9790
START_LNG = 76.2760
LAT_OFFSET_PER_UNIT = 0.00005 # Approx 5 meters per unit? No, degrees. 0.00001 is approx 1m.
LNG_OFFSET_PER_UNIT = 0.00005

json_path = '../api/parking_zones.json'

def update_zones():
    if not os.path.exists(json_path):
        print(f"File not found: {json_path}")
        return

    with open(json_path, 'r') as f:
        zones = json.load(f)

    # Assume zones are lined up linearly for simplicity in this demo, or clustered.
    # We will arrange them in a grid or line based on ID.
    # IDs are "1" to "13".

    for i, zone in enumerate(zones):
        # Create a simple rectangle for each zone in Lat/Lng
        # Just offsetting them in a line for now
        offset_idx = i 
        
        # approximate width/height in degrees
        w = 0.00003
        h = 0.00006
        
        # Arrange in a row with some spacing
        base_lat = START_LAT
        base_lng = START_LNG + (offset_idx * (w + 0.00001))

        # Define 4 points for the polygon (Clockwise or Counter-Clockwise)
        geo_points = [
            [base_lat, base_lng],           # Top-Left
            [base_lat, base_lng + w],       # Top-Right
            [base_lat - h, base_lng + w],   # Bottom-Right
            [base_lat - h, base_lng]        # Bottom-Left
        ]
        
        zone['geo_points'] = geo_points

    with open(json_path, 'w') as f:
        json.dump(zones, f, indent=4)
    
    print(f"Updated {len(zones)} zones with geo_points.")

if __name__ == "__main__":
    update_zones()
