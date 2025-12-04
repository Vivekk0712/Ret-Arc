# Live Attendance System Guide

## 🎥 Real-Time Face Recognition from Webcam/CCTV

### Features:
- ✅ Real-time face detection and recognition
- ✅ Automatic attendance saving every 1 minute
- ✅ MySQL database integration
- ✅ Live dashboard with auto-refresh
- ✅ Session tracking and history
- ✅ 5-minute cooldown to prevent duplicate entries
- ✅ Support for webcam and CCTV (RTSP)

---

## 📋 Setup

### 1. Update Database

Run the updated database schema:

```bash
mysql -u root -p < backend/database.sql
```

Or manually add the table:

```sql
CREATE TABLE IF NOT EXISTS attendance_live (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id VARCHAR(50),
    student_name VARCHAR(100) NOT NULL,
    class_name VARCHAR(100),
    status ENUM('present', 'absent') DEFAULT 'present',
    confidence FLOAT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR(50) DEFAULT 'LIVE',
    session_id VARCHAR(100),
    INDEX idx_timestamp (timestamp),
    INDEX idx_session (session_id),
    INDEX idx_student (student_name),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE SET NULL
);
```

### 2. Ensure Model is Trained

Make sure you have trained the face recognition model:

```bash
cd backend
python train.py
```

---

## 🚀 Usage

### Start Live Attendance System

**Basic (Webcam):**
```bash
cd backend
python live_attendance.py --class "CS101"
```

**With Custom Settings:**
```bash
python live_attendance.py --class "Math-A" --interval 30
```

**With CCTV (RTSP):**
```bash
python live_attendance.py --camera "rtsp://user:pass@192.168.1.100:554/stream" --class "CS101"
```

### Command Line Options:

| Option | Description | Default |
|--------|-------------|---------|
| `--camera` | Camera source (0 for webcam, RTSP URL for CCTV) | 0 |
| `--class` | Class/session name | "Default" |
| `--interval` | Save interval in seconds | 60 |

---

## 📊 How It Works

### 1. Face Detection & Recognition

- Captures video frames continuously
- Detects faces using RetinaFace
- Recognizes students using trained ArcFace + SVM model
- Displays bounding boxes and names in real-time

### 2. Attendance Tracking

- Tracks present students in memory
- Applies 5-minute cooldown per student
- Prevents duplicate entries

### 3. Automatic Saving

Every 1 minute (or custom interval):
- Saves attendance to `attendance_live` table
- Marks detected students as "present"
- Marks all other students as "absent"
- Clears tracking and starts fresh

### 4. Session Management

- Each run gets a unique session ID (timestamp)
- All records tagged with session ID
- Easy to track and review sessions

---

## 🖥️ Frontend Dashboard

### Access Live Attendance Tab

1. Start backend: `python backend/app.py`
2. Start frontend: `cd frontend && npm start`
3. Open http://localhost:3000
4. Click "🔴 Live Attendance" tab

### Dashboard Features:

**Current Live Status:**
- Shows students detected in last 5 minutes
- Auto-refreshes every 5 seconds
- Displays confidence scores
- Beautiful gradient cards

**Sessions History:**
- Lists all past live sessions
- Shows session duration and record count
- Click to view detailed records

**Session Details:**
- Full attendance log for selected session
- Present/absent status
- Timestamps and confidence scores

---

## 📈 Example Workflow

### Scenario: Morning Class Attendance

```bash
# 1. Start live system at 9:00 AM
cd backend
python live_attendance.py --class "CS101-Morning" --interval 60

# 2. System runs for 1 hour
# - Saves attendance every 1 minute
# - Students walking in are automatically detected
# - Late arrivals are captured

# 3. Stop at 10:00 AM (press 'q')
# - Final attendance saved
# - Session complete

# 4. View results in dashboard
# - Open frontend
# - Go to Live Attendance tab
# - See complete session history
```

---

## 🎯 Best Practices

### Camera Placement:
- ✅ Position camera at entrance/door
- ✅ Ensure good lighting
- ✅ Face height: 1.5-2 meters from camera
- ✅ Distance: 2-5 meters optimal

### System Settings:
- ✅ Use 60-second interval for normal classes
- ✅ Use 30-second interval for high traffic
- ✅ Use 120-second interval for small groups

### Performance:
- ✅ Processes every 3rd frame for speed
- ✅ Resizes large frames automatically
- ✅ Works on CPU (GPU recommended for multiple cameras)

---

## 🔧 Troubleshooting

### Camera Not Opening:
```bash
# Test camera
python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'FAIL')"

# Try different camera index
python live_attendance.py --camera 1
```

### No Faces Detected:
- Check lighting conditions
- Ensure faces are visible and not too far
- Verify model is trained: `ls backend/models/`

### Database Connection Failed:
- Check MySQL is running
- Verify credentials in `backend/.env`
- Test connection: `mysql -u root -p`

### Low FPS:
- Reduce camera resolution
- Increase frame skip (edit `frame_count % 3`)
- Use GPU if available

---

## 🌟 Advanced Features

### Multiple Cameras:

Run multiple instances:

```bash
# Terminal 1: Front camera
python live_attendance.py --camera 0 --class "CS101-Front"

# Terminal 2: Back camera
python live_attendance.py --camera 1 --class "CS101-Back"
```

### CCTV Integration:

```bash
# Hikvision
python live_attendance.py --camera "rtsp://admin:password@192.168.1.64:554/Streaming/Channels/101"

# Dahua
python live_attendance.py --camera "rtsp://admin:password@192.168.1.108:554/cam/realmonitor?channel=1&subtype=0"

# Generic RTSP
python live_attendance.py --camera "rtsp://username:password@ip:port/stream"
```

### Custom Cooldown:

Edit `live_attendance.py`:
```python
self.cooldown_period = 600  # 10 minutes instead of 5
```

---

## 📊 Database Schema

### attendance_live Table:

| Column | Type | Description |
|--------|------|-------------|
| id | INT | Primary key |
| student_id | VARCHAR(50) | Student ID (FK) |
| student_name | VARCHAR(100) | Student name |
| class_name | VARCHAR(100) | Class/session name |
| status | ENUM | 'present' or 'absent' |
| confidence | FLOAT | Recognition confidence (0-1) |
| timestamp | TIMESTAMP | When recorded |
| source | VARCHAR(50) | Always 'LIVE' |
| session_id | VARCHAR(100) | Unique session identifier |

### Query Examples:

```sql
-- Get today's live attendance
SELECT * FROM attendance_live 
WHERE DATE(timestamp) = CURDATE() 
AND status = 'present';

-- Get session summary
SELECT session_id, class_name, 
       COUNT(*) as total,
       SUM(status='present') as present,
       SUM(status='absent') as absent
FROM attendance_live
GROUP BY session_id, class_name;

-- Get student attendance history
SELECT student_name, status, timestamp, class_name
FROM attendance_live
WHERE student_name = 'Vivek Kashyap'
ORDER BY timestamp DESC;
```

---

## 🎓 Summary

### What You Get:

✅ **Real-time attendance** from webcam/CCTV
✅ **Automatic saving** every 1 minute
✅ **Live dashboard** with auto-refresh
✅ **Session tracking** and history
✅ **MySQL integration** with existing system
✅ **Production-ready** code

### Quick Start:

```bash
# 1. Update database
mysql -u root -p < backend/database.sql

# 2. Start live system
cd backend
python live_attendance.py --class "Your Class"

# 3. View dashboard
# Open http://localhost:3000
# Click "🔴 Live Attendance" tab
```

**That's it! Your live attendance system is ready!** 🚀
