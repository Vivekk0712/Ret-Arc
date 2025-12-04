# Complete Installation Guide

## 📋 Prerequisites

### Required Software:
- **Python 3.10 or 3.11** (3.12 has compatibility issues)
- **Node.js 16+** and npm
- **MySQL 8.0+**
- **Git** (optional)

### System Requirements:
- **OS:** Windows 10/11, Linux, or macOS
- **RAM:** 8GB minimum, 16GB recommended
- **Storage:** 5GB free space
- **Camera:** Webcam or CCTV (for live attendance)

---

## 🚀 Step-by-Step Installation

### 1. Clone or Download Project

```bash
# If using Git
git clone <repository-url>
cd face-recognition-attendance

# Or download and extract ZIP
```

### 2. Backend Setup

#### A. Create Virtual Environment

**Windows:**
```cmd
cd backend
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
```

#### B. Install Python Dependencies

**Option 1: Automated (Recommended)**
```cmd
# Windows
install.cmd

# Linux/Mac
chmod +x install.sh
./install.sh
```

**Option 2: Manual**
```bash
# Upgrade pip first
python -m pip install --upgrade pip setuptools wheel

# Install all dependencies
pip install -r requirements.txt

# If InsightFace fails, try:
pip install insightface --no-build-isolation
```

#### C. Configure Environment

Create `.env` file in `backend/` folder:

```bash
# Copy example
cp .env.example .env

# Edit with your settings
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=attendance_db
```

#### D. Create Required Folders

**Windows:**
```powershell
New-Item -ItemType Directory -Path ..\dataset\raw, ..\dataset\aligned, ..\dataset\aligned_complete, ..\models, ..\uploads
```

**Linux/Mac:**
```bash
mkdir -p ../dataset/{raw,aligned,aligned_complete} ../models ../uploads
```

### 3. Database Setup

#### A. Start MySQL

**Windows:**
```cmd
# Start MySQL service
net start MySQL80
```

**Linux:**
```bash
sudo systemctl start mysql
```

**Mac:**
```bash
brew services start mysql
```

#### B. Create Database

**Option 1: Command Line**
```bash
mysql -u root -p < database.sql
```

**Option 2: MySQL Workbench**
1. Open MySQL Workbench
2. Connect to your server
3. File → Run SQL Script
4. Select `backend/database.sql`
5. Execute

**Option 3: Manual**
```sql
mysql -u root -p

CREATE DATABASE attendance_db;
USE attendance_db;
SOURCE backend/database.sql;
```

#### C. Verify Database

```sql
USE attendance_db;
SHOW TABLES;
-- Should show: students, embeddings, attendance, jobs, attendance_live
```

### 4. Frontend Setup

#### A. Install Node Dependencies

```bash
cd frontend
npm install
```

If you encounter errors:
```bash
# Clear cache and retry
rm -rf node_modules package-lock.json
npm cache clean --force
npm install
```

#### B. Configure API URL (Optional)

Create `frontend/.env.local`:
```
REACT_APP_API_URL=http://localhost:5000/api
```

### 5. Verify Installation

#### A. Check Backend

```bash
cd backend
python check_setup.py
```

Should show:
- ✓ All required directories exist
- ✓ Database connection successful
- ✓ Models directory ready

#### B. Test Backend Server

```bash
python app.py
```

Visit: http://localhost:5000/api/health

Should return:
```json
{
  "status": "ok",
  "message": "Backend is running",
  "model_trained": false
}
```

#### C. Test Frontend

```bash
cd frontend
npm start
```

Visit: http://localhost:3000

Should see the application interface.

---

## 📦 Package Details

### Backend Dependencies:

| Package | Version | Purpose |
|---------|---------|---------|
| **Flask** | 3.0.0 | Web framework |
| **flask-cors** | 4.0.0 | CORS support |
| **mysql-connector-python** | 9.1.0 | MySQL database |
| **opencv-python** | 4.10.0.84 | Computer vision |
| **numpy** | 1.26.4 | Numerical computing |
| **scikit-learn** | 1.5.2 | Machine learning |
| **insightface** | latest | Face recognition |
| **onnxruntime** | 1.19.2 | Model inference |
| **albumentations** | 1.4.0 | Image augmentation |
| **Pillow** | 10.4.0 | Image processing |
| **pandas** | 2.1.4 | Data manipulation |
| **tqdm** | 4.66.1 | Progress bars |
| **python-dotenv** | 1.0.0 | Environment variables |
| **streamlit** | 1.29.0 | Augmentation UI |

### Frontend Dependencies:

| Package | Version | Purpose |
|---------|---------|---------|
| **react** | 18.2.0 | UI framework |
| **react-dom** | 18.2.0 | React DOM |
| **axios** | 1.6.0 | HTTP client |
| **react-scripts** | 5.0.1 | Build tools |

---

## 🔧 Troubleshooting

### Python 3.12 Issues

