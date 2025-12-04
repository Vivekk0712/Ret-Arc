import cv2
import numpy as np
import pickle
import os
from insightface.app import FaceAnalysis

class AttendanceInference:
    def __init__(self, model_path='models/face_recognizer.pkl', 
                 label_encoder_path='models/label_encoder.pkl',
                 embeddings_path='models/embeddings.npy',
                 labels_path='models/labels.npy',
                 confidence_threshold=0.75,  # Increased from 0.5 to 0.75 (75%)
                 distance_threshold=0.6):     # Cosine similarity threshold
        self.confidence_threshold = confidence_threshold
        self.distance_threshold = distance_threshold
        
        # Initialize InsightFace with better detection settings
        self.app = FaceAnalysis(name='buffalo_l')
        self.app.prepare(ctx_id=-1, det_size=(640, 640))  # Larger detection size for better accuracy
        
        # Try to load classifier model
        if os.path.exists(model_path):
            with open(model_path, 'rb') as f:
                self.classifier = pickle.load(f)
        else:
            self.classifier = None
            
        if os.path.exists(label_encoder_path):
            with open(label_encoder_path, 'rb') as f:
                self.label_encoder = pickle.load(f)
        else:
            self.label_encoder = None
        
        # Load embeddings for distance-based matching (fallback for single student)
        if os.path.exists(embeddings_path) and os.path.exists(labels_path):
            self.reference_embeddings = np.load(embeddings_path)
            self.reference_labels = np.load(labels_path)
        else:
            self.reference_embeddings = None
            self.reference_labels = None
    
    def detect_and_recognize(self, image_path):
        """Detect faces and recognize students in an image"""
        img = cv2.imread(image_path)
        if img is None:
            return []
        
        # Detect faces
        faces = self.app.get(img)
        
        results = []
        for face in faces:
            embedding = face.embedding
            
            # Try classifier first (multi-student mode)
            if self.classifier and self.label_encoder:
                embedding_reshaped = embedding.reshape(1, -1)
                proba = self.classifier.predict_proba(embedding_reshaped)[0]
                max_proba = np.max(proba)
                pred_idx = np.argmax(proba)
                predicted_label = self.label_encoder.inverse_transform([pred_idx])[0]
                
                # MULTI-LAYER VERIFICATION
                # Layer 1: SVM confidence check (75% minimum)
                if max_proba < self.confidence_threshold:
                    label = "Unknown"
                    confidence = float(max_proba)
                else:
                    # Layer 2: Embedding distance verification (prevent false positives)
                    if self.reference_embeddings is not None and self.reference_labels is not None:
                        # Find all embeddings for the predicted student
                        student_mask = self.reference_labels == predicted_label
                        student_embeddings = self.reference_embeddings[student_mask]
                        
                        if len(student_embeddings) > 0:
                            # Calculate cosine similarity with student's training embeddings
                            similarities = np.dot(student_embeddings, embedding) / (
                                np.linalg.norm(student_embeddings, axis=1) * np.linalg.norm(embedding)
                            )
                            max_similarity = np.max(similarities)
                            
                            # Require BOTH high SVM confidence AND high embedding similarity
                            if max_similarity >= self.distance_threshold:
                                label = predicted_label
                                confidence = float(max_proba)
                            else:
                                # SVM says yes, but embedding distance says no → REJECT
                                label = "Unknown"
                                confidence = float(max_proba)
                        else:
                            # No reference embeddings, trust SVM only
                            label = predicted_label
                            confidence = float(max_proba)
                    else:
                        # No embedding verification available, trust SVM only
                        label = predicted_label
                        confidence = float(max_proba)
                
                results.append({
                    'bbox': face.bbox.tolist(),
                    'label': label,
                    'confidence': confidence
                })
            
            # Fallback to distance-based matching (single-student mode)
            elif self.reference_embeddings is not None:
                # Calculate cosine similarity with all reference embeddings
                similarities = np.dot(self.reference_embeddings, embedding) / (
                    np.linalg.norm(self.reference_embeddings, axis=1) * np.linalg.norm(embedding)
                )
                max_similarity = np.max(similarities)
                best_match_idx = np.argmax(similarities)
                
                if max_similarity >= self.distance_threshold:
                    label = self.reference_labels[best_match_idx]
                    confidence = float(max_similarity)
                else:
                    label = "Unknown"
                    confidence = float(max_similarity)
                
                results.append({
                    'bbox': face.bbox.tolist(),
                    'label': label,
                    'confidence': confidence
                })
            
            else:
                # No model available
                results.append({
                    'bbox': face.bbox.tolist(),
                    'label': 'Unknown',
                    'confidence': 0.0
                })
        
        return results
    
    def process_batch(self, image_paths):
        """Process multiple classroom images and aggregate results"""
        all_detections = []
        detected_students = set()
        
        for img_path in image_paths:
            detections = self.detect_and_recognize(img_path)
            for det in detections:
                if det['label'] != 'Unknown':
                    detected_students.add(det['label'])
                all_detections.append({
                    'image': os.path.basename(img_path),
                    **det
                })
        
        return {
            'present': list(detected_students),
            'detections': all_detections
        }
