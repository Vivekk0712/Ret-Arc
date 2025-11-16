# Quick Setup Guide

## Prerequisites

- Python 3.8+
- Node.js 16+
- MySQL 8.0+
- Git

## Step-by-Step Setup

### 1. Clone and Navigate

```cmd
cd face-recognition-attendance
```

### 2. MySQL Database Setup

Open MySQL command line or MySQL Workbench:

```sql
CREATE DATABASE attendance_db;
USE attendance_db;
SOURCE backend/database.sql;
```

Or using command line:
```cmd
mysql -u root -p < backend\database.sql
```

### 3. Backend Setup

```cmd
cd backend
python -m venv venv
venv\Scripts\activate
```

**Option A: Automated Install (Recommended)**
```cmd
install.cmd
```

**Option B: Manual Install**
```cmd
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
pip install insightface
```

**If InsightFace fails (Python 3.12 issue):**
```cmd
pip install git+https://github.com/deepinsight/insightface.git@master
```

Create `.env` file in `backend/` folder:
```
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=attendance_db
```

Create required folders:
```powershell
New-Item -ItemType Directory -Path uploads, models, dataset, dataset\raw, dataset\aligned, dataset\augmented
```

Or create them individually:
```powershell
mkdir uploads
mkdir models
mkdir dataset
mkdir dataset\raw
mkdir dataset\aligned
mkdir dataset\augmented
```

### 4. Frontend Setup

Open a new terminal:

```cmd
cd frontend
npm install
```

### 5. Start the Application

Terminal 1 (Backend):
```cmd
cd backend
venv\Scripts\activate
python app.py
```

Terminal 2 (Frontend):
```cmd
cd frontend
npm start
```

Terminal 3 (Optional - Dataset Augmentation Tool):
```cmd
streamlit run student_face_augment_app.py
```

### 6. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- Augmentation Tool: http://localhost:8501

## First Time Usage

### Prepare Training Data

1. Collect 3-5 clear face images per student
2. Run augmentation tool: `streamlit run student_face_augment_app.py`
3. Upload images and download augmented dataset
4. Place augmented images in `dataset/aligned/<student_name>/`

### Train the Model

```cmd
cd backend
python train.py
```

This creates:
- `models/face_recognizer.pkl`
- `models/label_encoder.pkl`

### Register Students

1. Open http://localhost:3000
2. Go to "Manage Students"
3. Add each student with ID and Name

### Mark Attendance

1. Go to "Upload Images"
2. Upload 2-5 classroom photos
3. Enter class name and date
4. Click "Upload & Process"

## Troubleshooting

### "No module named 'distutils'" error (Python 3.12)
This is a known issue with Python 3.12. Solutions:

1. **Install setuptools first:**
   ```cmd
   pip install setuptools
   pip install -r requirements.txt
   ```

2. **Use the automated installer:**
   ```cmd
   install.cmd
   ```

3. **Downgrade to Python 3.11:**
   - Uninstall Python 3.12
   - Install Python 3.11 from python.org
   - Recreate venv and reinstall

### InsightFace installation fails
```cmd
pip install git+https://github.com/deepinsight/insightface.git@master
```

Or install without build isolation:
```cmd
pip install insightface --no-build-isolation
```

### Backend won't start
- Check if port 5000 is available
- Verify MySQL is running
- Check `.env` credentials

### Frontend won't start
- Delete `node_modules` and run `npm install` again
- Check if port 3000 is available

### Database connection error
- Verify MySQL service is running
- Check username/password in `.env`
- Ensure database `attendance_db` exists

### Face detection not working
- Ensure InsightFace models are downloaded (happens automatically on first run)
- Check image quality and lighting
- Verify images contain visible faces

## Next Steps

1. Test with sample images
2. Adjust confidence thresholds in `backend/config.py`
3. Add more students and training data
4. Monitor accuracy and retrain as needed

## Support

For issues, check:
- README.md for detailed documentation
- architecture (1).md for system design
- Backend logs for error messages