**Problem:** `ModuleNotFoundError: No module named 'distutils'`

**Solution:**
```bash
# Option 1: Install setuptools
pip install setuptools

# Option 2: Downgrade to Python 3.11
# Uninstall Python 3.12
# Install Python 3.11 from python.org
# Recreate virtual environment
```

### InsightFace Installation Fails

**Problem:** Build errors or missing dependencies

**Solutions:**
```bash
# Try 1: No build isolation
pip install insightface --no-build-isolation

# Try 2: Install dependencies first
pip install numpy opencv-python onnxruntime
pip install insightface

# Try 3: Use conda (if available)
conda install -c conda-forge insightface
```

### MySQL Connection Failed

**Problem:** Can't connect to database

**Solutions:**
1. Check MySQL is running:
   ```bash
   # Windows
   net start MySQL80
   
   # Linux
   sudo systemctl status mysql
   ```

2. Verify credentials in `.env`

3. Test connection:
   ```bash
   mysql -u root -p
   ```

4. Check firewall settings

### Port Already in Use

**Problem:** Port 5000 or 3000 already in use

**Solutions:**

**Backend (Port 5000):**
```bash
# Windows - Find and kill process
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:5000 | xargs kill -9

# Or change port in app.py
app.run(port=5001)
```

**Frontend (Port 3000):**
```bash
# Set different port
PORT=3001 npm start
```

### Camera Not Working

**Problem:** Live attendance can't access camera

**Solutions:**
1. Check camera permissions
2. Try different camera index:
   ```bash
   python live_attendance.py --camera 1
   ```
3. Test camera:
   ```python
   import cv2
   cap = cv2.VideoCapture(0)
   print("OK" if cap.isOpened() else "FAIL")
   ```

### Frontend Build Errors

**Problem:** npm install fails

**Solutions:**
```bash
# Clear everything
rm -rf node_modules package-lock.json
npm cache clean --force

# Use legacy peer deps
npm install --legacy-peer-deps

# Or use yarn
npm install -g yarn
yarn install
```

---

## 📝 Post-Installation Steps

### 1. Generate Training Data

```bash
# Option A: Use augmentation studio
streamlit run face_augmentation_studio.py

# Option B: Use command line
cd backend
python augment_complete.py
```

### 2. Train Model

```bash
cd backend
python train.py
```

### 3. Register Students

1. Open http://localhost:3000
2. Go to "Manage Students" tab
3. Add students with IDs and names

### 4. Test System

**Static Images:**
1. Go to "Upload Images" tab
2. Upload classroom photos
3. View results

**Live Attendance:**
```bash
cd backend
python live_attendance.py --class "Test Class"
```

---

## 🎯 Quick Start Commands

### Daily Usage:

**Terminal 1 - Backend:**
```bash
cd backend
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm start
```

**Terminal 3 - Live Attendance (Optional):**
```bash
cd backend
venv\Scripts\activate
python live_attendance.py --class "Your Class"
```

---

## 📊 Verification Checklist

Before using the system, verify:

- [ ] Python 3.10/3.11 installed
- [ ] Virtual environment created and activated
- [ ] All pip packages installed successfully
- [ ] MySQL running and database created
- [ ] `.env` file configured
- [ ] Required folders created
- [ ] Node.js and npm installed
- [ ] Frontend dependencies installed
- [ ] Backend starts without errors (port 5000)
- [ ] Frontend starts without errors (port 3000)
- [ ] Can access http://localhost:3000
- [ ] Database connection works
- [ ] Camera accessible (for live attendance)

---

## 🆘 Getting Help

### Check Logs:

**Backend:**
- Terminal output where `python app.py` is running
- Check for error messages

**Frontend:**
- Browser console (F12)
- Terminal output where `npm start` is running

**Database:**
```sql
-- Check tables
SHOW TABLES;

-- Check students
SELECT * FROM students;

-- Check attendance
SELECT * FROM attendance LIMIT 10;
```

### Common Issues:

1. **"No module named 'X'"** → Install missing package: `pip install X`
2. **"Database connection failed"** → Check MySQL and `.env`
3. **"Port already in use"** → Kill process or change port
4. **"Camera not found"** → Check permissions and camera index
5. **"Model not trained"** → Run `python train.py`

---

## 🎉 Success!

If everything is working:
- ✅ Backend running on http://localhost:5000
- ✅ Frontend running on http://localhost:3000
- ✅ Database connected
- ✅ Can add students
- ✅ Can upload images
- ✅ Can view attendance

**You're ready to use the system!** 🚀

---

## 📚 Next Steps

1. Read `README.md` for feature overview
2. Check `LIVE_ATTENDANCE_GUIDE.md` for live system
3. See `AUGMENTATION_STUDIO_GUIDE.md` for data generation
4. Review `QUICK_REFERENCE.md` for commands

**Need more help?** Check the documentation files in the project root.
