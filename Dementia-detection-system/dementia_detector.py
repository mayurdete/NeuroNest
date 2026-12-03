"""
Dementia Detection using Face Mesh
Fixed Version with CSV Throttling
"""

import cv2
import mediapipe as mp
import numpy as np
import pandas as pd
import datetime
import time
import os
from collections import deque
import csv

class DementiaFaceDetector:
    def __init__(self, csv_filename='demo.csv'):
        """
        Initialize the dementia detection system
        """
        # Initialize MediaPipe Face Mesh
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # CSV file management
        self.csv_filename = csv_filename
        self.csv_file = None
        self.csv_writer = None
        self.csv_initialized = False
        
        # Video capture
        self.cap = None
        
        # Analysis parameters
        self.frame_count = 0
        self.start_time = time.time()
        self.last_csv_save_time = time.time()
        self.csv_save_interval = 0.5  # Save to CSV every 0.5 seconds (FIXED)
        
        # Feature storage
        self.metrics_history = {
            'eye_aspect_ratio': deque(maxlen=30),  # 1 second at 30fps
            'mouth_aspect_ratio': deque(maxlen=30),
            'facial_symmetry': deque(maxlen=30),
            'head_tilt': deque(maxlen=30),
            'expressivity_score': deque(maxlen=30),
        }
        
        # Thresholds (adjusted based on testing)
        self.BLINK_THRESHOLD = 0.21  # EAR threshold for blink
        self.MOUTH_OPEN_THRESHOLD = 0.35  # Adjusted for better mouth detection (FIXED)
        self.EYE_AR_CONSEC_FRAMES = 2  # Reduced for better blink detection
        
        # Detection counters
        self.blink_counter = 0
        self.total_blinks = 0
        self.eye_closed = False
        self.last_blink_time = time.time()
        self.blink_times = deque(maxlen=50)  # Store last 50 blink times
        
        # Baseline calibration
        self.baseline_calibrated = False
        self.baseline_metrics = {}
        self.calibration_frames = 0
        self.calibration_data = []
        
        # Initialize CSV
        self.init_csv_file()
        
    def init_csv_file(self):
        """
        Initialize or create CSV file for data logging
        """
        file_exists = os.path.exists(self.csv_filename)
        
        try:
            self.csv_file = open(self.csv_filename, 'a', newline='')
            self.csv_writer = csv.writer(self.csv_file)
            
            # Write header if file doesn't exist
            if not file_exists:
                header = [
                    'timestamp', 'session_id', 'frame_number', 'blink_count',
                    'blink_rate_per_min', 'avg_eye_aspect_ratio', 'avg_mouth_aspect_ratio',
                    'facial_symmetry_score', 'head_tilt_angle', 'expressivity_score',
                    'dementia_risk_score', 'risk_level',
                    'left_eye_open', 'right_eye_open', 'mouth_open',
                    'blink_detected', 'mouth_aspect_value'
                ]
                self.csv_writer.writerow(header)
                print(f"Created new CSV file: {self.csv_filename}")
            else:
                print(f"Appending to existing CSV file: {self.csv_filename}")
            
            self.csv_initialized = True
            
        except Exception as e:
            print(f"Error initializing CSV file: {e}")
            self.csv_initialized = False
    
    def save_metrics_to_csv(self, metrics):
        """
        Save calculated metrics to CSV file with throttling (FIXED)
        """
        if not self.csv_initialized:
            return
        
        current_time = time.time()
        # Only save if 0.5 seconds have passed since last save
        if current_time - self.last_csv_save_time < self.csv_save_interval:
            return
        
        try:
            self.csv_writer.writerow([
                metrics['timestamp'],
                metrics['session_id'],
                metrics['frame_number'],
                metrics['blink_count'],
                metrics['blink_rate_per_min'],
                metrics['avg_eye_aspect_ratio'],
                metrics['avg_mouth_aspect_ratio'],
                metrics['facial_symmetry_score'],
                metrics['head_tilt_angle'],
                metrics['expressivity_score'],
                metrics['dementia_risk_score'],
                metrics['risk_level'],
                metrics['left_eye_open'],
                metrics['right_eye_open'],
                metrics['mouth_open'],
                metrics['blink_detected'],
                metrics['mouth_aspect_value']
            ])
            self.csv_file.flush()
            self.last_csv_save_time = current_time
            
        except Exception as e:
            print(f"Error writing to CSV: {e}")
    
    def calculate_eye_aspect_ratio(self, eye_points, landmarks):
        """
        Calculate Eye Aspect Ratio (EAR) for blink detection
        """
        # Extract eye landmarks
        eye = [(landmarks.landmark[i].x, landmarks.landmark[i].y) for i in eye_points]
        
        # Calculate vertical distances
        A = np.linalg.norm(np.array(eye[1]) - np.array(eye[5]))
        B = np.linalg.norm(np.array(eye[2]) - np.array(eye[4]))
        
        # Calculate horizontal distance
        C = np.linalg.norm(np.array(eye[0]) - np.array(eye[3]))
        
        # EAR formula
        ear = (A + B) / (2.0 * C) if C != 0 else 0
        return ear
    
    def calculate_mouth_aspect_ratio(self, landmarks):
        """
        Calculate Mouth Aspect Ratio for mouth openness - FIXED version
        Using different landmarks for more accurate detection
        """
        # Better mouth landmarks for vertical/horizontal ratio
        # Top and bottom of mouth (vertical distance)
        mouth_top = landmarks.landmark[13].y
        mouth_bottom = landmarks.landmark[14].y
        
        # Left and right corners of mouth (horizontal distance)
        mouth_left = landmarks.landmark[78].x
        mouth_right = landmarks.landmark[308].x
        
        # Calculate vertical distance
        vertical_dist = abs(mouth_top - mouth_bottom)
        
        # Calculate horizontal distance
        horizontal_dist = abs(mouth_left - mouth_right)
        
        # Mouth Aspect Ratio (avoid division by zero)
        if horizontal_dist > 0:
            mar = vertical_dist / horizontal_dist
        else:
            mar = 0
            
        return mar
    
    def calculate_facial_symmetry(self, landmarks):
        """
        Calculate facial symmetry score (0-1, 1 being perfectly symmetric)
        """
        # Define symmetric point pairs
        symmetric_pairs = [
            (33, 263),  # Left/Right eye inner corner
            (159, 386), # Left/Right eye outer corner
            (61, 291),  # Left/Right mouth corner
            (78, 308),  # Left/Right mouth inner
        ]
        
        symmetry_scores = []
        for left_idx, right_idx in symmetric_pairs:
            left_point = (landmarks.landmark[left_idx].x, landmarks.landmark[left_idx].y)
            right_point = (landmarks.landmark[right_idx].x, landmarks.landmark[right_idx].y)
            
            # Mirror right point for comparison
            mirrored_right = (1 - right_point[0], right_point[1])
            
            # Calculate distance between left and mirrored right
            distance = np.linalg.norm(np.array(left_point) - np.array(mirrored_right))
            symmetry_score = 1 / (1 + distance * 100)  # Convert to 0-1 scale
            symmetry_scores.append(symmetry_score)
        
        return np.mean(symmetry_scores)
    
    def calculate_head_tilt(self, landmarks):
        """
        Calculate head tilt angle - FIXED to use better landmarks
        """
        # Use forehead and chin for better tilt detection
        forehead = landmarks.landmark[10]  # Forehead point
        chin = landmarks.landmark[152]     # Chin point
        
        dx = chin.x - forehead.x
        dy = chin.y - forehead.y
        
        angle = np.degrees(np.arctan2(dy, dx))
        return angle
    
    def calculate_expressivity_score(self, landmarks):
        """
        Calculate facial expressivity score based on landmark movements
        """
        # Key points for emotion expression
        expressivity_points = {
            'eyebrow': [70, 63, 105, 66, 107, 336, 296, 334, 293],  # Eyebrow points
            'mouth': [13, 14, 78, 308, 317, 402, 178],  # Mouth points
            'eyes': [33, 133, 362, 263]  # Eye corners
        }
        
        # Calculate variance of points from neutral position
        variances = []
        
        for point_type, indices in expressivity_points.items():
            points = [(landmarks.landmark[i].x, landmarks.landmark[i].y) for i in indices]
            centroid = np.mean(points, axis=0)
            
            # Calculate average distance from centroid
            distances = [np.linalg.norm(np.array(p) - centroid) for p in points]
            variance = np.var(distances)
            variances.append(variance)
        
        # Combine variances into single score
        expressivity_score = np.mean(variances) * 1000  # Scale for readability
        return min(expressivity_score, 1.0)  # Cap at 1.0
    
    def detect_blink(self, left_ear, right_ear):
        """
        Detect blink based on Eye Aspect Ratio - FIXED logic
        Returns whether a blink was just completed
        """
        avg_ear = (left_ear + right_ear) / 2.0
        blink_detected = False
        
        if avg_ear < self.BLINK_THRESHOLD:
            if not self.eye_closed:
                self.blink_counter += 1
                self.eye_closed = True
        else:
            if self.eye_closed and self.blink_counter >= self.EYE_AR_CONSEC_FRAMES:
                self.total_blinks += 1
                self.blink_times.append(time.time())
                blink_detected = True
            self.eye_closed = False
            self.blink_counter = 0
        
        return avg_ear, blink_detected
    
    def calculate_blink_rate(self):
        """
        Calculate blink rate per minute - FIXED to be more accurate
        """
        if len(self.blink_times) < 2:
            return 0
        
        # Calculate time between blinks
        time_diffs = []
        for i in range(1, len(self.blink_times)):
            time_diffs.append(self.blink_times[i] - self.blink_times[i-1])
        
        if time_diffs:
            avg_time_between_blinks = np.mean(time_diffs)
            if avg_time_between_blinks > 0:
                blink_rate = 60 / avg_time_between_blinks
                return min(blink_rate, 60)  # Cap at 60 blinks per minute
        
        # Fallback: simple calculation based on total time
        elapsed_time = time.time() - self.start_time
        if elapsed_time > 0:
            return (self.total_blinks / elapsed_time) * 60
        
        return 0
    
    def calibrate_baseline(self, landmarks, frame_count=30):
        """
        Calibrate baseline metrics for the user
        """
        if self.calibration_frames < frame_count:
            # Collect calibration data
            left_ear = self.calculate_eye_aspect_ratio([362, 385, 387, 263, 373, 380], landmarks)
            right_ear = self.calculate_eye_aspect_ratio([33, 160, 158, 133, 153, 144], landmarks)
            mar = self.calculate_mouth_aspect_ratio(landmarks)
            symmetry = self.calculate_facial_symmetry(landmarks)
            expressivity = self.calculate_expressivity_score(landmarks)
            
            self.calibration_data.append({
                'left_ear': left_ear,
                'right_ear': right_ear,
                'mar': mar,
                'symmetry': symmetry,
                'expressivity': expressivity
            })
            
            self.calibration_frames += 1
            
            if self.calibration_frames == frame_count:
                # Calculate baseline averages
                self.baseline_metrics = {
                    'left_ear': np.mean([d['left_ear'] for d in self.calibration_data]),
                    'right_ear': np.mean([d['right_ear'] for d in self.calibration_data]),
                    'mar': np.mean([d['mar'] for d in self.calibration_data]),
                    'symmetry': np.mean([d['symmetry'] for d in self.calibration_data]),
                    'expressivity': np.mean([d['expressivity'] for d in self.calibration_data])
                }
                self.baseline_calibrated = True
                print("Baseline calibration complete!")
                print(f"Baseline MAR: {self.baseline_metrics['mar']:.3f}")
                print(f"Baseline EAR: L={self.baseline_metrics['left_ear']:.3f}, R={self.baseline_metrics['right_ear']:.3f}")
            
            return False
        
        return self.baseline_calibrated
    
    def calculate_dementia_risk_score(self, metrics):
        """
        Calculate dementia risk score based on multiple factors
        """
        risk_factors = []
        
        # Factor 1: Blink rate (abnormally low or high)
        normal_blink_rate = 15  # Average blinks per minute
        if metrics['blink_rate_per_min'] > 0:
            blink_deviation = abs(metrics['blink_rate_per_min'] - normal_blink_rate) / normal_blink_rate
        else:
            blink_deviation = 1.0  # No blinking is abnormal
        risk_factors.append(min(blink_deviation, 1.0))
        
        # Factor 2: Reduced facial expressivity
        expressivity_risk = 1 - metrics['expressivity_score']
        risk_factors.append(expressivity_risk)
        
        # Factor 3: Facial asymmetry
        asymmetry_risk = 1 - metrics['facial_symmetry_score']
        risk_factors.append(asymmetry_risk)
        
        # Factor 4: Abnormal eye aspect ratio (staring)
        if metrics['avg_eye_aspect_ratio'] > 0.25:  # Eyes unusually wide open
            eye_risk = min((metrics['avg_eye_aspect_ratio'] - 0.25) * 4, 1.0)
        else:
            eye_risk = 0
        risk_factors.append(eye_risk)
        
        # Calculate weighted average
        weights = [0.3, 0.4, 0.2, 0.1]  # Weights for each factor
        risk_score = sum(r * w for r, w in zip(risk_factors, weights))
        
        return min(max(risk_score, 0), 1.0)  # Cap between 0 and 1.0
    
    def get_risk_level(self, risk_score):
        """
        Convert risk score to risk level
        """
        if risk_score < 0.3:
            return "LOW"
        elif risk_score < 0.6:
            return "MEDIUM"
        else:
            return "HIGH"
    
    def analyze_frame(self, landmarks):
        """
        Analyze facial landmarks for dementia indicators - FIXED version
        """
        # Eye Aspect Ratios for blink detection
        left_ear = self.calculate_eye_aspect_ratio([362, 385, 387, 263, 373, 380], landmarks)
        right_ear = self.calculate_eye_aspect_ratio([33, 160, 158, 133, 153, 144], landmarks)
        
        # Detect blink
        avg_ear, blink_detected = self.detect_blink(left_ear, right_ear)
        
        # Calculate other metrics
        mar = self.calculate_mouth_aspect_ratio(landmarks)
        symmetry_score = self.calculate_facial_symmetry(landmarks)
        head_tilt = self.calculate_head_tilt(landmarks)
        expressivity_score = self.calculate_expressivity_score(landmarks)
        
        # Store in history
        self.metrics_history['eye_aspect_ratio'].append(avg_ear)
        self.metrics_history['mouth_aspect_ratio'].append(mar)
        self.metrics_history['facial_symmetry'].append(symmetry_score)
        self.metrics_history['head_tilt'].append(head_tilt)
        self.metrics_history['expressivity_score'].append(expressivity_score)
        
        # Calculate blink rate using improved method
        blink_rate = self.calculate_blink_rate()
        
        # Calculate dementia risk score
        current_metrics = {
            'avg_eye_aspect_ratio': np.mean(list(self.metrics_history['eye_aspect_ratio'])) if self.metrics_history['eye_aspect_ratio'] else 0,
            'avg_mouth_aspect_ratio': np.mean(list(self.metrics_history['mouth_aspect_ratio'])) if self.metrics_history['mouth_aspect_ratio'] else 0,
            'facial_symmetry_score': np.mean(list(self.metrics_history['facial_symmetry'])) if self.metrics_history['facial_symmetry'] else 0,
            'head_tilt_angle': np.mean(list(self.metrics_history['head_tilt'])) if self.metrics_history['head_tilt'] else 0,
            'expressivity_score': np.mean(list(self.metrics_history['expressivity_score'])) if self.metrics_history['expressivity_score'] else 0,
            'blink_rate_per_min': blink_rate
        }
        
        dementia_risk_score = self.calculate_dementia_risk_score(current_metrics)
        risk_level = self.get_risk_level(dementia_risk_score)
        
        # Determine mouth state - FIXED with better threshold
        # Compare with baseline if available
        if self.baseline_calibrated:
            baseline_mar = self.baseline_metrics['mar']
            mouth_threshold = baseline_mar * 1.5  # 50% more than baseline
        else:
            mouth_threshold = self.MOUTH_OPEN_THRESHOLD
        
        mouth_open = mar > mouth_threshold
        
        # Prepare metrics for CSV
        csv_metrics = {
            'timestamp': datetime.datetime.now().isoformat(),
            'session_id': f"session_{int(self.start_time)}",
            'frame_number': self.frame_count,
            'blink_count': self.total_blinks,
            'blink_rate_per_min': blink_rate,
            'avg_eye_aspect_ratio': current_metrics['avg_eye_aspect_ratio'],
            'avg_mouth_aspect_ratio': current_metrics['avg_mouth_aspect_ratio'],
            'facial_symmetry_score': current_metrics['facial_symmetry_score'],
            'head_tilt_angle': current_metrics['head_tilt_angle'],
            'expressivity_score': current_metrics['expressivity_score'],
            'dementia_risk_score': dementia_risk_score,
            'risk_level': risk_level,
            'left_eye_open': left_ear > self.BLINK_THRESHOLD,
            'right_eye_open': right_ear > self.BLINK_THRESHOLD,
            'mouth_open': mouth_open,
            'blink_detected': blink_detected,
            'mouth_aspect_value': mar
        }
        
        # Save to CSV with throttling
        self.save_metrics_to_csv(csv_metrics)
        
        return {
            'left_ear': left_ear,
            'right_ear': right_ear,
            'mar': mar,
            'symmetry': symmetry_score,
            'head_tilt': head_tilt,
            'expressivity': expressivity_score,
            'blink_rate': blink_rate,
            'total_blinks': self.total_blinks,
            'risk_score': dementia_risk_score,
            'risk_level': risk_level,
            'eye_open': left_ear > self.BLINK_THRESHOLD and right_ear > self.BLINK_THRESHOLD,
            'mouth_open': mouth_open,
            'mouth_threshold': mouth_threshold,
            'blink_detected': blink_detected
        }
    
    def draw_metrics(self, frame, metrics, analysis_results):
        """
        Draw metrics and analysis results on the frame - FIXED display
        """
        height, width = frame.shape[:2]
        
        # Create overlay for metrics
        overlay = frame.copy()
        
        # Draw semi-transparent background for text
        cv2.rectangle(overlay, (10, 10), (450, 300), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)
        
        # Define colors based on risk level
        if analysis_results['risk_level'] == "LOW":
            risk_color = (0, 255, 0)  # Green
        elif analysis_results['risk_level'] == "MEDIUM":
            risk_color = (0, 255, 255)  # Yellow
        else:
            risk_color = (0, 0, 255)  # Red
        
        # Display metrics
        y_offset = 40
        line_height = 22
        
        metrics_text = [

            
          
            f"Eye Aspect Ratio: L={metrics['left_ear']:.3f}, R={metrics['right_ear']:.3f}",
            f"Mouth Aspect Ratio: {metrics['mar']:.3f} (Thresh: {analysis_results['mouth_threshold']:.3f})",
            f"Facial Symmetry: {metrics['symmetry']:.3f}",
            f"Head Tilt: {metrics['head_tilt']:.1f}°",
            f"Expressivity: {metrics['expressivity']:.3f}",
            f"Eye State: {'OPEN' if analysis_results['eye_open'] else 'CLOSED'}",
            f"Mouth State: {'OPEN' if analysis_results['mouth_open'] else 'CLOSED'}",
           
        ]
        
        for i, text in enumerate(metrics_text):
            color = (255, 255, 255)
            font_size = 0.5
            
            if i == 0:  # Risk level
                color = risk_color
                font_size = 0.6
                cv2.putText(frame, text, (20, y_offset + i * line_height), 
                           cv2.FONT_HERSHEY_SIMPLEX, font_size, color, 2)
            elif i == 2 and analysis_results['total_blinks'] > 0:  # Total blinks
                color = (0, 255, 255)  # Highlight when blinks detected
                cv2.putText(frame, text, (20, y_offset + i * line_height), 
                           cv2.FONT_HERSHEY_SIMPLEX, font_size, color, 1)
            elif i == 9:  # Mouth state
                color = (0, 255, 0) if not analysis_results['mouth_open'] else (0, 0, 255)
                cv2.putText(frame, text, (20, y_offset + i * line_height), 
                           cv2.FONT_HERSHEY_SIMPLEX, font_size, color, 1)
            else:
                cv2.putText(frame, text, (20, y_offset + i * line_height), 
                           cv2.FONT_HERSHEY_SIMPLEX, font_size, color, 1)
        
        # Draw calibration status
        if not self.baseline_calibrated:
            cv2.putText(frame, f"Calibrating... {self.calibration_frames}/30", 
                       (width - 250, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # Draw CSV save status
        csv_status = "CSV: ACTIVE" if self.csv_initialized else "CSV: ERROR"
        csv_color = (0, 255, 0) if self.csv_initialized else (0, 0, 255)
        cv2.putText(frame, csv_status, (width - 150, height - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, csv_color, 2)
        
        # Draw frame counter and FPS
        fps = self.frame_count / (time.time() - self.start_time) if (time.time() - self.start_time) > 0 else 0
        cv2.putText(frame, f"Frame: {self.frame_count} | FPS: {fps:.1f}", (20, height - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        return frame
    
    def run(self):
        """
        Main loop for dementia detection
        """
        print("Starting Dementia Detection System...")
        print("Press 'q' to quit, 'c' to recalibrate, 's' to save screenshot")
        print("Press 'r' to reset blink counter, 'm' to show/hide mouth landmarks")
        
        # Initialize camera
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        if not self.cap.isOpened():
            print("Error: Could not open camera")
            return
        
        session_id = f"session_{int(time.time())}"
        print(f"Session ID: {session_id}")
        print(f"Data will be saved to: {self.csv_filename}")
        print(f"CSV save interval: {self.csv_save_interval} seconds")
        
        show_mouth_landmarks = True
        
        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to grab frame")
                    break
                
                self.frame_count += 1
                
                # Flip frame horizontally for mirror effect
                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Process frame with MediaPipe
                results = self.face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    for face_landmarks in results.multi_face_landmarks:
                        # Draw face mesh
                        self.mp_drawing.draw_landmarks(
                            image=frame,
                            landmark_list=face_landmarks,
                            connections=self.mp_face_mesh.FACEMESH_TESSELATION,
                            landmark_drawing_spec=None,
                            connection_drawing_spec=self.mp_drawing_styles
                            .get_default_face_mesh_tesselation_style()
                        )
                        
                        # Draw facial contours
                        self.mp_drawing.draw_landmarks(
                            image=frame,
                            landmark_list=face_landmarks,
                            connections=self.mp_face_mesh.FACEMESH_CONTOURS,
                            landmark_drawing_spec=None,
                            connection_drawing_spec=self.mp_drawing_styles
                            .get_default_face_mesh_contours_style()
                        )
                        
                        # Highlight mouth landmarks if enabled
                        if show_mouth_landmarks:
                            mouth_indices = [13, 14, 78, 308]
                            for idx in mouth_indices:
                                landmark = face_landmarks.landmark[idx]
                                x = int(landmark.x * frame.shape[1])
                                y = int(landmark.y * frame.shape[0])
                                cv2.circle(frame, (x, y), 3, (0, 255, 0), -1)
                        
                        # Calibrate baseline if needed
                        if not self.baseline_calibrated:
                            self.calibrate_baseline(face_landmarks)
                            # Show calibration progress
                            cv2.putText(frame, f"Calibrating... Keep neutral expression", 
                                       (frame.shape[1]//2 - 200, 50), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                        else:
                            # Analyze frame for dementia indicators
                            analysis_results = self.analyze_frame(face_landmarks)
                            
                            # Prepare metrics for display
                            display_metrics = {
                                'left_ear': analysis_results['left_ear'],
                                'right_ear': analysis_results['right_ear'],
                                'mar': analysis_results['mar'],
                                'symmetry': analysis_results['symmetry'],
                                'head_tilt': analysis_results['head_tilt'],
                                'expressivity': analysis_results['expressivity']
                            }
                            
                            # Draw metrics on frame
                            frame = self.draw_metrics(frame, display_metrics, analysis_results)
                
                else:
                    # No face detected
                    cv2.putText(frame, "No face detected - Position face in center", 
                               (frame.shape[1]//2 - 200, frame.shape[0]//2), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                # Display frame
                cv2.imshow('Dementia Detection - Face Mesh Analysis', frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('c'):
                    # Recalibrate
                    self.baseline_calibrated = False
                    self.calibration_frames = 0
                    self.calibration_data = []
                    self.total_blinks = 0
                    self.blink_times.clear()
                    self.start_time = time.time()
                    print("Recalibration started...")
                elif key == ord('s'):
                    # Save screenshot
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    screenshot_file = f"screenshot_{timestamp}.png"
                    cv2.imwrite(screenshot_file, frame)
                    print(f"Screenshot saved: {screenshot_file}")
                elif key == ord('r'):
                    # Reset blink counter
                    self.total_blinks = 0
                    self.blink_times.clear()
                    self.start_time = time.time()
                    print("Blink counter reset")
                elif key == ord('m'):
                    # Toggle mouth landmarks
                    show_mouth_landmarks = not show_mouth_landmarks
                    print(f"Mouth landmarks: {'ON' if show_mouth_landmarks else 'OFF'}")
                elif key == ord('d'):
                    # Debug: Print current metrics
                    if results.multi_face_landmarks:
                        mar = self.calculate_mouth_aspect_ratio(face_landmarks)
                        print(f"Debug - MAR: {mar:.3f}, Threshold: {self.MOUTH_OPEN_THRESHOLD}")
                
        finally:
            # Cleanup
            self.cleanup()
    
    def cleanup(self):
        """
        Clean up resources
        """
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        
        if self.csv_file:
            self.csv_file.close()
            print(f"Data saved to {self.csv_filename}")
        
        # Print session summary
        elapsed_time = time.time() - self.start_time
        print(f"\nSession Summary:")
        print(f"Total frames processed: {self.frame_count}")
        print(f"Session duration: {elapsed_time:.1f} seconds")
        print(f"Average FPS: {self.frame_count/elapsed_time:.1f}" if elapsed_time > 0 else "N/A")
        print(f"Total blinks detected: {self.total_blinks}")
        
        # Print CSV summary
        if os.path.exists(self.csv_filename):
            try:
                df = pd.read_csv(self.csv_filename)
                print(f"\nCSV Summary:")
                print(f"Total records: {len(df)}")
                if len(df) > 0:
                    print(f"Average Risk Score: {df['dementia_risk_score'].mean():.3f}")
                    print(f"Risk Level Distribution:")
                    print(df['risk_level'].value_counts())
                    print(f"Average Blink Rate: {df['blink_rate_per_min'].mean():.1f}/min")
                    print(f"Mouth Open %: {(df['mouth_open'].sum() / len(df) * 100):.1f}%")
            except Exception as e:
                print(f"Could not read CSV summary: {e}")

def main():
    """
    Main function to run the dementia detector
    """
    # Create detector instance
    detector = DementiaFaceDetector(csv_filename='demo.csv')
    
    # Run the detection system
    detector.run()

if __name__ == "__main__":
    main()