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
        """
        FIXED: Separates AI processing (low res) from Display (high res)
        """
        if not self.inference:
            return frame, []
        
        # 1. Keep original dimensions
        orig_h, orig_w = frame.shape[:2]
        
        # 2. Create a small copy ONLY for the AI to look at
        target_width = 640
        if orig_w > target_width:
            scale = target_width / orig_w
            frame_for_ai = cv2.resize(frame, (target_width, int(orig_h * scale)), interpolation=cv2.INTER_LINEAR)
        else:
            scale = 1.0
            frame_for_ai = frame
        
        # Detect faces on the SMALL image
        try:
            faces = self.inference.app.get(frame_for_ai)
        except Exception as e:
            print(f"⚠️ Detection error: {e}")
            return frame, []
        
        detections = []
        current_time = datetime.now()
        
        # OPTIMIZATION: Process faces
        for face in faces[:2]: # Limit to 2 faces for speed
            # Get embedding
            embedding = face.embedding.reshape(1, -1)
            
            # Recognize
            if self.inference.classifier and self.inference.label_encoder:
                proba = self.inference.classifier.predict_proba(embedding)[0]
                max_proba = np.max(proba)
                pred_idx = np.argmax(proba)
                
                # Logic for Known/Unknown (same as before)
                if max_proba >= self.inference.confidence_threshold:
                    label = self.inference.label_encoder.inverse_transform([pred_idx])[0]
                    is_known = True
                    self.currently_visible[label] = (float(max_proba), current_time)
                    
                    if label not in self.last_seen or \
                       (current_time - self.last_seen[label]).total_seconds() >= self.cooldown_period:
                        self.present_students.add(label)
                        self.last_seen[label] = current_time
                        if label not in self.student_confidence or max_proba > self.student_confidence[label]:
                            self.student_confidence[label] = float(max_proba)
                elif max_proba >= 0.50:
                    predicted_name = self.inference.label_encoder.inverse_transform([pred_idx])[0]
                    label = f"Unknown ({predicted_name}?)"
                    is_known = False
                else:
                    label = "Unknown"
                    is_known = False

                # --- CRITICAL FIX: SCALE BOXES BACK UP ---
                # The AI found the face on the small image. We must multiply coordinates
                # by (1 / scale) to make them fit the original big image.
                real_bbox = face.bbox / scale
                
                real_landmarks = None
                if hasattr(face, 'kps') and face.kps is not None:
                    real_landmarks = face.kps / scale

                detections.append({
                    'bbox': real_bbox,  # Use the SCALED UP bbox
                    'label': label,
                    'confidence': max_proba,
                    'landmarks': real_landmarks, # Use SCALED UP landmarks
                    'is_known': is_known
                })
        
        # Return the ORIGINAL high-quality frame, not the resized one
        return frame, detections
    
    def draw_detections(self, frame, detections, frame_count=0):
        """Draws bounding boxes and labels, auto-scaling for High-Res screens"""
        height, width = frame.shape[:2]
        
        # SMART SCALING: Calculate size multiplier based on screen width
        # 640px is our baseline. If screen is 1920px, scale is 3.0x
        scale = max(1.0, width / 640.0)
        
        # Apply scale to drawing parameters
        thickness = max(1, int(2 * scale))
        corner_len = int(15 * scale)
        font_scale = 0.5 * scale
        font_thick = max(1, int(1 * scale))
        
        for det in detections:
            bbox = det['bbox'].astype(int)
            label = det['label']
            confidence = det['confidence']
            is_known = det.get('is_known', True)
            
            # Color: Green (Known) vs Red (Unknown)
            color = (0, 255, 0) if is_known else (0, 0, 255)
            
            # 1. Draw Box (Scalable)
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
            
            # 2. Draw Fancy Corners
            # Top-Left
            cv2.line(frame, (bbox[0], bbox[1]), (bbox[0] + corner_len, bbox[1]), color, thickness)
            cv2.line(frame, (bbox[0], bbox[1]), (bbox[0], bbox[1] + corner_len), color, thickness)
            # Top-Right
            cv2.line(frame, (bbox[2], bbox[1]), (bbox[2] - corner_len, bbox[1]), color, thickness)
            cv2.line(frame, (bbox[2], bbox[1]), (bbox[2], bbox[1] + corner_len), color, thickness)
            # Bottom-Left
            cv2.line(frame, (bbox[0], bbox[3]), (bbox[0] + corner_len, bbox[3]), color, thickness)
            cv2.line(frame, (bbox[0], bbox[3]), (bbox[0], bbox[3] - corner_len), color, thickness)
            # Bottom-Right
            cv2.line(frame, (bbox[2], bbox[3]), (bbox[2] - corner_len, bbox[3]), color, thickness)
            cv2.line(frame, (bbox[2], bbox[3]), (bbox[2], bbox[3] - corner_len), color, thickness)
            
            # 3. Draw Text Label
            text = f"{label} ({confidence:.0%})"
            if not is_known:
                text = f"{label}"
            
            (text_w, text_h), baseline = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thick)
            
            # Text Background
            cv2.rectangle(
                frame,
                (bbox[0], bbox[1] - text_h - int(10*scale)),
                (bbox[0] + text_w + int(10*scale), bbox[1]),
                color,
                -1
            )
            
            # Text Itself
            cv2.putText(
                frame, text,
                (bbox[0] + int(5*scale), bbox[1] - int(5*scale)),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                (255, 255, 255),
                font_thick
            )
        
        return frame
    
    def run(self):
        """
        Final Stable Version: High-Res Camera + Smooth Video + Auto-Sizing Text
        """
        import threading
        import time

        # 1. Setup Camera (High Quality)
        print(f"🎥 Opening camera: {self.camera_source}")
        cap = cv2.VideoCapture(self.camera_source, cv2.CAP_DSHOW) 
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        if not cap.isOpened():
            cap = cv2.VideoCapture(self.camera_source)

        # 2. Setup Threading
        self.latest_frame = None
        self.latest_detections = []
        self.thread_running = True
        self.lock = threading.Lock()

        # 3. AI Worker (Runs in background)
        def ai_worker():
            while self.thread_running:
                if self.latest_frame is not None:
                    with self.lock:
                        frame_for_ai = self.latest_frame.copy()
                    
                    # Run detection (ignoring return frame, keeping detections)
                    _, detections = self.process_frame(frame_for_ai)
                    self.latest_detections = detections
                else:
                    time.sleep(0.1)

        if self.inference:
            ai_thread = threading.Thread(target=ai_worker, daemon=True)
            ai_thread.start()
        
        # 4. Main Display Loop
        print("✅ Camera active. UI Auto-Scaling Enabled.")
        cv2.namedWindow("Live Attendance System", cv2.WINDOW_NORMAL)
        
        fps_start = time.time()
        frames = 0
        fps = 0
        next_save = datetime.now() + timedelta(seconds=self.save_interval)

        try:
            while True:
                # A. Read Frame
                ret, frame = cap.read()
                if not ret:
                    print("⚠️ Lost camera feed")
                    break
                frame = cv2.flip(frame, 1)
                # Share with AI
                with self.lock:
                    self.latest_frame = frame
                
                # B. Calculate FPS
                frames += 1
                if time.time() - fps_start >= 1.0:
                    fps = frames
                    frames = 0
                    fps_start = time.time()

                # C. Draw Boxes (Using your fixed draw_detections)
                display_frame = self.draw_detections(frame.copy(), self.latest_detections)

                # D. Draw Dashboard (CRASH PROOF VERSION)
                try:
                    h, w = display_frame.shape[:2]
                    
                    # 1. Calculate Scale (1920px -> 2.0x scale)
                    ui_scale = max(1.0, w / 1000.0)
                    
                    # 2. Calculate Dimensions (All integers!)
                    panel_w = int(280 * ui_scale)
                    panel_h = int(180 * ui_scale)
                    margin = int(20 * ui_scale)
                    font_scale = 0.7 * ui_scale
                    font_thick = max(1, int(2 * ui_scale))
                    line_space = int(35 * ui_scale)
                    
                    # 3. Draw Semi-Transparent Background
                    overlay = display_frame.copy()
                    cv2.rectangle(overlay, (margin, margin), 
                                 (margin + panel_w, margin + panel_h), (0, 0, 0), -1)
                    cv2.addWeighted(overlay, 0.6, display_frame, 0.4, 0, display_frame)
                    
                    # 4. Prepare Text
                    save_timer = int((next_save - datetime.now()).total_seconds())
                    lines = [
                        (f"FPS: {fps}", (255, 255, 255)),
                        (f"Class: {self.class_name}", (0, 255, 255)),
                        (f"Present: {len(self.present_students)}", (0, 255, 0)),
                        (f"Visible: {len(self.latest_detections)}", (255, 100, 255)),
                        (f"Save in: {save_timer}s", (100, 200, 255))
                    ]
                    
                    # 5. Draw Text
                    text_x = margin + int(15 * ui_scale)
                    text_y = margin + int(30 * ui_scale)
                    
                    for text, color in lines:
                        cv2.putText(display_frame, text, (text_x, text_y), 
                                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, font_thick)
                        text_y += line_space

                except Exception as e:
                    print(f"UI Error (Ignored): {e}")
                    # If UI fails, we still show the video!

                # E. Show Video
                cv2.imshow("Live Attendance System", display_frame)

                # F. Auto-Save Logic
                if datetime.now() >= next_save:
                    self.save_attendance()
                    next_save = datetime.now() + timedelta(seconds=self.save_interval)

                # G. Quit Key
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        finally:
            self.thread_running = False
            cap.release()
            cv2.destroyAllWindows()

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
