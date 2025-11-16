# Quick Reference Card

## 🚀 Getting Started (5 Minutes)

### 1. Generate Training Data
```bash
streamlit run face_augmentation_studio.py
```
- Upload 3-5 student photos
- Choose "2D + 3D Combined"
- Click "Generate Dataset"
- Download ZIP

### 2. Extract & Train
```bash
# Extract to dataset/aligned/StudentName/
cd backend
python train.py
```

### 3. Start Application
```bash
# Terminal 1: Backend
cd backend
python app.py

# Terminal 2: Frontend
cd frontend
npm start
```

### 4. Use System
- Open http://localhost:3000
- Add students in "Manage Students"
- Upload classroom images
- View attendance

---

## 📁 Project Structure

```
├── face_augmentation_studio.py    # 🎨 NEW: Interactive augmentation tool
├── student_face_augment_app.py    # Original 2D tool
├── backend/
│   ├── app.py                     # Flask API
│   ├── train.py                   # Training script
│   ├── inference.py               # Face recognition
│   ├── augment_complete.py        # CLI: Complete augmentation
│   ├── augment_3d.py              # CLI: 3D only
│   ├── setup_training.py          # Interactive setup
│   └── database.sql               # MySQL schema
├── frontend/                      # React app
├── dataset/
│   ├── raw/                       # Original photos
│   ├── aligned/                   # Training data
│   └── aligned_complete/          # Augmented data
└── models/                        # Trained models
```

---

## 🎨 Augmentation Tools

| Tool | Command | Use Case |
|------|---------|----------|
| **Studio** | `streamlit run face_augmentation_studio.py` | Interactive, full control |
| **Complete CLI** | `python backend/augment_complete.py` | Batch processing |
| **3D CLI** | `python backend/augment_3d.py` | 3D only |
| **Original** | `streamlit run student_face_augment_app.py` | Simple 2D |

---

## 🔧 Common Commands

### Training
```bash
cd backend

# Default dataset
python train.py

# Augmented dataset
python train.py dataset/aligned_complete

# Check setup
python check_setup.py
```

### Testing
```bash
# Test single image
python test_image.py path/to/image.jpg

# Compare augmentation methods
python compare_augmentation.py path/to/image.jpg
```

### Database
```bash
# Create database
mysql -u root -p < backend/database.sql

# Or manually
mysql -u root -p
CREATE DATABASE attendance_db;
USE attendance_db;
SOURCE backend/database.sql;
```

### Backend
```bash
cd backend
python app.py  # Runs on http://localhost:5000
```

### Frontend
```bash
cd frontend
npm install  # First time only
npm start    # Runs on http://localhost:3000
```

---

## 📊 Expected Results

### Dataset Sizes

| Students | Original | After Augmentation |
|----------|----------|-------------------|
| 1 student, 1 image | 1 | 45 |
| 1 student, 5 images | 5 | 225 |
| 4 students, 2 images each | 8 | 360 |

### Accuracy

| Dataset | Accuracy |
|---------|----------|
| Original (5-10 images) | 90-92% |
| + 2D augmentation | 92-94% |
| + 3D augmentation | 95-97% |
| + 2D + 3D combined | 96-99% |

---

## 🎯 Recommended Settings

### Face Augmentation Studio

**For Limited Data (1-2 images):**
- Mode: 2D + 3D Combined
- 2D variations: 15
- Yaw: ±30°, step 10°
- Pitch: ±10°, step 10°
- Output: ~45 per image

**For Moderate Data (3-5 images):**
- Mode: 3D Only or Combined
- Yaw: ±30°, step 10°
- Pitch: ±10°, step 10°
- Output: 21-45 per image

**For Abundant Data (>10 images):**
- Mode: 2D Only
- Variations: 10
- Output: ~10 per image

---

## 🐛 Troubleshooting

### "No module named 'insightface'"
```bash
pip install insightface
```

### "Database connection failed"
- Check MySQL is running
- Verify credentials in `backend/.env`
- Ensure database exists

### "No face detected"
- Use clear, well-lit photos
- Ensure face is visible
- Try different images

### Frontend won't start
```bash
cd frontend
rm -rf node_modules
npm install
npm start
```

### Backend port already in use
```bash
# Kill process on port 5000
# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux/Mac:
lsof -ti:5000 | xargs kill -9
```

---

## 📚 Documentation

- `README.md` - Main documentation
- `AUGMENTATION_STUDIO_GUIDE.md` - Studio usage guide
- `3D_AUGMENTATION_GUIDE.md` - 3D augmentation details
- `TOOL_COMPARISON.md` - Compare all tools
- `TRAINING_WORKFLOW.md` - Training best practices
- `SETUP_GUIDE.md` - Installation guide
- `IMPLEMENTATION_SUMMARY.md` - Technical overview

---

## 🎓 Workflow Examples

### Example 1: New Student
```bash
# 1. Generate data
streamlit run face_augmentation_studio.py
# Upload 3 photos, generate dataset

# 2. Train
cd backend
python train.py

# 3. Test
python test_image.py ../uploads/test.jpg
```

### Example 2: Batch Processing
```bash
# 1. Organize raw images
# dataset/raw/Student1/, Student2/, etc.

# 2. Generate augmented data
cd backend
python augment_complete.py

# 3. Train
python train.py dataset/aligned_complete
```

### Example 3: Production Deployment
```bash
# 1. Setup database
mysql -u root -p < backend/database.sql

# 2. Configure environment
cp backend/.env.example backend/.env
# Edit .env with your settings

# 3. Generate training data
streamlit run face_augmentation_studio.py

# 4. Train model
cd backend
python train.py dataset/aligned_complete

# 5. Start services
python app.py &
cd ../frontend && npm start &
```

---

## 🔗 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/students` | GET | List students |
| `/api/students` | POST | Add student |
| `/api/upload` | POST | Upload images |
| `/api/process` | POST | Process attendance |
| `/api/attendance` | GET | Get records |
| `/api/attendance/:id` | DELETE | Delete record |

---

## 💡 Pro Tips

1. **Use 3-5 images per student** with different angles
2. **Enable 2D + 3D combined** for best results
3. **Start with default settings** then adjust
4. **Test with classroom images** before deployment
5. **Retrain periodically** with new data
6. **Monitor confidence scores** to tune thresholds
7. **Keep raw images** for future retraining

---

## 📞 Support

- Check documentation in project root
- Review error messages in terminal
- Test with `python check_setup.py`
- Verify dataset with `ls dataset/aligned/`

---

**Last Updated:** January 2025
**Version:** 2.0 (with Face Augmentation Studio)
