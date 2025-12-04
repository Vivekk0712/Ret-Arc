import os
import cv2
import numpy as np
import pickle
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
from insightface.app import FaceAnalysis
from tqdm import tqdm

class FaceRecognitionTrainer:
    def __init__(self, dataset_path='dataset/aligned'):
        # Handle both running from root and from backend folder
        if os.path.exists(dataset_path):
            self.dataset_path = dataset_path
        elif os.path.exists(os.path.join('..', dataset_path)):
            self.dataset_path = os.path.join('..', dataset_path)
        else:
            # Create the directory structure if it doesn't exist
            base_path = '..' if os.path.exists('../dataset') or not os.path.exists('dataset') else '.'
            self.dataset_path = os.path.join(base_path, dataset_path)
            os.makedirs(self.dataset_path, exist_ok=True)
            print(f"Created dataset directory at: {os.path.abspath(self.dataset_path)}")
        self.app = FaceAnalysis(name='buffalo_l')
        self.app.prepare(ctx_id=-1)  # -1 for CPU
        
    def extract_embeddings(self):
        """Extract embeddings from aligned face images"""
        embeddings = []
        labels = []
        
        for student_name in os.listdir(self.dataset_path):
            student_dir = os.path.join(self.dataset_path, student_name)
            if not os.path.isdir(student_dir):
                continue
            
            print(f"Processing {student_name}...")
            for img_file in tqdm(os.listdir(student_dir)):
                img_path = os.path.join(student_dir, img_file)
                img = cv2.imread(img_path)
                
                if img is None:
                    continue
                
                # Check if image is already aligned (112x112 or similar small size)
                h, w = img.shape[:2]
                is_aligned = (h <= 160 and w <= 160)  # Likely pre-aligned crop
                
                if is_aligned:
                    # Pre-aligned face crop - extract embedding directly
                    # Resize to 112x112 if needed
                    if h != 112 or w != 112:
                        img = cv2.resize(img, (112, 112))
                    
                    # Get embedding directly without face detection
                    faces = self.app.get(img)
                    if len(faces) > 0:
                        embedding = faces[0].embedding
                        embeddings.append(embedding)
                        labels.append(student_name)
                else:
                    # Large image - needs face detection
                    faces = self.app.get(img)
                    
                    if len(faces) > 0:
                        # Face detected - use its embedding
                        embedding = faces[0].embedding
                        embeddings.append(embedding)
                        labels.append(student_name)
        
        return np.array(embeddings), np.array(labels)
    
    def train(self, output_dir='models'):
        """Train SVM classifier on extracted embeddings"""
        # Handle both running from root and from backend folder
        if not os.path.exists(output_dir) and os.path.exists(os.path.join('..', output_dir)):
            output_dir = os.path.join('..', output_dir)
        os.makedirs(output_dir, exist_ok=True)
        
        print("Extracting embeddings...")
        X, y = self.extract_embeddings()
        
        if len(X) == 0:
            print("❌ No training data found!")
            print("\nPlease add student images to dataset/aligned/<StudentName>/")
            return
        
        num_students = len(np.unique(y))
        print(f"Training on {len(X)} samples from {num_students} student(s)...")
        
        if num_students < 2:
            print("\n⚠️  WARNING: Only 1 student found!")
            print("For proper training, you need at least 2 students.")
            print("\nOptions:")
            print("1. Add more students to dataset/aligned/")
            print("2. Continue anyway (will save embeddings for single-student mode)")
            
            response = input("\nContinue with single student? (y/n): ").lower()
            if response != 'y':
                print("Training cancelled. Please add more students.")
                return
            
            # Save embeddings for single student (distance-based matching)
            print("\nSaving embeddings for distance-based matching...")
            embeddings_path = os.path.join(output_dir, 'embeddings.npy')
            labels_path = os.path.join(output_dir, 'labels.npy')
            np.save(embeddings_path, X)
            np.save(labels_path, y)
            print(f"✓ Embeddings saved to {embeddings_path}")
            print(f"✓ Labels saved to {labels_path}")
            print("\n⚠️  Note: System will use distance-based matching instead of classifier")
            return
        
        # Encode labels
        label_encoder = LabelEncoder()
        y_encoded = label_encoder.fit_transform(y)
        
        # Train SVM
        classifier = SVC(kernel='linear', probability=True, C=1.0)
        classifier.fit(X, y_encoded)
        
        # Save model and encoder
        model_path = os.path.join(output_dir, 'face_recognizer.pkl')
        encoder_path = os.path.join(output_dir, 'label_encoder.pkl')
        
        with open(model_path, 'wb') as f:
            pickle.dump(classifier, f)
        
        with open(encoder_path, 'wb') as f:
            pickle.dump(label_encoder, f)
        
        print(f"Model saved to {model_path}")
        print(f"Label encoder saved to {encoder_path}")
        print(f"Training complete! Classes: {label_encoder.classes_}")

if __name__ == '__main__':
    import sys
    
    # Allow specifying dataset path as argument
    if len(sys.argv) > 1:
        dataset_path = sys.argv[1]
        print(f"Using dataset: {dataset_path}")
        trainer = FaceRecognitionTrainer(dataset_path=dataset_path)
    else:
        # Default: use aligned dataset
        print("Using default dataset: dataset/aligned")
        print("Tip: Use 'python train.py dataset/aligned_complete' for augmented dataset")
        trainer = FaceRecognitionTrainer()
    
    trainer.train()
