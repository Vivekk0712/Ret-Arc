# Architecture for Static-Image Face-Recognition Attendance System

> This document describes a complete, implementable architecture for an attendance system that uses static classroom images (multiple angles) to detect and recognize students. It assumes RetinaFace for detection & alignment, ArcFace for embedding extraction, and a classifier (SVM/KNN) for recognition. It also covers dataset preparation (including RetinaFace-aligned faces), augmentation, training, inference, deployment, and operational considerations.

---

## Table of Contents
1. Overview
2. Goals & Requirements
3. High-level Architecture
4. Data Model & Folder Structure
5. Preprocessing & Dataset Preparation
6. Augmentation Strategy
7. Training Pipeline
8. Inference / Attendance Pipeline (Static Images)
9. Frontend / User Experience
10. API & Interfaces
11. Storage, Persistence & Formats
12. Configurations and Hyperparameters
13. Security & Privacy
14. Testing & Validation
15. Monitoring & Maintenance
16. Deployment Options
17. Appendix: Useful Commands & Example Scripts

---

# 1. Overview
This architecture is for an attendance management system that accepts multiple static classroom images (for example, photos taken from different angles) and automatically marks students as Present/Absent by:

1. Detecting faces in the classroom photos using **RetinaFace** and aligning faces.
2. Extracting embeddings from aligned faces using **ArcFace**.
3. Mapping embeddings to known students using a classifier (SVM or KNN) or thresholded distance search against stored reference embeddings.
4. Aggregating results across all uploaded images and producing an attendance report (CSV/DB entry).

RetinaFace-aligned faces should be used for training the recognition model to maximize accuracy.

---

# 2. Goals & Requirements

**Functional Requirements**
- Upload multiple classroom images at once.
- Detect and align faces from images (RetinaFace).
- Generate embeddings (ArcFace) for each detected face.
- Recognize known students and flag unknown faces.
- Produce an attendance CSV or write attendance to DB with timestamp.
- Provide visualization (optional) showing bounding boxes and labels.

**Non-Functional Requirements**
- Accuracy: high true-present detection, low false positives.
- Reliability: tolerant to minor lighting/camera variations.
- Maintainability: clean training/inference pipelines.
- Privacy: store only necessary data and follow local privacy rules.

**Assumptions**
- A prepared dataset of students exists (3–5 base images per student + augmentations recommended).
- Computational resources might be CPU-only initially; GPU recommended for speed during training or heavy inference.

---

# 3. High-level Architecture

```
[User Uploads Images] --> [Frontend] -> [Backend API / Worker]
                                    |
                                    v
                          [Preprocessing Service]
                                    |
                         Detect & Align (RetinaFace)
                                    |
                      Extract Embeddings (ArcFace)
                                    |
                   [Recognition Service (SVM/KNN)]
                                    |
                         Attendance Aggregator
                                    |
                 [Save results -> CSV / DB / Dashboard]
```

Components:
- Frontend: web UI (Streamlit/React) for uploads and reports
- Backend: Python service that runs RetinaFace + ArcFace and classifier
- Data store: File storage for images, model artifacts, CSV/DB for attendance
- Worker/Queue (optional): For larger image batches, use background workers

---

# 4. Data Model & Folder Structure

```
project/
├─ app/                     # backend code
│  ├─ inference.py
│  ├─ train.py
│  ├─ utils.py
├─ dataset/                 # training dataset
│  ├─ raw/                  # raw uploaded student images
│  │  ├─ Vivek/
│  │  │  ├─ 1.jpg
│  │  │  └─ 2.jpg
│  ├─ aligned/              # retinaface aligned crops used for training
│  │  ├─ Vivek/
│  │  │  ├─ 1_aligned.jpg
│  │  │  └─ ...
│  └─ augmented/            # augmented images per student
├─ models/
│  ├─ face_recognizer.pkl   # trained SVM/KNN model
│  ├─ label_encoder.pkl
│  └─ embeddings.npy        # optional stored embeddings
├─ uploads/                 # temporary uploaded classroom images
└─ logs/
```

Data items:
- `aligned/*` contains `112x112` or `112x112/160x160` normalized face crops (RetinaFace normed output recommended)
- `embeddings.npy` stores one embedding vector (512D) per aligned image and associated label mapping file

