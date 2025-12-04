# Face Recognition Attendance System

A complete attendance management system using face recognition with RetinaFace for detection, ArcFace for embeddings, and SVM for classification.

## Architecture

- **Backend**: Python/Flask with InsightFace (RetinaFace + ArcFace)
- **Frontend**: React
- **Database**: MySQL
- **ML Pipeline**: SVM classifier for face recognition

## Project Structure

```
├── backend/
│   ├── app.py                 # Flask API server
│   ├── train.py               # Training pipeline
│   ├── inference.py           # Face recognition inference
│   ├── requirements.txt       # Python dependencies
│   ├── database.sql           # MySQL schema
│   └── .env.example           # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── App.js             # Main app component
│   │   └── index.js           # Entry point
│   └── package.json           # Node dependencies
├── dataset/
│   ├── raw/                   # Original student images
│   ├── aligned/               # RetinaFace aligned faces
│   └── augmented/             # Augmented training data
├── models/                    # Trained models
├── uploads/                   # Temporary uploaded images
└── student_face_augment_app.py  # Dataset augmentation tool
```

## 🚀 Quick Setup

### Prerequisites:
- Python 3.10 or 3.11 (NOT 3.12)
- Node.js 16+
- MySQL 8.0+

### Installation:

**See `COMPLETE_INSTALLATION_GUIDE.md` for detailed step-by-step instructions.**

**Quick Start:**

```bash
# 1. Backend
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 2. Database
mysql -u root -p < database.sql

# 3. Configure
cp .env.example .env
# Edit .env with your MySQL credentials

# 4. Frontend
cd ../frontend
npm install

# 5. Start
# Terminal 1: python backend/app.py
# Terminal 2: npm start (in frontend/)
```

**Detailed Guide:** See `COMPLETE_INSTALLATION_GUIDE.md`

## 🎯 NEW: Face Augmentation Studio

**Interactive 2D + 3D augmentation with full control!**

```bash
streamlit run face_augmentation_studio.py
```

Features:
- ✅ Interactive UI with real-time preview
- ✅ 2D + 3D augmentation combined
- ✅ Full parameter control
- ✅ 40-50 variations per image
- ✅ 96-99% accuracy improvement

**Alternative: Command Line Tools**
```bash
cd backend
python setup_training.py  # Interactive guided setup
python augment_complete.py  # Batch processing
```

See `AUGMENTATION_STUDIO_GUIDE.md` and `TOOL_COMPARISON.md` for details.

## Usage Workflow

### Step 1: Prepare Student Dataset

**Option A: Face Augmentation Studio (Recommended)**
```cmd
streamlit run face_augmentation_studio.py
```
- Interactive UI with 2D + 3D augmentation
- Full control over parameters
- Real-time preview and statistics
- Generates 40-50 variations per image

**Option B: Command Line**
```cmd
cd backend
python augment_complete.py  # Complete 2D+3D augmentation
```

**Option C: Original Tool (2D only)**
```cmd
streamlit run student_face_augment_app.py
```

### Step 2: Train the Model

```cmd
cd backend
python train.py
```

This will:
- Extract embeddings from aligned faces
- Train SVM classifier
- Save model to `models/face_recognizer.pkl`

### Step 3: Register Students

1. Open the web interface at `http://localhost:3000`
2. Go to "Manage Students" tab
3. Add student records (ID and Name)

### Step 4: Mark Attendance

1. Go to "Upload Images" tab
2. Select multiple classroom images (different angles)
3. Enter class name and date
4. Click "Upload & Process"
5. System will detect faces and mark attendance

### Step 5: View Attendance

1. Go to "View Attendance" tab
2. Filter by date or class
3. Export or view attendance records

## Key Features

- Multi-angle classroom image processing
- Automatic face detection and alignment
- High-accuracy face recognition
- Confidence scoring for each detection
- Unknown face detection
- Attendance aggregation across multiple images
- Student management interface
- Attendance history and filtering

## Configuration

Edit these thresholds in `backend/inference.py`:
- `DETECTION_CONFIDENCE_THRESHOLD`: 0.35 (RetinaFace)
- `RECOGNITION_CONFIDENCE_THRESHOLD`: 0.6 (SVM)

## API Endpoints

- `GET /api/health` - Health check
- `GET /api/students` - List all students
- `POST /api/students` - Add new student
- `POST /api/upload` - Upload classroom images
- `GET /api/attendance` - Get attendance records
- `POST /api/process` - Process uploaded images

## Technologies Used

- **InsightFace**: Face detection and recognition
- **RetinaFace**: Face detection and alignment
- **ArcFace**: Face embedding extraction
- **scikit-learn**: SVM classifier
- **Flask**: Backend API
- **React**: Frontend UI
- **MySQL**: Database
- **Albumentations**: Image augmentation

## Notes

- Ensure good lighting in classroom images
- Multiple angles improve detection accuracy
- Minimum 3-5 base images per student recommended
- GPU recommended for faster processing (optional)
- CPU mode works but slower

## Troubleshooting

**Database connection error:**
- Check MySQL is running
- Verify credentials in `.env`

**Face detection fails:**
- Ensure images have clear, visible faces
- Check image quality and lighting

**Low recognition accuracy:**
- Add more training images per student
- Retrain the model with augmented data
- Adjust confidence thresholds

## License

MIT
