"""
Live Attendance System - Real-time face recognition from webcam/CCTV
Saves attendance to MySQL database every 1 minute
"""

import cv2
import numpy as np
import mysql.connector
from datetime import datetime, timedelta
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import inference module
try:
    from inference import AttendanceInference
    INFERENCE_AVAILABLE = True
except ImportError:
    print("⚠️ Warning: inference.py not found. Face recognition disabled.")
    INFERENCE_AVAILABLE = False

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'attendance_db')
}

class LiveAttendanceSystem:
    def __init__(self, camera_source=0, class_name="Default", save_interval=60):
        """
        Initialize live attendance system
        
        Args:
            camera_source: 0 for webcam, or RTSP URL for CCTV
            class_name: Name of the class/session
            save_interval: Seconds between attendance saves (default: 60)
        """
        self.camera_source = camera_source
        self.class_name = class_name
        self.save_interval = save_interval
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Initialize face recognition with AUTO-OPTIMIZED settings
        if INFERENCE_AVAILABLE:
            print("🔄 Loading face recognition model...")
            self.inference = AttendanceInference(
                model_path='models/face_recognizer.pkl',
                label_encoder_path='models/label_encoder.pkl',
                embeddings_path='models/embeddings.npy',
                labels_path='models/labels.npy',
                confidence_threshold=0.75  # 75% minimum for attendance (prevents false positives)
            )
            
            # AUTO-DETECT: GPU vs CPU optimization
            import platform
            system = platform.system()
            machine = platform.machine()
            
            # Check for GPU availability
            try:
                import torch
                has_cuda = torch.cuda.is_available()
                has_mps = hasattr(torch.backends, 'mps') and torch.backends.mps.is_available()
            except:
                has_cuda = False
                has_mps = False
            
            # Optimal settings based on hardware
            if has_cuda:
                # NVIDIA GPU detected
                ctx_id = 0
                det_size = (640, 640)  # High quality for GPU
                process_interval = 3  # Process every 3rd frame (10 FPS on 30 FPS stream)
                print("✅ NVIDIA GPU detected - Ultra performance mode")
            elif has_mps or (system == "Darwin" and "arm" in machine.lower()):
                # Apple Silicon (M1/M2/M3) detected
                ctx_id = 0  # Use GPU
                det_size = (512, 512)  # Balanced for Apple Silicon
                process_interval = 2  # Process every 2nd frame (15 FPS on 30 FPS stream)
                print("✅ Apple Silicon detected - High performance mode")
            else:
                # CPU only (Intel/AMD)
                ctx_id = -1
                det_size = (256, 256)  # Smaller for CPU
                process_interval = 10  # Process every 10th frame (3 FPS on 30 FPS stream)
                print("✅ CPU mode - Optimized for efficiency")
            
            # Apply settings
            self.inference.app.prepare(ctx_id=ctx_id, det_size=det_size)
            self.process_interval = process_interval
            
            print(f"   • Detection size: {det_size}")
            print(f"   • Processing: Every {process_interval} frames")
            print(f"   • Context ID: {ctx_id} ({'GPU' if ctx_id >= 0 else 'CPU'})")
        else:
            self.inference = None
            self.process_interval = 10
            print("⚠️ Running without face recognition")
        
        # Tracking variables
        self.present_students = set()  # For database saving (session accumulation)
        self.currently_visible = {}  # For live display {name: (confidence, time)}
        self.last_seen = {}  # Track when each student was last detected
        self.student_confidence = {}  # Track confidence scores
        self.cooldown_period = 300  # 5 minutes cooldown for database
        self.visibility_timeout = 3.0  # 3 seconds to consider someone "currently visible"
        
        # Database connection
        self.db = None
        self.connect_db()
    
    def connect_db(self):
        """Connect to MySQL database"""
        try:
            self.db = mysql.connector.connect(**DB_CONFIG)
            print("✅ Connected to database")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            self.db = None
    
    def save_attendance(self):
        """Save current attendance to database"""
        if not self.db or not self.db.is_connected():
            print("⚠️ Database not connected, attempting reconnect...")
            self.connect_db()
            if not self.db:
                return
        
        cursor = self.db.cursor()
        timestamp = datetime.now()
        
        try:
            # Get all students from database
            cursor.execute("SELECT student_id, name FROM students")
            all_students = cursor.fetchall()
            
            saved_count = 0
            for student_id, student_name in all_students:
                # Determine status
                status = 'present' if student_name in self.present_students else 'absent'
                
                # Get CURRENT confidence from currently_visible or cached confidence
                confidence = None
                if student_name in self.present_students:
                    # Try to get live confidence first, then fall back to cached
                    if student_name in self.currently_visible:
                        confidence = self.currently_visible[student_name][0]  # Live confidence
                    else:
                        confidence = self.student_confidence.get(student_name, 0.9)  # Cached
                
                # Insert into attendance_live table
                cursor.execute("""
                    INSERT INTO attendance_live 
                    (student_id, student_name, class_name, status, confidence, timestamp, source, session_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (student_id, student_name, self.class_name, status, confidence, 
                      timestamp, 'LIVE', self.session_id))
                saved_count += 1
            
            self.db.commit()
            print(f"💾 Saved attendance: {len(self.present_students)} present, "
                  f"{len(all_students) - len(self.present_students)} absent")
            
            # DON'T clear present students - keep accumulating during session
            # Only clear last_seen timestamps older than cooldown
            current_time = datetime.now()
            expired_students = [
                name for name, last_time in self.last_seen.items()
                if (current_time - last_time).total_seconds() > self.cooldown_period
            ]
            for name in expired_students:
                if name in self.present_students:
                    self.present_students.discard(name)
                del self.last_seen[name]
            
        except Exception as e:
            print(f"❌ Error saving attendance: {e}")
            self.db.rollback()
        finally:
            cursor.close()
    
    def process_frame(self, frame):
        """Process a single frame for face detection and recognition (OPTIMIZED)"""
        if not self.inference:
            return frame, []
        
        # OPTIMIZATION 1: Balanced resolution for quality and speed
        height, width = frame.shape[:2]
        # Downscale to 640px for better text quality (was 480px)
        if width > 640:
            scale = 640 / width
            frame_resized = cv2.resize(frame, (640, int(height * scale)), interpolation=cv2.INTER_LINEAR)
        else:
            frame_resized = frame
        
        # Detect faces
        try:
            faces = self.inference.app.get(frame_resized)
        except Exception as e:
            print(f"⚠️ Detection error: {e}")
            return frame, []
        
        detections = []
        current_time = datetime.now()
        
        # OPTIMIZATION 2: Process only first 2 faces for CPU efficiency
        for face in faces[:2]:
            # Get embedding
            embedding = face.embedding.reshape(1, -1)
            
            # Recognize
            if self.inference.classifier and self.inference.label_encoder:
                proba = self.inference.classifier.predict_proba(embedding)[0]
                max_proba = np.max(proba)
                pred_idx = np.argmax(proba)
                
                # Determine label and status
                if max_proba >= self.inference.confidence_threshold:
                    # HIGH CONFIDENCE - Known student
                    label = self.inference.label_encoder.inverse_transform([pred_idx])[0]
                    is_known = True
                    
                    # Update currently visible (always update, no cooldown for display)
                    self.currently_visible[label] = (float(max_proba), current_time)
                    
                    # Check cooldown for database accumulation only
                    if label not in self.last_seen or \
                       (current_time - self.last_seen[label]).total_seconds() >= self.cooldown_period:
                        # Add to present students for database
                        self.present_students.add(label)
                        self.last_seen[label] = current_time
                        
                        # Store confidence for database
                        if label not in self.student_confidence or max_proba > self.student_confidence[label]:
                            self.student_confidence[label] = float(max_proba)
                    
                    detections.append({
                        'bbox': face.bbox,
                        'label': label,
                        'confidence': max_proba,
                        'landmarks': face.kps if hasattr(face, 'kps') else None,
                        'is_known': True
                    })
                    
                elif max_proba >= 0.50:
                    # MEDIUM CONFIDENCE (50-75%) - Unknown person (possible false match)
                    predicted_name = self.inference.label_encoder.inverse_transform([pred_idx])[0]
                    label = f"Unknown ({predicted_name}?)"
                    
                    # Don't add to attendance, just show on screen
                    detections.append({
                        'bbox': face.bbox,
                        'label': label,
                        'confidence': max_proba,
                        'landmarks': face.kps if hasattr(face, 'kps') else None,
                        'is_known': False
                    })
                    
                else:
                    # LOW CONFIDENCE (<50%) - Definitely unknown
                    label = "Unknown"
                    
                    # Don't add to attendance, just show on screen
                    detections.append({
                        'bbox': face.bbox,
                        'label': label,
                        'confidence': max_proba,
                        'landmarks': face.kps if hasattr(face, 'kps') else None,
                        'is_known': False
                    })
        
        return frame_resized, detections
    
    def draw_detections(self, frame, detections, frame_count=0):
        """Draw bounding boxes, labels, and face landmarks on frame"""
        for det in detections:
            bbox = det['bbox'].astype(int)
            label = det['label']
            confidence = det['confidence']
            is_known = det.get('is_known', True)
            
            # Color coding: Green for known, Red for unknown
            if is_known:
                color = (0, 255, 0)  # Green for recognized students
            else:
                color = (0, 0, 255)  # Red for unknown faces
            thickness = 1  # Thin line
            
            # Simple clean bounding box (thin)
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
            
            # Simple corner markers (small and clean)
            corner_length = 15
            # Top-left
            cv2.line(frame, (bbox[0], bbox[1]), (bbox[0] + corner_length, bbox[1]), color, thickness)
            cv2.line(frame, (bbox[0], bbox[1]), (bbox[0], bbox[1] + corner_length), color, thickness)
            # Top-right
            cv2.line(frame, (bbox[2], bbox[1]), (bbox[2] - corner_length, bbox[1]), color, thickness)
            cv2.line(frame, (bbox[2], bbox[1]), (bbox[2], bbox[1] + corner_length), color, thickness)
            # Bottom-left
            cv2.line(frame, (bbox[0], bbox[3]), (bbox[0] + corner_length, bbox[3]), color, thickness)
            cv2.line(frame, (bbox[0], bbox[3]), (bbox[0], bbox[3] - corner_length), color, thickness)
            # Bottom-right
            cv2.line(frame, (bbox[2], bbox[3]), (bbox[2] - corner_length, bbox[3]), color, thickness)
            cv2.line(frame, (bbox[2], bbox[3]), (bbox[2], bbox[3] - corner_length), color, thickness)
            
            # Simple facial landmarks (just dots, no mesh)
            if 'landmarks' in det and det['landmarks'] is not None:
                landmarks = det['landmarks'].astype(int)
                # Draw simple landmark points
                for point in landmarks:
                    cv2.circle(frame, tuple(point), 2, (255, 0, 255), -1)
            
            # Draw label background
            text = f"{label} ({confidence:.0%})"
            if not is_known:
                text = f"{label} - NOT ENROLLED"
            
            (text_width, text_height), baseline = cv2.getTextSize(
                text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            
            # Background rectangle for text
            cv2.rectangle(
                frame,
                (bbox[0], bbox[1] - text_height - 10),
                (bbox[0] + text_width + 10, bbox[1]),
                color,
                -1
            )
            
            # Draw text (white for visibility, thin)
            cv2.putText(
                frame, text,
                (bbox[0] + 5, bbox[1] - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )
        
        return frame
    
    def run(self):
        """Main loop for live attendance system - AUTO-OPTIMIZED"""
        # Initialize camera
        print(f"🎥 Opening camera: {self.camera_source}")
        cap = cv2.VideoCapture(self.camera_source)
        
        if not cap.isOpened():
            print("❌ Failed to open camera!")
            return
        
        # PERFORMANCE BOOST: Configure camera for optimal streaming
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer lag
        cap.set(cv2.CAP_PROP_FPS, 30)  # Request 30 FPS
        
        # Set window to fullscreen
        cv2.namedWindow("Live Attendance System", cv2.WINDOW_NORMAL)
        cv2.setWindowProperty("Live Attendance System", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        
        print("✅ Camera opened successfully")
        print(f"📝 Class: {self.class_name}")
        print(f"🕒 Saving attendance every {self.save_interval} seconds")
        print("Press 'q' to quit, 'f' to toggle fullscreen")
        print("-" * 50)
        
        next_save_time = datetime.now() + timedelta(seconds=self.save_interval)
        frame_count = 0
        last_detections = []  # Cache last detections for display
        last_processed_frame = None  # Cache processed frame
        last_detection_time = datetime.now()
        detection_timeout = 2.0  # Clear detections after 2 seconds of no faces
        
        # FPS tracking
        import time
        fps_start_time = time.time()
        fps_frame_count = 0
        current_fps = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("⚠️ Failed to read frame")
                    break
                
                frame_count += 1
                fps_frame_count += 1
                current_time = datetime.now()
                
                # Calculate FPS every second
                if time.time() - fps_start_time >= 1.0:
                    current_fps = fps_frame_count
                    fps_frame_count = 0
                    fps_start_time = time.time()
                
                # ADAPTIVE PROCESSING: Use hardware-specific interval
                if frame_count % self.process_interval == 0:
                    # Process frame for face detection
                    frame_processed, detections = self.process_frame(frame)
                    
                    # Cache results
                    last_detections = detections
                    last_processed_frame = frame_processed.copy()
                    if len(detections) > 0:
                        last_detection_time = current_time
                    
                    # Draw detections on processed frame
                    display_frame = self.draw_detections(last_processed_frame, last_detections, frame_count)
                else:
                    # SMOOTH DISPLAY: Use cached processed frame
                    if last_processed_frame is not None:
                        display_frame = last_processed_frame.copy()
                    else:
                        # Quick resize for first few frames
                        height, width = frame.shape[:2]
                        if width > 640:
                            scale = 640 / width
                            display_frame = cv2.resize(frame, (640, int(height * scale)), 
                                                      interpolation=cv2.INTER_NEAREST)
                        else:
                            display_frame = frame
                    
                    # Check if detections are stale
                    time_since_detection = (current_time - last_detection_time).total_seconds()
                    if time_since_detection > detection_timeout:
                        last_detections = []  # Clear stale detections
                    
                    # Draw cached detections
                    display_frame = self.draw_detections(display_frame, last_detections, frame_count)
                
                # Clean up stale visibility data (lightweight operation)
                if frame_count % 30 == 0:  # Only every 30 frames to reduce overhead
                    expired_visible = [
                        name for name, (conf, last_time) in self.currently_visible.items()
                        if (current_time - last_time).total_seconds() > self.visibility_timeout
                    ]
                    for name in expired_visible:
                        del self.currently_visible[name]
                
                # OPTIMIZED UI: Draw info panel (minimal overhead)
                time_until_save = (next_save_time - current_time).total_seconds()
                panel_width = 200
                panel_x = display_frame.shape[1] - panel_width - 10
                panel_y = 10
                currently_visible_count = len(self.currently_visible)
                
                # Semi-transparent background (pre-computed)
                overlay = display_frame.copy()
                cv2.rectangle(overlay, (panel_x, panel_y), 
                             (display_frame.shape[1] - 10, panel_y + 145), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.7, display_frame, 0.3, 0, display_frame)
                
                # Compact info items
                info_items = [
                    (self.class_name, (0, 255, 255)),
                    (f"Present: {len(self.present_students)}", (0, 255, 0)),
                    (f"Visible: {currently_visible_count}", (255, 100, 255)),
                    (f"Save: {int(time_until_save)}s", (255, 255, 0)),
                    (f"FPS: {current_fps}", (255, 255, 255)),
                ]
                
                y_offset = panel_y + 25
                for text, color in info_items:
                    cv2.putText(display_frame, text, (panel_x + 10, y_offset),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)
                    y_offset += 25
                
                # CRITICAL: Show frame immediately with minimal wait
                try:
                    cv2.imshow("Live Attendance System", display_frame)
                except Exception as e:
                    if frame_count % 30 == 0:
                        print(f"📊 Present: {len(self.present_students)}, FPS: {current_fps}")
                
                # Check if it's time to save
                if current_time >= next_save_time:
                    self.save_attendance()
                    next_save_time = current_time + timedelta(seconds=self.save_interval)
                
                # Check for keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("\n👋 Exiting...")
                    break
                elif key == ord('f'):
                    # Toggle fullscreen
                    current_prop = cv2.getWindowProperty("Live Attendance System", cv2.WND_PROP_FULLSCREEN)
                    if current_prop == cv2.WINDOW_FULLSCREEN:
                        cv2.setWindowProperty("Live Attendance System", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
                    else:
                        cv2.setWindowProperty("Live Attendance System", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        
        except KeyboardInterrupt:
            print("\n👋 Interrupted by user")
        
        finally:
            # Save final attendance
            if len(self.present_students) > 0:
                print("💾 Saving final attendance...")
                self.save_attendance()
            
            # Cleanup
            cap.release()
            cv2.destroyAllWindows()
            if self.db:
                self.db.close()
            print("✅ Cleanup complete")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Live Attendance System')
    parser.add_argument('--camera', type=str, default='0',
                       help='Camera source (0 for webcam, or RTSP URL)')
    parser.add_argument('--class', dest='class_name', type=str, default='Default',
                       help='Class name')
    parser.add_argument('--interval', type=int, default=60,
                       help='Save interval in seconds (default: 60)')
    
    args = parser.parse_args()
    
    # Convert camera to int if it's a number
    try:
        camera_source = int(args.camera)
    except ValueError:
        camera_source = args.camera
    
    # Create and run system
    system = LiveAttendanceSystem(
        camera_source=camera_source,
        class_name=args.class_name,
        save_interval=args.interval
    )
    
    system.run()

if __name__ == '__main__':
    main()