---

# 5. Preprocessing & Dataset Preparation

1. **Collect base images per student**: 3–5 images per student covering frontal & side views.
2. **Face detection & alignment**: Run RetinaFace on each base image and save the aligned crop (use `face.normed` or equivalent). Save only the aligned crop for training.
   - Example code snippet:
     ```python
     faces = app.get(img)
     if faces:
         aligned = faces[0].normed  # aligned face crop (recommended size)
     ```
3. **Quality control**: Remove images where no face is detected or alignment is poor.
4. **Organize**: Place aligned crops into `dataset/aligned/<student_name>/` for each student.

**Why aligned faces?**
- Alignment reduces variation from tilt/rotation and yields more consistent embeddings from ArcFace. This typically increases recognition accuracy.

---

# 6. Augmentation Strategy

Augment only the aligned faces (not raw classroom photos). Recommended augmentations (combine moderately):
- Rotation (small degrees) — for robustness
- Brightness/Contrast adjustments
- Gamma changes
- Horizontal flips (if face orientation is symmetric)
- Motion blur/Gaussian blur (light)
- CoarseDropout / occlusion (simulate partial occlusion)
- Hue/Saturation jitter

**Strategy**:
- Generate 10–15 augmentations per aligned base image to reach ~40–60 images per student.
- Keep 1–2 original aligned crops unchanged for each student.

---

# 7. Training Pipeline

### Steps
1. **Load aligned images** for all students from `dataset/aligned/*` (and augmented if present).
2. **Initialize FaceAnalysis** (InsightFace) with ArcFace model to compute embeddings. If you used aligned faces already, you can call ArcFace directly on crops.
   ```python
   app = FaceAnalysis(name='buffalo_l')
   app.prepare(ctx_id=0)
   face = app.get(aligned_crop)[0]
   emb = face.embedding
   ```
3. **Aggregate embeddings and labels** into `X` and `y` arrays.
4. **Train classifier**:
   - Recommended: `SVC(kernel='linear', probability=True)` for small-to-medium datasets
   - Alternative: `KNeighborsClassifier(n_neighbors=3)` if you prefer distance-based lookup
5. **Save artifacts**: classifier, label encoder, optionally mean embeddings/thresholds.

### Training tips
- Normalize embeddings (L2-normalize) before training.
- If using SVM, standardize or normalize features.
- Use cross-validation if you have many samples per student.

---

# 8. Inference / Attendance Pipeline (Static Images)

### Overview
For each uploaded classroom image set:
1. Run RetinaFace on the full-size classroom image to **detect all face bounding boxes**.
2. For each detection, extract the aligned face crop (use RetinaFace `normed` or apply alignment based on landmarks).
3. For each aligned crop, run ArcFace to get embedding.
4. Run the classifier to predict a student label and confidence.
5. If confidence ≥ threshold (e.g., 0.6), add the label to detected list. Otherwise mark as "Unknown".
6. Aggregate detected labels across all uploaded images and generate present/absent lists.

### Aggregation logic
- `present = unique(predictions_with_confidence >= threshold)`
- `absent = roster - present`

Edge cases & heuristics:
- If multiple predictions for same bounding box across images, deduplicate.
- If one student is detected multiple times, count once.
- Use majority voting across multiple classroom images to reduce false positives.

---

# 9. Frontend / User Experience

Minimal UI (Streamlit or React):
- Upload area: allow multi-file upload (accepts `jpg/png`)
- Text input: class/section and date/time (auto populate current time)
- Generate button: runs backend job and returns a downloadable CSV
- Results: show thumbnails of classroom photos with overlayed bounding boxes & predicted names and confidence. Also list present & absent students.

UX notes:
- Show a preview of 4–8 detected crops for manual verification.
- Provide a confidence slider to set threshold before finalizing attendance.

---

# 10. API & Interfaces

### Example REST endpoints
- `POST /api/upload` — upload classroom images + metadata (class, date)
  - Request: multipart/form-data (files + JSON fields)
  - Response: job_id
- `GET /api/status/{job_id}` — check processing status
- `GET /api/result/{job_id}` — download CSV and JSON result (present/absent + thumbnails)

