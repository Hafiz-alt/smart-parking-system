import sys
import os

print(f"Python Executable: {sys.executable}")
print(f"User Current Working Directory: {os.getcwd()}")
print("System Path:")
for p in sys.path:
    print(f"  {p}")

try:
    import cv2
    print(f"CV2 imported successfully: {cv2.__file__}")
    print(f"CV2 version: {cv2.__version__}")
except ImportError as e:
    print(f"Failed to import cv2: {e}")

try:
    import shapely
    print(f"Shapely imported successfully: {shapely.__file__}")
except ImportError as e:
    print(f"Failed to import shapely: {e}")
