# Training Workflow - Using Aligned Faces

## Why Alignment Matters

RetinaFace alignment ensures:
- Consistent face orientation
- Normalized face size (112×112)
- Better embedding quality from ArcFace
- Higher recognition accuracy

## Recommended Workflow

### Option 1: Use Updated Augmentation Tool (RECOMMENDED)

The updated `student_face_augment_app.py` now:
1. Detects faces with RetinaFace
2. Extracts aligned crops (112×112)
3. Applies augmentations to aligned crops
4. Generates training-ready dataset

**Steps:**
```bash
# Run the augmentation tool
streamlit run student_face_augment_app.py

# 1. Upload 3-5 different angle photos of the student
# 2. Tool will detect, align, and augment faces
# 3. Download the generated dataset
# 4. Extract to dataset/aligned/<StudentName>/
```

### Option 2: Manual Alignment from Raw Images

If you have raw images in `dataset/raw/`:

```bash
cd backend

# Align all faces
python align_faces.py

# This will:
# - Read from dataset/raw/<StudentName>/
# - Detect and align faces with RetinaFace
# - Save to dataset/aligned/<StudentName>/
```

### Option 3: Custom Input/Output Paths

```bash
python align_faces.py path/to/raw/images path/to/output/aligned
```

## Training Process

Once you have aligned faces in `dataset/aligned/`:

```bash
cd backend
python train.py
```

This will:
1. Load aligned images from `dataset/aligned/`
2. Run face detection (to extract embeddings)
3. Train SVM classifier
4. Save model to `models/`

## Current Status

✅ **What's Working:**
- Training script detects faces in images
- Extracts ArcFace embeddings
- Trains SVM classifier

⚠️ **What to Improve:**
Your current images from the augmentation tool are NOT pre-aligned. They're just augmented versions of the original photos.

## Action Items

### For Best Results:

1. **Re-generate your dataset with the updated tool:**
   ```bash
   streamlit run student_face_augment_app.py
   ```
   - Upload original photos
   - Tool will now align faces first
   - Download and extract to `dataset/aligned/`

2. **Or align your existing raw images:**
   ```bash
   # Put original photos in dataset/raw/<StudentName>/
   cd backend
   python align_faces.py
   ```

3. **Retrain the model:**
   ```bash
   python train.py
   ```

## Verification

To check if your images are properly aligned:

```bash
python test_image.py dataset/aligned/StudentName/image.jpg
```

Properly aligned faces should:
- Be 112×112 pixels
- Have face centered
- Show consistent orientation

## Summary

**Current Setup:**
- ❌ Augmentation tool: Just applies transformations (no alignment)
- ✅ Training script: Detects faces and extracts embeddings
- ⚠️ Result: Works but not optimal

**Recommended Setup:**
- ✅ Augmentation tool: Aligns THEN augments (updated version)
- ✅ Training script: Extracts embeddings from aligned crops
- ✅ Result: Better accuracy and consistency

**Your Next Step:**
Use the updated augmentation tool or run `align_faces.py` to properly align your training data, then retrain.
