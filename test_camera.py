"""
Simple camera test script to verify camera access before running main application.
Run this first to ensure your camera is working properly.
"""

import cv2
import sys

def test_camera(camera_index=0):
    """Test if camera can be accessed."""
    print(f"Testing camera {camera_index}...")
    
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"ERROR: Could not open camera {camera_index}")
        print("\nTroubleshooting:")
        print("1. Check if camera is connected")
        print("2. Make sure no other application is using the camera")
        print("3. Try a different camera_index (0, 1, 2, etc.)")
        return False
    
    print("Camera opened successfully!")
    print("\nCamera properties:")
    width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"  Resolution: {int(width)}x{int(height)}")
    print(f"  FPS: {fps}")
    
    print("\nPress 'q' to quit, or wait 5 seconds for auto-close")
    print("If you see your camera feed, everything is working!")
    
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            print("ERROR: Could not read frame")
            break
        
        frame_count += 1
        cv2.imshow('Camera Test - Press Q to quit', frame)
        
        # Auto-close after 5 seconds or on 'q' key
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or frame_count > 150:  # ~5 seconds at 30fps
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print(f"\nTest completed! Processed {frame_count} frames.")
    print("If you saw your camera feed, you can now run main.py")
    return True

if __name__ == "__main__":
    camera_index = 0
    if len(sys.argv) > 1:
        try:
            camera_index = int(sys.argv[1])
        except ValueError:
            print("Invalid camera index. Using default (0)")
    
    test_camera(camera_index)

