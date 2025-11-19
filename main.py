"""
Interactive Wall Application
Computer Science IA - Camera-based Interactive Projection System

Features:
- Real-time camera feed display
- Distance estimation from camera
- Hand gesture recognition
"""

import cv2
import numpy as np
import mediapipe as mp
from typing import Optional, Tuple, List
import math
import sys
import argparse

class InteractiveWall:
    def __init__(self, camera_index: int = 0, camera_index_2: Optional[int] = None):
        """
        Initialize the Interactive Wall system.
        
        Args:
            camera_index: Index of the first camera to use (default: 0)
            camera_index_2: Index of the second camera (optional, for dual view)
        """
        self.camera_index = camera_index
        self.camera_index_2 = camera_index_2
        self.cap = None
        self.cap2 = None
        self.dual_camera_mode = camera_index_2 is not None
        
        # Initialize MediaPipe hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Distance calibration parameters
        # These will be calibrated based on hand size at known distance
        self.reference_distance = 60.0  # cm - distance at which calibration was done
        self.reference_hand_width = 0.0  # Will be set during calibration
        self.calibrated = False
        
        # Wall/touch detection parameters
        self.wall_distance = None  # Distance to the wall (calibrated)
        self.touch_threshold = 3.0  # cm - how close to wall to consider "touched"
        self.touch_detected = False
        self.touch_history = []  # Track touch state over time for stability
        
        # Gesture recognition
        self.gesture_names = {
            0: "Unknown",
            1: "Open Hand",
            2: "Closed Fist",
            3: "Pointing",
            4: "Peace Sign",
            5: "Thumbs Up",
            6: "Thumbs Down",
            7: "OK Sign"
        }
        
        # Gesture instructions
        self.gesture_instructions = {
            1: "All 5 fingers extended",
            2: "All fingers closed into fist",
            3: "Only index finger extended",
            4: "Index and middle fingers up",
            5: "Only thumb extended up",
            6: "Thumb down, other fingers up",
            7: "Thumb and index form circle"
        }
        
    def initialize_camera(self) -> bool:
        """Initialize the camera(s) and return success status."""
        try:
            # Initialize first camera
            print(f"Attempting to open camera {self.camera_index}...")
            
            # Try different backends on Windows (DirectShow is more reliable)
            import platform
            if platform.system() == 'Windows':
                # Try DirectShow backend first (more reliable on Windows)
                try:
                    self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
                    if not self.cap.isOpened():
                        # Fall back to default backend
                        self.cap = cv2.VideoCapture(self.camera_index)
                except:
                    # Fall back to default backend
                    self.cap = cv2.VideoCapture(self.camera_index)
            else:
                self.cap = cv2.VideoCapture(self.camera_index)
            
            if not self.cap.isOpened():
                print(f"Error: Could not open camera {self.camera_index}")
                return False
            
            # Give camera time to initialize
            import time
            time.sleep(0.5)
            
            # Set camera properties BEFORE reading frames (helps avoid matrix errors)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)  # Start with lower resolution
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            time.sleep(0.2)  # Give camera time to adjust
            
            # Test if we can read a frame (with error handling and retries)
            test_success = False
            for attempt in range(3):
                try:
                    ret, test_frame = self.cap.read()
                    if ret and test_frame is not None:
                        # Validate test frame
                        try:
                            if test_frame.size > 0 and len(test_frame.shape) >= 2:
                                if test_frame.shape[0] > 0 and test_frame.shape[1] > 0:
                                    test_success = True
                                    break
                        except:
                            pass
                except cv2.error:
                    # Wait and retry
                    time.sleep(0.3)
                    continue
                except Exception:
                    # Wait and retry
                    time.sleep(0.3)
                    continue
                time.sleep(0.2)
            
            if not test_success:
                print("Error: Camera opened but cannot read valid frames after multiple attempts")
                print("This may indicate a camera driver issue or the camera is in use")
                self.cap.release()
                return False
            
            # Set camera properties for better performance (after successful test read)
            # Try higher resolution, but fall back if it fails
            try:
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                time.sleep(0.2)  # Give camera time to adjust resolution
            except:
                # If setting resolution fails, keep default
                pass
            
            try:
                self.cap.set(cv2.CAP_PROP_FPS, 30)
            except:
                pass
            
            # Get actual properties
            actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
            
            print(f"Camera {self.camera_index} initialized successfully!")
            print(f"  Resolution: {actual_width}x{actual_height}")
            print(f"  FPS: {actual_fps}")
            
            # Read a few frames to stabilize the camera (with error handling)
            print("Stabilizing camera...")
            stabilization_success = False
            for i in range(5):
                try:
                    ret, stab_frame = self.cap.read()
                    if ret and stab_frame is not None:
                        # Validate frame
                        try:
                            if stab_frame.size > 0 and len(stab_frame.shape) >= 2:
                                if stab_frame.shape[0] > 0 and stab_frame.shape[1] > 0:
                                    stabilization_success = True
                                    break
                        except:
                            pass
                except cv2.error:
                    # Skip this frame if it causes an error
                    pass
                except Exception:
                    # Skip this frame if it causes any error
                    pass
                cv2.waitKey(50)
            
            if not stabilization_success:
                print("Warning: Camera stabilization had issues, but continuing...")
            
            # Initialize second camera if dual mode
            if self.dual_camera_mode:
                print(f"\nAttempting to open camera {self.camera_index_2}...")
                
                # Try DirectShow backend on Windows
                if platform.system() == 'Windows':
                    try:
                        self.cap2 = cv2.VideoCapture(self.camera_index_2, cv2.CAP_DSHOW)
                        if not self.cap2.isOpened():
                            # Fall back to default backend
                            self.cap2 = cv2.VideoCapture(self.camera_index_2)
                    except:
                        # Fall back to default backend
                        self.cap2 = cv2.VideoCapture(self.camera_index_2)
                else:
                    self.cap2 = cv2.VideoCapture(self.camera_index_2)
                
                if not self.cap2.isOpened():
                    print(f"Warning: Could not open camera {self.camera_index_2}")
                    print("Continuing with single camera mode...")
                    self.dual_camera_mode = False
                    return True
                
                # Give second camera time to initialize
                time.sleep(0.5)
                
                # Test second camera (with error handling)
                try:
                    ret2, test_frame2 = self.cap2.read()
                    if not ret2 or test_frame2 is None:
                        print("Warning: Second camera opened but cannot read frames")
                        print("Continuing with single camera mode...")
                        self.cap2.release()
                        self.dual_camera_mode = False
                        return True
                    
                    # Validate test frame
                    if test_frame2.size == 0 or len(test_frame2.shape) < 2:
                        print("Warning: Second camera returns invalid frame structure")
                        print("Continuing with single camera mode...")
                        self.cap2.release()
                        self.dual_camera_mode = False
                        return True
                        
                    if test_frame2.shape[0] == 0 or test_frame2.shape[1] == 0:
                        print("Warning: Second camera returns frame with zero dimensions")
                        print("Continuing with single camera mode...")
                        self.cap2.release()
                        self.dual_camera_mode = False
                        return True
                except cv2.error as e:
                    print(f"Warning: Error reading from second camera: {e}")
                    print("Continuing with single camera mode...")
                    self.cap2.release()
                    self.dual_camera_mode = False
                    return True
                except Exception as e:
                    print(f"Warning: Unexpected error with second camera: {e}")
                    print("Continuing with single camera mode...")
                    self.cap2.release()
                    self.dual_camera_mode = False
                    return True
                
                # Set second camera properties (start low, then try higher)
                try:
                    self.cap2.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    self.cap2.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    time.sleep(0.2)
                except:
                    pass
                
                # Try higher resolution
                try:
                    self.cap2.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                    self.cap2.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                    time.sleep(0.2)
                except:
                    pass
                
                try:
                    self.cap2.set(cv2.CAP_PROP_FPS, 30)
                except:
                    pass
                
                actual_width2 = int(self.cap2.get(cv2.CAP_PROP_FRAME_WIDTH))
                actual_height2 = int(self.cap2.get(cv2.CAP_PROP_FRAME_HEIGHT))
                actual_fps2 = self.cap2.get(cv2.CAP_PROP_FPS)
                
                print(f"Camera {self.camera_index_2} initialized successfully!")
                print(f"  Resolution: {actual_width2}x{actual_height2}")
                print(f"  FPS: {actual_fps2}")
                
                # Stabilize second camera (with error handling)
                print("Stabilizing second camera...")
                stab2_success = False
                for i in range(5):
                    try:
                        ret2, stab_frame2 = self.cap2.read()
                        if ret2 and stab_frame2 is not None:
                            # Validate frame
                            try:
                                if stab_frame2.size > 0 and len(stab_frame2.shape) >= 2:
                                    if stab_frame2.shape[0] > 0 and stab_frame2.shape[1] > 0:
                                        stab2_success = True
                                        break
                            except:
                                pass
                    except cv2.error:
                        # Skip this frame if it causes an error
                        pass
                    except Exception:
                        # Skip this frame if it causes any error
                        pass
                    cv2.waitKey(50)
                
                if not stab2_success:
                    print("Warning: Second camera stabilization had issues, but continuing...")
                
                print("\n✓ Dual camera mode enabled!")
            
            return True
        except Exception as e:
            print(f"Error initializing camera: {e}")
            return False
    
    def calculate_hand_width(self, landmarks, image_width: int, image_height: int) -> float:
        """
        Calculate the width of the hand in pixels.
        
        Args:
            landmarks: MediaPipe hand landmarks
            image_width: Width of the image
            image_height: Height of the image
            
        Returns:
            Hand width in pixels
        """
        # Get key points for width calculation (wrist to middle finger tip)
        wrist = landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
        middle_tip = landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        
        # Convert to pixel coordinates
        wrist_x = wrist.x * image_width
        wrist_y = wrist.y * image_height
        tip_x = middle_tip.x * image_width
        tip_y = middle_tip.y * image_height
        
        # Calculate distance
        width = math.sqrt((tip_x - wrist_x)**2 + (tip_y - wrist_y)**2)
        return width
    
    def estimate_distance(self, hand_width: float) -> float:
        """
        Estimate distance from camera based on hand width.
        Uses inverse square law approximation.
        
        Args:
            hand_width: Current hand width in pixels
            
        Returns:
            Estimated distance in centimeters
        """
        if not self.calibrated or self.reference_hand_width == 0:
            return 0.0
        
        # Using similar triangles: distance is inversely proportional to size
        # distance = reference_distance * (reference_size / current_size)
        if hand_width > 0:
            distance = self.reference_distance * (self.reference_hand_width / hand_width)
            return max(20.0, min(200.0, distance))  # Clamp between 20-200 cm
        return 0.0
    
    def detect_hand_flatness(self, landmarks, image_width: int, image_height: int) -> float:
        """
        Detect how flat the hand is against a surface.
        Returns a value 0-1, where 1 is completely flat.
        
        Args:
            landmarks: MediaPipe hand landmarks
            image_width: Width of the image
            image_height: Height of the image
            
        Returns:
            Flatness score (0-1)
        """
        # Get key points on the palm
        wrist = landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
        index_mcp = landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_MCP]
        pinky_mcp = landmarks.landmark[self.mp_hands.HandLandmark.PINKY_MCP]
        middle_mcp = landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
        
        # Calculate palm area (triangle formed by wrist, index MCP, pinky MCP)
        # When hand is flat, these points should be more coplanar
        wrist_z = wrist.z
        index_z = index_mcp.z
        pinky_z = pinky_mcp.z
        middle_z = middle_mcp.z
        
        # Calculate Z-variance (when flat, Z values should be similar)
        z_values = [wrist_z, index_z, pinky_z, middle_z]
        z_mean = sum(z_values) / len(z_values)
        z_variance = sum((z - z_mean) ** 2 for z in z_values) / len(z_values)
        
        # Normalize to 0-1 (lower variance = flatter hand)
        # Typical variance when flat: < 0.01, when not flat: > 0.05
        flatness = max(0.0, min(1.0, 1.0 - (z_variance * 20)))
        
        return flatness
    
    def detect_touch(self, distance: float, flatness: float) -> bool:
        """
        Detect if hand is touching the wall.
        
        Args:
            distance: Estimated distance from camera in cm
            flatness: Hand flatness score (0-1)
            
        Returns:
            True if touch is detected
        """
        if self.wall_distance is None:
            return False
        
        # Check if distance is close to wall distance
        distance_to_wall = abs(distance - self.wall_distance)
        
        # Touch conditions:
        # 1. Distance is within threshold of wall
        # 2. Hand is relatively flat (flatness > 0.5)
        is_touching = (distance_to_wall <= self.touch_threshold) and (flatness > 0.5)
        
        # Add to history for stability (avoid flickering)
        self.touch_history.append(is_touching)
        if len(self.touch_history) > 5:
            self.touch_history.pop(0)
        
        # Require 3 out of 5 recent frames to be touching
        touch_count = sum(self.touch_history)
        self.touch_detected = touch_count >= 3
        
        return self.touch_detected
    
    def calibrate_wall_distance(self, distance: float):
        """
        Calibrate the wall distance.
        
        Args:
            distance: Current distance reading (should be when hand touches wall)
        """
        self.wall_distance = distance
        print(f"Wall distance calibrated: {distance:.1f} cm")
        print("Touch detection enabled!")
    
    def calibrate_distance(self, hand_width: float, known_distance: float = 60.0):
        """
        Calibrate the distance estimation system.
        
        Args:
            hand_width: Hand width in pixels at known distance
            known_distance: Known distance in centimeters (default: 60cm)
        """
        self.reference_hand_width = hand_width
        self.reference_distance = known_distance
        self.calibrated = True
        print(f"Calibrated: Hand width {hand_width:.1f}px at {known_distance}cm")
    
    def recognize_gesture(self, landmarks) -> int:
        """
        Recognize hand gesture from landmarks.
        
        Returns:
            Gesture ID (0-7)
        """
        # Get finger tip and pip (proximal interphalangeal) positions
        finger_tips = [
            self.mp_hands.HandLandmark.THUMB_TIP,
            self.mp_hands.HandLandmark.INDEX_FINGER_TIP,
            self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP,
            self.mp_hands.HandLandmark.RING_FINGER_TIP,
            self.mp_hands.HandLandmark.PINKY_TIP
        ]
        
        finger_pips = [
            self.mp_hands.HandLandmark.THUMB_IP,
            self.mp_hands.HandLandmark.INDEX_FINGER_PIP,
            self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP,
            self.mp_hands.HandLandmark.RING_FINGER_PIP,
            self.mp_hands.HandLandmark.PINKY_PIP
        ]
        
        # Check if fingers are extended
        fingers_up = []
        for i in range(5):
            tip = landmarks.landmark[finger_tips[i]]
            pip = landmarks.landmark[finger_pips[i]]
            
            # Thumb uses different logic (compare x coordinates)
            if i == 0:
                if tip.x > pip.x:  # Right hand
                    fingers_up.append(1)
                else:
                    fingers_up.append(0)
            else:
                if tip.y < pip.y:  # Finger is up
                    fingers_up.append(1)
                else:
                    fingers_up.append(0)
        
        # Gesture recognition logic
        fingers_count = sum(fingers_up)
        
        # Open hand (all fingers up)
        if fingers_count == 5:
            return 1
        
        # Closed fist (no fingers up)
        if fingers_count == 0:
            return 2
        
        # Pointing (only index finger)
        if fingers_up == [0, 1, 0, 0, 0]:
            return 3
        
        # Peace sign (index and middle)
        if fingers_up == [0, 1, 1, 0, 0]:
            return 4
        
        # Thumbs up (only thumb)
        if fingers_up == [1, 0, 0, 0, 0]:
            return 5
        
        # Thumbs down (thumb down, others up)
        if fingers_up == [0, 1, 1, 1, 1]:
            return 6
        
        # OK sign (thumb and index form circle)
        thumb_tip = landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
        index_tip = landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        thumb_index_dist = math.sqrt(
            (thumb_tip.x - index_tip.x)**2 + (thumb_tip.y - index_tip.y)**2
        )
        if thumb_index_dist < 0.05 and fingers_up[2] == 0 and fingers_up[3] == 0 and fingers_up[4] == 0:
            return 7
        
        return 0  # Unknown
    
    def draw_gesture_diagram(self, canvas: np.ndarray, gesture_id: int, 
                            x: int, y: int, size: int = 60) -> None:
        """
        Draw a simple diagram of a hand gesture.
        
        Args:
            canvas: Image to draw on
            gesture_id: Gesture ID (1-7)
            x: X position (center)
            y: Y position (center)
            size: Size of the diagram
        """
        # Validate inputs
        if canvas is None or canvas.size == 0:
            return
        
        if len(canvas.shape) < 2:
            return
        
        h, w = canvas.shape[:2]
        
        # Check if coordinates are within bounds
        if x < 0 or x >= w or y < 0 or y >= h:
            return
        
        # Ensure size is reasonable
        size = max(20, min(size, min(w, h) // 4))
        
        try:
            # Hand base (palm)
            palm_radius = size // 3
            cv2.circle(canvas, (x, y), palm_radius, (200, 200, 200), -1)
            cv2.circle(canvas, (x, y), palm_radius, (150, 150, 150), 2)
            
            # Finger positions (relative to palm center)
            finger_length = size // 2
            finger_width = size // 8
            
            # Define finger positions: [thumb, index, middle, ring, pinky]
            # Each finger: [angle_offset, base_x_offset, base_y_offset]
            finger_configs = [
                [-30, -palm_radius//2, -palm_radius//3],  # Thumb (left side)
                [0, 0, -palm_radius],                      # Index
                [0, 0, -palm_radius],                     # Middle
                [0, 0, -palm_radius],                     # Ring
                [0, 0, -palm_radius]                      # Pinky
            ]
            
            # Finger spacing
            finger_spacing = size // 6
            
            # Draw fingers based on gesture
            if gesture_id == 1:  # Open Hand - all fingers up
                fingers_up = [1, 1, 1, 1, 1]
            elif gesture_id == 2:  # Closed Fist - all down
                fingers_up = [0, 0, 0, 0, 0]
            elif gesture_id == 3:  # Pointing - only index
                fingers_up = [0, 1, 0, 0, 0]
            elif gesture_id == 4:  # Peace Sign - index and middle
                fingers_up = [0, 1, 1, 0, 0]
            elif gesture_id == 5:  # Thumbs Up - only thumb
                fingers_up = [1, 0, 0, 0, 0]
            elif gesture_id == 6:  # Thumbs Down - thumb down, others up
                fingers_up = [0, 1, 1, 1, 1]
            elif gesture_id == 7:  # OK Sign - thumb and index circle
                fingers_up = [1, 1, 0, 0, 0]  # Special case
            else:
                fingers_up = [0, 0, 0, 0, 0]
            
            # Draw each finger
            for i, is_up in enumerate(fingers_up):
                if i == 0:  # Thumb (special position)
                    base_x = x + finger_configs[i][1]
                    base_y = y + finger_configs[i][2]
                    if is_up:
                        # Thumb up (angled)
                        end_x = int(base_x - finger_length * 0.7)
                        end_y = int(base_y - finger_length * 0.7)
                        cv2.line(canvas, (base_x, base_y), (end_x, end_y), 
                                (255, 200, 150), finger_width)
                        cv2.circle(canvas, (end_x, end_y), finger_width//2, (255, 200, 150), -1)
                    else:
                        # Thumb down (folded)
                        end_x = int(base_x - finger_length * 0.3)
                        end_y = int(base_y + finger_length * 0.2)
                        cv2.line(canvas, (base_x, base_y), (end_x, end_y), 
                                (150, 150, 150), finger_width)
                else:  # Other fingers
                    finger_x_offset = (i - 2) * finger_spacing
                    base_x = x + finger_x_offset
                    base_y = y - palm_radius
                    
                    if gesture_id == 7 and i == 1:  # OK sign - index finger forms circle with thumb
                        # Draw curved line for circle (thumb and index form circle)
                        thumb_base_x = x - palm_radius//2
                        thumb_base_y = y - palm_radius//3
                        index_base_x = x
                        index_base_y = y - palm_radius
                        # Draw circle between thumb and index
                        circle_center_x = (thumb_base_x + index_base_x) // 2
                        circle_center_y = (thumb_base_y + index_base_y) // 2
                        cv2.circle(canvas, (circle_center_x, circle_center_y), size//5, 
                                  (255, 200, 150), finger_width)
                        # Draw thumb tip connecting to circle
                        cv2.line(canvas, (thumb_base_x, thumb_base_y), 
                                (circle_center_x - size//8, circle_center_y), 
                                (255, 200, 150), finger_width)
                        # Draw index tip connecting to circle
                        cv2.line(canvas, (index_base_x, index_base_y), 
                                (circle_center_x + size//8, circle_center_y), 
                                (255, 200, 150), finger_width)
                        continue  # Skip normal finger drawing for OK sign index
                    elif is_up:
                        # Finger extended up
                        end_x = base_x
                        end_y = base_y - finger_length
                        cv2.line(canvas, (base_x, base_y), (end_x, end_y), 
                                (255, 200, 150), finger_width)
                        cv2.circle(canvas, (end_x, end_y), finger_width//2, (255, 200, 150), -1)
                    else:
                        # Finger folded down
                        end_x = base_x
                        end_y = base_y + finger_length//2
                        cv2.line(canvas, (base_x, base_y), (end_x, end_y), 
                                (150, 150, 150), finger_width)
        except cv2.error as e:
            # Silently fail if drawing error occurs (coordinates out of bounds, etc.)
            pass
    
    def draw_gesture_menu(self, frame: np.ndarray, current_gesture_id: Optional[int] = None) -> None:
        """
        Draw the gesture instruction menu on the right side of the frame.
        
        Args:
            frame: Frame to draw on
            current_gesture_id: Currently detected gesture ID (for highlighting)
        """
        # Validate frame
        if frame is None or frame.size == 0:
            return
        
        if len(frame.shape) < 2:
            return
        
        h, w = frame.shape[:2]
        
        if h <= 0 or w <= 0:
            return
        
        # Menu panel dimensions
        menu_width = min(280, w // 3)  # Ensure menu doesn't exceed frame width
        menu_x = max(10, w - menu_width - 10)
        menu_y = 10
        menu_height = max(20, h - 20)
        
        # Ensure menu fits in frame
        if menu_x < 0 or menu_width < 100:
            return  # Frame too small for menu
        
        try:
            # Draw menu background
            menu_x2 = min(w - 10, w - 1)
            menu_y2 = min(h - 10, h - 1)
            
            if menu_x2 > menu_x and menu_y2 > menu_y:
                overlay = frame.copy()
                cv2.rectangle(overlay, (menu_x, menu_y), (menu_x2, menu_y2), (20, 20, 30), -1)
                cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)
                
                # Draw menu border
                cv2.rectangle(frame, (menu_x, menu_y), (menu_x2, menu_y2), (100, 150, 255), 2)
        except cv2.error as e:
            print(f"Error drawing menu background: {e}")
            return
        
        # Menu title
        title_y = menu_y + 35
        cv2.putText(frame, "GESTURE GUIDE", (menu_x + 20, title_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 200, 255), 2)
        
        # Draw separator line
        cv2.line(frame, (menu_x + 10, title_y + 15), (w - 20, title_y + 15), 
                (100, 150, 255), 1)
        
        # Draw each gesture with diagram and instructions
        start_y = title_y + 40
        item_height = 90
        diagram_size = 50
        diagram_x = menu_x + 30
        
        gestures_to_show = [1, 2, 3, 4, 5, 6, 7]  # All gestures except Unknown
        
        for idx, gesture_id in enumerate(gestures_to_show):
            item_y = start_y + idx * item_height
            
            # Check if we have space
            if item_y + item_height > h - 20:
                break
            
            # Highlight current gesture (if detected)
            is_current = (current_gesture_id == gesture_id)
            gesture_name = self.gesture_names.get(gesture_id, "")
            instruction = self.gesture_instructions.get(gesture_id, "")
            
            # Draw highlight background for current gesture
            if is_current:
                try:
                    highlight_x1 = max(menu_x + 5, 0)
                    highlight_y1 = max(item_y - 5, 0)
                    highlight_x2 = min(w - 15, w - 1)
                    highlight_y2 = min(item_y + item_height - 10, h - 1)
                    
                    if highlight_x2 > highlight_x1 and highlight_y2 > highlight_y1:
                        highlight_overlay = frame.copy()
                        cv2.rectangle(highlight_overlay, (highlight_x1, highlight_y1), 
                                    (highlight_x2, highlight_y2), (50, 100, 200), -1)
                        cv2.addWeighted(highlight_overlay, 0.3, frame, 0.7, 0, frame)
                        cv2.rectangle(frame, (highlight_x1, highlight_y1), 
                                    (highlight_x2, highlight_y2), (100, 200, 255), 2)
                except cv2.error as e:
                    print(f"Error drawing highlight: {e}")
                    pass
            
            # Draw gesture diagram
            diagram_y = item_y + 25
            self.draw_gesture_diagram(frame, gesture_id, diagram_x, diagram_y, diagram_size)
            
            # Draw gesture name (highlighted if current)
            name_x = menu_x + 100
            name_y = item_y + 20
            name_color = (100, 255, 255) if is_current else (255, 255, 255)
            name_thickness = 2 if is_current else 2
            cv2.putText(frame, gesture_name, (name_x, name_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, name_color, name_thickness)
            
            # Draw instruction text
            inst_y = item_y + 45
            # Split long instructions into multiple lines if needed
            words = instruction.split()
            line = ""
            line_y = inst_y
            for word in words:
                test_line = line + word + " "
                (text_width, _), _ = cv2.getTextSize(test_line, cv2.FONT_HERSHEY_SIMPLEX, 
                                                     0.4, 1)
                if text_width > menu_width - 120:
                    if line:
                        cv2.putText(frame, line.strip(), (name_x, line_y),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
                    line = word + " "
                    line_y += 18
                else:
                    line = test_line
            if line:
                cv2.putText(frame, line.strip(), (name_x, line_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
            
            # Draw separator line between items
            if idx < len(gestures_to_show) - 1:
                cv2.line(frame, (menu_x + 15, item_y + item_height - 5), 
                        (w - 25, item_y + item_height - 5), (50, 50, 70), 1)
    
    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, Optional[float], Optional[int]]:
        """
        Process a single frame to detect hands, estimate distance, and recognize gestures.
        
        Args:
            frame: Input frame from camera
            
        Returns:
            Tuple of (annotated_frame, distance_cm, gesture_id)
        """
        # Validate frame
        if frame is None or frame.size == 0:
            return frame, None, None
        
        # Check frame dimensions
        if len(frame.shape) < 2 or frame.shape[0] == 0 or frame.shape[1] == 0:
            return frame, None, None
        
        # Flip frame horizontally for mirror effect
        try:
            frame = cv2.flip(frame, 1)
        except cv2.error as e:
            print(f"Error flipping frame: {e}")
            return frame, None, None
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        distance = None
        gesture_id = None
        
        # Draw hand landmarks and process
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand landmarks
                self.mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
                
                # Calculate hand width and distance
                h, w = frame.shape[:2]
                hand_width = self.calculate_hand_width(hand_landmarks, w, h)
                
                # Auto-calibrate on first detection if not calibrated
                if not self.calibrated and hand_width > 50:
                    self.calibrate_distance(hand_width, 60.0)
                
                # Estimate distance
                distance = self.estimate_distance(hand_width)
                
                # Detect hand flatness (for touch detection)
                flatness = self.detect_hand_flatness(hand_landmarks, w, h)
                
                # Detect touch if wall is calibrated
                touch_detected = False
                if distance is not None and distance > 0:
                    touch_detected = self.detect_touch(distance, flatness)
                    self.current_touch_state = touch_detected
                else:
                    self.current_touch_state = False
                
                # Recognize gesture
                gesture_id = self.recognize_gesture(hand_landmarks)
        else:
            # No hand detected
            self.current_touch_state = False
        
        # Return touch state
        return frame, distance, gesture_id, self.current_touch_state
    
    def combine_frames_side_by_side(self, frame1: np.ndarray, frame2: np.ndarray) -> np.ndarray:
        """Combine two frames side by side."""
        if frame1 is None or frame1.size == 0:
            return frame2 if frame2 is not None else frame1
        if frame2 is None or frame2.size == 0:
            return frame1
        
        h1, w1 = frame1.shape[:2]
        h2, w2 = frame2.shape[:2]
        
        # Resize frames to same height
        target_height = min(h1, h2, 480)  # Limit height for performance
        scale1 = target_height / h1
        scale2 = target_height / h2
        
        new_w1 = int(w1 * scale1)
        new_w2 = int(w2 * scale2)
        
        frame1_resized = cv2.resize(frame1, (new_w1, target_height))
        frame2_resized = cv2.resize(frame2, (new_w2, target_height))
        
        # Combine horizontally
        combined = np.hstack([frame1_resized, frame2_resized])
        return combined
    
    def draw_info_overlay(self, frame: np.ndarray, distance: Optional[float], 
                         gesture_id: Optional[int], fps: float, camera_label: str = "Camera",
                         touch_detected: bool = False):
        """
        Draw information overlay on the frame.
        
        Args:
            frame: Frame to draw on
            distance: Estimated distance in cm
            gesture_id: Recognized gesture ID
            fps: Current FPS
            camera_label: Label for the camera (for dual mode)
            touch_detected: Whether touch is detected
        """
        # Validate frame
        if frame is None or frame.size == 0:
            return
        
        if len(frame.shape) < 2:
            return
        
        h, w = frame.shape[:2]
        
        if h <= 0 or w <= 0:
            return
        
        try:
            # Create semi-transparent overlay
            overlay = frame.copy()
            
            # Draw info panel background (ensure coordinates are valid)
            panel_x1, panel_y1 = 10, 10
            panel_x2, panel_y2 = min(400, w - 10), min(200, h - 10)
            
            if panel_x2 > panel_x1 and panel_y2 > panel_y1:
                cv2.rectangle(overlay, (panel_x1, panel_y1), (panel_x2, panel_y2), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        except cv2.error as e:
            print(f"Error drawing info overlay: {e}")
            return
        
        # Draw text information
        y_offset = 40
        line_height = 30
        
        # Camera label (for dual mode)
        if self.dual_camera_mode:
            cv2.putText(frame, f"{camera_label}:", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            y_offset += line_height
        
        # FPS
        cv2.putText(frame, f"FPS: {fps:.1f}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        y_offset += line_height
        
        # Distance
        if distance is not None:
            cv2.putText(frame, f"Distance: {distance:.1f} cm", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        else:
            cv2.putText(frame, "Distance: No hand detected", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (128, 128, 128), 2)
        y_offset += line_height
        
        # Gesture
        if gesture_id is not None:
            gesture_name = self.gesture_names.get(gesture_id, "Unknown")
            cv2.putText(frame, f"Gesture: {gesture_name}", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        else:
            cv2.putText(frame, "Gesture: No hand detected", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (128, 128, 128), 2)
        y_offset += line_height
        
        # Touch detection
        if self.wall_distance is not None:
            if touch_detected is True:
                # Highlight touch with bright color
                cv2.putText(frame, "TOUCH DETECTED!", (20, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 3)
                # Draw a pulsing circle around touch indicator
                overlay = frame.copy()
                cv2.circle(overlay, (200, y_offset - 10), 15, (0, 255, 0), -1)
                cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
            else:
                distance_to_wall = abs(distance - self.wall_distance) if distance else 999
                cv2.putText(frame, f"Wall: {self.wall_distance:.1f}cm | Gap: {distance_to_wall:.1f}cm", 
                           (20, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        else:
            cv2.putText(frame, "Press 'w' to calibrate wall", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)
        y_offset += line_height
        
        # Calibration status
        status = "Calibrated" if self.calibrated else "Not calibrated (auto-calibrating...)"
        color = (0, 255, 0) if self.calibrated else (0, 165, 255)
        cv2.putText(frame, f"Status: {status}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        y_offset += line_height
        
        # Instructions
        if self.wall_distance is None:
            cv2.putText(frame, "Press 'q' to quit, 'c' to calibrate, 'w' for wall", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        else:
            cv2.putText(frame, "Press 'q' to quit, 'c' to calibrate, 'w' to recalibrate wall", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    def run(self):
        """Main loop to run the interactive wall application."""
        if not self.initialize_camera():
            return
        
        print("\n" + "="*50)
        print("Interactive Wall Application Started")
        if self.dual_camera_mode:
            print("DUAL CAMERA MODE: Side-by-side view")
        print("="*50)
        print("Instructions:")
        print("- Position your hand 60cm from the camera for auto-calibration")
        print("- Press 'c' to manually recalibrate at current distance")
        print("- Press 'w' to calibrate wall distance (touch wall with hand first)")
        print("- Press 'q' to quit")
        print("="*50 + "\n")
        
        fps_counter = 0
        fps_timer = cv2.getTickCount()
        fps = 0.0
        fps2 = 0.0
        
        try:
            consecutive_failures = 0
            max_failures = 10
            
            while True:
                # Read from first camera with error handling
                try:
                    ret, frame = self.cap.read()
                except cv2.error as e:
                    print(f"OpenCV error reading from camera {self.camera_index}: {e}")
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    cv2.waitKey(100)
                    continue
                except Exception as e:
                    print(f"Error reading from camera {self.camera_index}: {e}")
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    cv2.waitKey(100)
                    continue
                
                # Validate frame
                if not ret or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        print("\n" + "="*50)
                        print("ERROR: Could not read frame from camera")
                        print("="*50)
                        break
                    else:
                        print(f"Warning: Frame read failed ({consecutive_failures}/{max_failures}). Retrying...")
                        cv2.waitKey(100)
                        continue
                
                # Additional frame validation
                try:
                    if frame.size == 0 or len(frame.shape) < 2 or frame.shape[0] == 0 or frame.shape[1] == 0:
                        consecutive_failures += 1
                        if consecutive_failures >= max_failures:
                            print("ERROR: Invalid frame dimensions")
                            break
                        cv2.waitKey(100)
                        continue
                except Exception as e:
                    print(f"Error validating frame: {e}")
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    cv2.waitKey(100)
                    continue
                
                # Read from second camera if dual mode
                frame2 = None
                ret2 = False
                if self.dual_camera_mode:
                    try:
                        ret2, frame2 = self.cap2.read()
                        if ret2 and frame2 is not None:
                            # Validate second frame
                            try:
                                if frame2.size == 0 or len(frame2.shape) < 2 or frame2.shape[0] == 0 or frame2.shape[1] == 0:
                                    frame2 = None
                            except:
                                frame2 = None
                        else:
                            frame2 = None
                    except cv2.error as e:
                        # Continue with single camera if second fails
                        frame2 = None
                    except Exception as e:
                        frame2 = None
                
                # Reset failure counter on success
                consecutive_failures = 0
                
                # Validate frame before processing
                if frame is None or frame.size == 0:
                    continue
                
                if len(frame.shape) < 2 or frame.shape[0] == 0 or frame.shape[1] == 0:
                    continue
                
                # Process first frame
                try:
                    processed_frame, distance, gesture_id, touch_detected1 = self.process_frame(frame)
                except Exception as e:
                    print(f"Error processing frame: {e}")
                    continue
                
                # Process second frame if available
                processed_frame2 = None
                distance2 = None
                gesture_id2 = None
                touch_detected2 = False
                if self.dual_camera_mode and frame2 is not None and frame2.size > 0:
                    try:
                        processed_frame2, distance2, gesture_id2, touch_detected2 = self.process_frame(frame2)
                    except Exception as e:
                        # If second camera fails, continue with first
                        processed_frame2 = frame2
                        touch_detected2 = False
                
                # Calculate FPS
                fps_counter += 1
                if fps_counter % 30 == 0:
                    current_time = cv2.getTickCount()
                    fps = 30.0 / ((current_time - fps_timer) / cv2.getTickFrequency())
                    fps_timer = current_time
                    fps2 = fps  # Use same FPS for both in dual mode
                
                # Validate processed frame
                if processed_frame is None or processed_frame.size == 0:
                    continue
                
                # Draw overlays on first frame
                try:
                    self.draw_info_overlay(processed_frame, distance, gesture_id, fps, 
                                         "Camera 1" if self.dual_camera_mode else "Camera",
                                         touch_detected1)
                    
                    # Only draw menu on first frame in dual mode (to save space)
                    if not self.dual_camera_mode:
                        self.draw_gesture_menu(processed_frame, gesture_id)
                except Exception as e:
                    print(f"Error drawing overlays: {e}")
                
                # Draw overlays on second frame if dual mode
                if self.dual_camera_mode and processed_frame2 is not None:
                    try:
                        self.draw_info_overlay(processed_frame2, distance2, gesture_id2, fps2, "Camera 2", touch_detected2)
                    except Exception as e:
                        pass
                
                # Combine frames if dual mode
                if self.dual_camera_mode and processed_frame2 is not None:
                    try:
                        combined_frame = self.combine_frames_side_by_side(processed_frame, processed_frame2)
                        # Draw menu on combined frame (on the right side)
                        self.draw_gesture_menu(combined_frame, gesture_id if gesture_id else gesture_id2)
                        display_frame = combined_frame
                    except Exception as e:
                        # Fall back to single frame if combination fails
                        display_frame = processed_frame
                else:
                    display_frame = processed_frame
                    # Draw menu on single frame
                    if not self.dual_camera_mode:
                        self.draw_gesture_menu(display_frame, gesture_id)
                
                # Display frame
                try:
                    window_name = 'Interactive Wall - Dual Camera' if self.dual_camera_mode else 'Interactive Wall - Camera Feed'
                    cv2.imshow(window_name, display_frame)
                except cv2.error as e:
                    print(f"Error displaying frame: {e}")
                    break
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("Quitting...")
                    break
                elif key == ord('c'):
                    # Manual calibration
                    if distance is not None:
                        h, w = processed_frame.shape[:2]
                        # Re-process to get hand width
                        rgb_frame = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
                        results = self.hands.process(rgb_frame)
                        if results.multi_hand_landmarks:
                            hand_landmarks = results.multi_hand_landmarks[0]
                            hand_width = self.calculate_hand_width(hand_landmarks, w, h)
                            self.calibrate_distance(hand_width, distance)
                            print(f"Manual calibration: {distance:.1f}cm")
                    else:
                        print("No hand detected for calibration")
                elif key == ord('w'):
                    # Calibrate wall distance (when hand is touching wall)
                    if distance is not None:
                        self.calibrate_wall_distance(distance)
                        print("\n" + "="*50)
                        print("WALL CALIBRATION")
                        print("="*50)
                        print(f"Wall distance set to: {distance:.1f} cm")
                        print("Touch detection is now active!")
                        print("Touch threshold: ±{:.1f} cm".format(self.touch_threshold))
                        print("="*50 + "\n")
                    else:
                        print("No hand detected. Touch the wall with your hand and press 'w'")
        
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        finally:
            # Cleanup
            if self.cap:
                self.cap.release()
            if self.cap2:
                self.cap2.release()
            cv2.destroyAllWindows()
            print("Application closed")

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Interactive Wall - Camera-based Interactive Projection System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Use default camera (index 0)
  python main.py -c 1               # Use camera index 1
  python main.py --camera 2         # Use camera index 2
  python main.py --list-cameras     # List all available cameras

To find your Grandstream camera:
  1. Run: python diagnose_camera.py
  2. Look for the camera with higher resolution (usually 1280x720 or higher)
  3. Use that camera index with -c flag
        """
    )
    parser.add_argument(
        '-c', '--camera',
        type=int,
        default=1,  # Change this number to your Grandstream camera index (e.g., 1, 2, etc.)
        help='Camera index to use (default: 0). Run --list-cameras to see available cameras.'
    )
    parser.add_argument(
        '-c2', '--camera2',
        type=int,
        default=None,
        help='Second camera index for dual camera mode (side-by-side view)'
    )
    parser.add_argument(
        '--list-cameras',
        action='store_true',
        help='List all available cameras and exit'
    )
    
    args = parser.parse_args()
    
    # List cameras if requested
    if args.list_cameras:
        print("Scanning for available cameras...")
        print()
        available = []
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    print(f"Camera {i}: {width}x{height}")
                    available.append(i)
                cap.release()
        
        if available:
            print(f"\nFound {len(available)} working camera(s): {available}")
            print("\nTo use a specific camera, run:")
            print(f"  python main.py -c <camera_index>")
        else:
            print("\nNo working cameras found!")
        return
    
    # Use specified camera(s)
    if args.camera2 is not None:
        print(f"Using dual camera mode:")
        print(f"  Camera 1 (left): {args.camera}")
        print(f"  Camera 2 (right): {args.camera2}")
    else:
        print(f"Using camera index: {args.camera}")
    print("(Run 'python main.py --list-cameras' to see all available cameras)")
    print()
    
    app = InteractiveWall(camera_index=args.camera, camera_index_2=args.camera2)
    app.run()

if __name__ == "__main__":
    main()

