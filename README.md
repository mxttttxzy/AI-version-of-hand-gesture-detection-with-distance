# Interactive Wall - Computer Science IA Project

An interactive wall system using camera-based hand tracking, distance estimation, and gesture recognition for projection-based interactions.

## Project Overview

This project creates an interactive wall system that:
- **Displays real-time camera feed** with hand tracking visualization
- **Estimates distance** from the camera using hand size analysis
- **Recognizes hand gestures** including:
  - Open Hand
  - Closed Fist
  - Pointing
  - Peace Sign
  - Thumbs Up
  - Thumbs Down
  - OK Sign

## Features

### 1. Camera Feed Display
- Real-time video feed from your webcam
- Mirror mode for natural interaction
- Hand landmark visualization with MediaPipe

### 2. Distance Detection
- Estimates distance from camera (20-200 cm range)
- Uses hand size-based calibration
- Auto-calibration on first detection
- Manual calibration option

### 3. Hand Gesture Recognition
- Real-time gesture classification
- Multiple gesture types supported
- Visual feedback on recognized gestures

## Requirements

- Python 3.8 or higher
- Webcam/camera connected to your computer
- Windows/Mac/Linux

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Verify camera access:**
   - Make sure your camera is connected and not being used by other applications
   - On Windows, you may need to grant camera permissions

## Usage

### Basic Usage

Run the main application:
```bash
python main.py
```

### Controls

- **'q'** - Quit the application
- **'c'** - Manually recalibrate distance (when hand is detected)

### Calibration

The system uses automatic calibration:
1. When you first run the application, position your hand approximately 60cm from the camera
2. The system will automatically calibrate based on your hand size
3. For more accurate results, you can manually calibrate by:
   - Positioning your hand at a known distance (e.g., 60cm)
   - Press 'c' to calibrate at that distance

## How It Works

### Distance Estimation

The distance estimation uses the principle of similar triangles:
- When an object is closer, it appears larger in the camera
- When an object is farther, it appears smaller
- By measuring the hand width in pixels and comparing it to a reference size at a known distance, we can estimate the current distance

**Formula:**
```
distance = reference_distance × (reference_hand_width / current_hand_width)
```

### Gesture Recognition

Gesture recognition analyzes finger positions:
- Detects which fingers are extended (up) vs. bent (down)
- Compares finger patterns to known gesture templates
- Uses thumb and finger tip positions relative to joint positions

### Hand Tracking

Uses Google's MediaPipe Hands solution:
- Real-time hand landmark detection
- 21 3D hand landmarks per hand
- Robust to lighting conditions and hand orientations

## Technical Details

### Libraries Used

- **OpenCV (cv2)**: Camera capture, image processing, and display
- **MediaPipe**: Hand detection and landmark tracking
- **NumPy**: Numerical computations

### System Architecture

```
┌─────────────────┐
│   Camera Feed   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  MediaPipe      │
│  Hand Detection │
└────────┬────────┘
         │
         ├──► Hand Landmarks
         │
         ▼
┌─────────────────┐
│  Processing     │
│  - Distance     │
│  - Gesture      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Display        │
│  - Annotations  │
│  - Overlay      │
└─────────────────┘
```

## Customization

### Adding New Gestures

To add new gestures, modify the `recognize_gesture()` method in `main.py`:

```python
# Example: Add "Rock" gesture (pinky and thumb up)
if fingers_up == [1, 0, 0, 0, 1]:
    return 8  # New gesture ID
```

Then add the gesture name to `gesture_names` dictionary.

### Adjusting Camera Settings

Modify camera properties in `initialize_camera()`:
```python
self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)  # Higher resolution
self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
```

### Changing Detection Sensitivity

Adjust MediaPipe parameters in `__init__()`:
```python
self.hands = self.mp_hands.Hands(
    min_detection_confidence=0.8,  # Higher = more strict
    min_tracking_confidence=0.6
)
```

## Troubleshooting

### Camera Not Working
- Check if camera is connected
- Ensure no other application is using the camera
- Try changing `camera_index` in `main.py` (0, 1, 2, etc.)

### Poor Distance Accuracy
- Ensure good lighting conditions
- Keep hand fully visible in frame
- Recalibrate at a known distance using 'c' key
- Make sure hand is at a reasonable distance (30-150cm works best)

### Gestures Not Recognized
- Ensure hand is fully visible
- Try different lighting conditions
- Make gestures clearly and hold them steady
- Check that fingers are clearly separated

### Low FPS
- Reduce camera resolution
- Close other applications using the camera
- Lower MediaPipe detection confidence thresholds

## Future Enhancements

Potential improvements for your IA:
1. **Multiple Hand Tracking**: Track both hands simultaneously
2. **3D Hand Pose**: Use MediaPipe's 3D coordinates for more accurate distance
3. **Machine Learning Gestures**: Train custom gesture classifier
4. **Projection Integration**: Connect to projector for interactive wall display
5. **Gesture History**: Track gesture sequences for complex interactions
6. **Distance Visualization**: Visual depth map overlay
7. **Calibration Wizard**: Guided calibration process

## IA Documentation Suggestions

For your Computer Science IA, consider documenting:
1. **Problem Statement**: Why interactive walls are useful
2. **Design**: System architecture and algorithm choices
3. **Implementation**: Code structure and key functions
4. **Testing**: Accuracy of distance estimation and gesture recognition
5. **Evaluation**: Performance metrics (FPS, accuracy, range)
6. **Limitations**: Current constraints and future work

## License

This project is created for educational purposes (Computer Science IA).

## References

- [MediaPipe Hands Documentation](https://google.github.io/mediapipe/solutions/hands)
- [OpenCV Documentation](https://docs.opencv.org/)
- [Computer Vision Principles](https://en.wikipedia.org/wiki/Computer_vision)

## Support

If you encounter issues or have questions about the implementation, refer to:
- MediaPipe documentation for hand tracking details
- OpenCV tutorials for camera and image processing
- Computer vision textbooks for distance estimation theory