"""
Camera Diagnostic Tool
Helps diagnose camera connection issues and identify Grandstream cameras.
"""

import cv2
import sys

def get_camera_backend_name(cap):
    """Try to get camera backend name."""
    try:
        backend = cap.getBackendName()
        return backend
    except:
        return "Unknown"

def test_camera_resolutions(cap, camera_index):
    """Test what resolutions a camera can achieve."""
    resolutions_to_test = [
        (1920, 1080),  # Full HD (Grandstream GUV3100 supports this)
        (1280, 720),   # HD
        (640, 480),    # VGA
    ]
    
    max_resolution = (0, 0)
    achieved_res = None
    
    for width, height in resolutions_to_test:
        try:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            
            # Read a frame to see if resolution was accepted
            ret, frame = cap.read()
            
            # Validate frame
            if ret and frame is not None and frame.size > 0:
                if len(frame.shape) >= 2 and frame.shape[0] > 0 and frame.shape[1] > 0:
                    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    
                    # Check if we got close to requested resolution
                    if abs(actual_width - width) < 50 and abs(actual_height - height) < 50:
                        if actual_width * actual_height > max_resolution[0] * max_resolution[1]:
                            max_resolution = (actual_width, actual_height)
                            achieved_res = (actual_width, actual_height)
        except cv2.error:
            # Skip this resolution if it causes an error
            continue
        except Exception:
            # Skip this resolution if it causes any error
            continue
    
    return achieved_res if achieved_res else max_resolution

def test_camera_access():
    """Test camera access and provide diagnostics."""
    print("="*60)
    print("Camera Diagnostic Tool")
    print("="*60)
    print()
    print("Scanning for available cameras...")
    print("(Testing maximum resolutions to identify Grandstream GUV3100)")
    print()
    
    available_cameras = []
    
    for i in range(10):  # Check cameras 0-9
        print(f"Testing camera {i}...", end=" ")
        cap = cv2.VideoCapture(i)
        
        if cap.isOpened():
            try:
                # Try to read a frame at default resolution
                ret, frame = cap.read()
                
                # Validate frame
                if ret and frame is not None and frame.size > 0:
                    if len(frame.shape) >= 2 and frame.shape[0] > 0 and frame.shape[1] > 0:
                        default_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        default_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        default_fps = cap.get(cv2.CAP_PROP_FPS)
                        backend = get_camera_backend_name(cap)
                        
                        # Test maximum resolution
                        print(f"✓ WORKING", end="")
                        print(f" (Default: {default_width}x{default_height})", end="")
                        
                        # Test higher resolutions (with error handling)
                        try:
                            max_res = test_camera_resolutions(cap, i)
                            if max_res and max_res[0] > 0 and max_res[1] > 0:
                                if max_res[0] != default_width or max_res[1] != default_height:
                                    print(f" → Max: {max_res[0]}x{max_res[1]}", end="")
                                else:
                                    max_res = (default_width, default_height)
                            else:
                                max_res = (default_width, default_height)
                        except Exception as e:
                            # If resolution testing fails, use default
                            max_res = (default_width, default_height)
                        
                        backend_str = f" [{backend}]" if backend != "Unknown" else ""
                        print(backend_str)
                        
                        # Store both default and max resolution
                        available_cameras.append((i, default_width, default_height, max_res[0], max_res[1], default_fps, backend))
                    else:
                        print("✗ Invalid frame dimensions")
                else:
                    print("✗ Opens but cannot read frames")
            except cv2.error as e:
                print(f"✗ OpenCV error: {str(e)[:50]}")
            except Exception as e:
                print(f"✗ Error: {str(e)[:50]}")
            finally:
                cap.release()
        else:
            print("✗ Not available")
    
    print()
    print("="*60)
    
    if available_cameras:
        print(f"Found {len(available_cameras)} working camera(s):")
        print()
        for idx, def_w, def_h, max_w, max_h, fps, backend in available_cameras:
            if max_w > def_w or max_h > def_h:
                print(f"  Camera {idx}: Default {def_w}x{def_h} → Max {max_w}x{max_h} @ {fps} FPS [{backend}]")
            else:
                print(f"  Camera {idx}: {def_w}x{def_h} @ {fps} FPS [{backend}]")
        print()
        
        # Identify Grandstream (GUV3100 supports up to 1920x1080)
        grandstream_candidates = []
        for idx, def_w, def_h, max_w, max_h, fps, backend in available_cameras:
            # Grandstream GUV3100 should support 1920x1080 or at least 1280x720
            if max_w >= 1920 or (max_w >= 1280 and max_h >= 720):
                grandstream_candidates.append((idx, max_w, max_h))
        
        if grandstream_candidates:
            print("🎯 Grandstream GUV3100 likely detected (high resolution support):")
            for idx, max_w, max_h in grandstream_candidates:
                print(f"  → Camera {idx} (supports up to {max_w}x{max_h})")
            print()
            print("To use the Grandstream camera, run:")
            print(f"  python main.py -c {grandstream_candidates[0][0]}")
        else:
            # Find camera with highest max resolution
            best_camera = max(available_cameras, key=lambda x: x[3] * x[4])  # Sort by max_w * max_h
            print("Recommendation: Use camera_index =", best_camera[0])
            print("(Camera with highest resolution capability)")
            print()
            print("To use a specific camera, run:")
            print(f"  python main.py -c <camera_index>")
        print()
        print("TIP: You can test each camera by running:")
        print("  python test_camera.py <camera_index>")
    else:
        print("No working cameras found!")
        print()
        print("Troubleshooting steps:")
        print("1. Check if camera is physically connected")
        print("2. Check Windows Camera Privacy Settings:")
        print("   - Settings > Privacy > Camera")
        print("   - Enable 'Allow apps to access your camera'")
        print("   - Enable 'Allow desktop apps to access your camera'")
        print("3. Close other applications that might be using the camera:")
        print("   - Zoom, Teams, Skype, etc.")
        print("   - Other camera apps")
        print("4. Try unplugging and replugging the camera")
        print("5. Restart your computer")
        print("6. Update camera drivers")
        print()
        print("On Windows, you can test the camera in:")
        print("  - Camera app (Windows key, type 'Camera')")
        print("  - Device Manager (check for camera device)")
    
    print("="*60)
    return len(available_cameras) > 0

if __name__ == "__main__":
    success = test_camera_access()
    sys.exit(0 if success else 1)
