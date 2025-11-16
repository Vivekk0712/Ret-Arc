import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Database
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'attendance_db')
    
    # Face Recognition
    DETECTION_CONFIDENCE_THRESHOLD = 0.35
    RECOGNITION_CONFIDENCE_THRESHOLD = 0.6
    EMBEDDING_DIM = 512
    ALIGNED_FACE_SIZE = 112
    
    # File Upload
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    
    # Model Paths
    MODEL_DIR = 'models'
    FACE_RECOGNIZER_PATH = os.path.join(MODEL_DIR, 'face_recognizer.pkl')
    LABEL_ENCODER_PATH = os.path.join(MODEL_DIR, 'label_encoder.pkl')
    
    # Dataset Paths
    DATASET_DIR = 'dataset'
    RAW_DIR = os.path.join(DATASET_DIR, 'raw')
    ALIGNED_DIR = os.path.join(DATASET_DIR, 'aligned')
    AUGMENTED_DIR = os.path.join(DATASET_DIR, 'augmented')
