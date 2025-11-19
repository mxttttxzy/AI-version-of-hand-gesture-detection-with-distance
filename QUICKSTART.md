# Quick Start Guide

## Step 1: Install Dependencies

Open a terminal/command prompt in this directory and run:

```bash
pip install -r requirements.txt
```

This will install:
- OpenCV (for camera and image processing)
- MediaPipe (for hand detection)
- NumPy (for calculations)

## Step 2: Test Your Camera

Before running the main application, test if your camera works:

```bash
python test_camera.py
```

You should see your camera feed. Press 'q' to quit.

**On Windows, you can also just double-click `run.bat`** - it will install dependencies and run the app automatically.

## Step 3: Run the Application

```bash
python main.py
```

## Step 4: Calibration

1. When the application starts, position your hand about **60cm (2 feet) from the camera**
2. The system will automatically calibrate based on your hand size
3. For more accuracy, you can manually recalibrate:
   - Position your hand at a known distance
   - Press **'c'** to calibrate at that distance

## Step 5: Use the System

- **Move your hand** - Watch the distance change in real-time
- **Make gestures** - Try:
  - Open hand (all fingers up)
  - Closed fist
  - Pointing (index finger)
  - Peace sign (index + middle)
  - Thumbs up
  - Thumbs down
  - OK sign (thumb + index circle)

## Controls

- **'q'** - Quit the application
- **'c'** - Manually recalibrate distance

## Troubleshooting

### Camera not working?
- Make sure no other app is using the camera
- Try changing `camera_index=0` to `camera_index=1` in `main.py`

### Gestures not recognized?
- Ensure good lighting
- Keep your hand fully visible
- Make clear, distinct gestures

### Distance inaccurate?
- Recalibrate using 'c' key at a known distance
- Ensure hand is fully visible in frame
- Good lighting helps accuracy

## Next Steps

For your IA, consider:
1. Testing accuracy at different distances
2. Measuring gesture recognition success rate
3. Documenting the calibration process
4. Exploring improvements (see README.md)

Good luck with your Computer Science IA! 🎓