### Response format (JSON)
```json
{
  "job_id": "abc123",
  "status": "completed",
  "present": ["Vivek", "Priya"],
  "absent": ["Rahul"],
  "detections": [
    {"image":"class1.jpg","bbox":[x1,y1,x2,y2],"label":"Vivek","confidence":0.95},
  ]
}
```

---

# 11. Storage, Persistence & Formats

- **Images**: store uploaded images temporarily (e.g., `uploads/jobid/`) and delete after retention period.
- **Crops**: optionally save detected aligned crops if you want audit logs.
- **Attendance records**: CSV or DB table with columns: `[date, class, student_id, name, status, confidence]`.
- **Models**: store model artifacts in `models/` and version them (date-based names).

---

# 12. Configurations and Hyperparameters

Important settings:
- `DETECTION_CONFIDENCE_THRESHOLD` (RetinaFace detection) – e.g., 0.35
- `RECOGNITION_CONFIDENCE_THRESHOLD` (SVM/KNN) – e.g., 0.6
- `EMBEDDING_DIM` – 512 (ArcFace default)
- `ALIGNED_FACE_SIZE` – 112x112 or 160x160 depending on chosen FaceAnalysis normed size
- `MAX_IMAGE_SIZE` – resize large classroom images to e.g., 1280 on the longer side

Store these in a `config.yaml` or `.env` so they’re easy to tune.

---

# 13. Security & Privacy

- **Access control**: protect upload endpoints with authentication.
- **Encryption**: store sensitive files behind access control; use HTTPS.
- **Data retention**: do not keep raw classroom images longer than necessary. Configure retention policy.
- **Opt-in**: ensure students consent to being enrolled in a face-recognition system as per local rules.

---

# 14. Testing & Validation

- **Unit tests**: for helpers and aggregation logic.
- **Integration tests**: run a few classroom photos through the full pipeline and validate detection/recognition rates.
- **Accuracy tests**: measure precision/recall on a held-out test set.
- **Manual QA**: provide an admin UI to accept/reject detected labels.

---

# 15. Monitoring & Maintenance

- **Logs**: store inference latency, number of detections, unknown faces per job.
- **Model drift**: periodically re-evaluate accuracy; retrain with new labeled images when needed.
- **Alerting**: when unknown faces spike, notify admin (possible unauthorized persons).

---

# 16. Deployment Options

Local: run as Streamlit or Flask app on a single machine (CPU/GPU). Good for pilot.

Cloud:
- Deploy backend as a container on GCP/AWS/Azure.
- Use a GPU instance for faster batch processing.
- Use object storage (S3 / GCS) for uploaded images and model artifacts.

Scaling:
- Add a worker queue (RabbitMQ/Celery or RQ) to process uploaded jobs asynchronously.
- Horizontal scale inference by running multiple worker containers and load balancing the upload API.

---

# 17. Appendix: Useful Commands & Example Scripts

**Install dependencies (venv)**
```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on windows
pip install insightface opencv-python scikit-learn streamlit albumentations tqdm
```

**Example: extract aligned crops and save**
```python
from insightface.app import FaceAnalysis
import cv2, os
app = FaceAnalysis(name='buffalo_l')
app.prepare(ctx_id=-1)
img = cv2.imread('student1.jpg')
faces = app.get(img)
if faces:
    aligned = faces[0].normed  # normalized crop
    cv2.imwrite('aligned/student1_1.jpg', aligned)
```

**Train script (high level)**
- Use the `train_face_recognition.py` script (provided earlier) to generate embeddings and train the SVM.

**Inference example**
- Use `inference.py` (batch mode) that loads the saved model and processes uploaded classroom images to generate attendance CSV.

---

# Closing notes
This architecture focuses on **static-image** ingestion for attendance (multiple classroom photos per session). The pipeline emphasizes reproducibility (aligned crops for training), robustness (augmentations), and clear separation of responsibilities (detection, embedding, classifier, aggregator). Once the static pipeline works reliably, the same components and logic extend to real-time CCTV integration with minimal changes (frame capture instead of uploads).

If you want, I can:
- Provide the `inference.py` (batch-mode) script that implements the attendance flow end-to-end.
- Add a `config.yaml` and `docker-compose.yml` for easy deployment.
- Create a simple Streamlit frontend to upload photos and download the attendance CSV.

---

