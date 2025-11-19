"""
Quick script to verify all dependencies are installed correctly.
Run this to check if everything is ready to use.
"""

import sys

def check_import(module_name, package_name=None):
    """Check if a module can be imported."""
    if package_name is None:
        package_name = module_name
    
    try:
        __import__(module_name)
        print(f"✓ {package_name} - OK")
        return True
    except ImportError as e:
        print(f"✗ {package_name} - MISSING")
        print(f"  Error: {e}")
        return False

def main():
    print("=" * 50)
    print("Verifying Installation")
    print("=" * 50)
    print()
    
    print("Checking Python version...")
    version = sys.version_info
    print(f"Python {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("⚠ WARNING: Python 3.8+ recommended")
    else:
        print("✓ Python version OK")
    print()
    
    print("Checking required packages...")
    print()
    
    all_ok = True
    
    # Check OpenCV
    if not check_import("cv2", "OpenCV"):
        all_ok = False
    
    # Check MediaPipe
    if not check_import("mediapipe", "MediaPipe"):
        all_ok = False
    
    # Check NumPy
    if not check_import("numpy", "NumPy"):
        all_ok = False
    
    print()
    print("=" * 50)
    
    if all_ok:
        print("✓ All dependencies are installed correctly!")
        print()
        print("You can now run the application:")
        print("  python main.py")
        print("  or")
        print("  Double-click run.bat")
        return 0
    else:
        print("✗ Some dependencies are missing")
        print()
        print("Please install missing packages:")
        print("  pip install -r requirements.txt")
        return 1

if __name__ == "__main__":
    sys.exit(main())

