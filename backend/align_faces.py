"""
Script to properly align faces from raw images using RetinaFace.
This ensures all training data uses RetinaFace-aligned crops.
"""

import os
import cv2
from insightface.app import FaceAnalysis
from tqdm import tqdm

def align_faces(input_dir='dataset/raw', output_dir='dataset/aligned'):
    """
    Detect and align faces from raw images.
    
    Args:
        input_dir: Directory containing raw student images (organized by student name)
        output_dir: Directory to save aligned face crops
    """
    
    print("Initializing RetinaFace...")
    app = FaceAnalysis(name='buffalo_l')
    app.prepare(ctx_id=-1, det_size=(640, 640))
    
    if not os.path.exists(input_dir):
        print(f"Error: Input directory '{input_dir}' not found!")
        return
    
    os.makedirs(output_dir, exist_ok=True)
    
    total_processed = 0
    total_faces = 0
    
    # Process each student folder
    for student_name in os.listdir(input_dir):
        student_input_dir = os.path.join(input_dir, student_name)
        
        if not os.path.isdir(student_input_dir):
            continue
        
        student_output_dir = os.path.join(output_dir, student_name)
        os.makedirs(student_output_dir, exist_ok=True)
        
        print(f"\nProcessing {student_name}...")
        
        image_files = [f for f in os.listdir(student_input_dir) 
                      if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        for img_file in tqdm(image_files):
            img_path = os.path.join(student_input_dir, img_file)
            img = cv2.imread(img_path)
            
            if img is None:
                print(f"  ⚠️  Could not read {img_file}")
                continue
            
            # Detect faces
            faces = app.get(img)
            
            if len(faces) == 0:
                print(f"  ⚠️  No face detected in {img_file}")
                continue
            
            # Save aligned face crop for each detected face
            for face_idx, face in enumerate(faces):
                # Get the aligned face crop (112x112)
                if hasattr(face, 'normed') and face.normed is not None:
                    aligned_face = face.normed
                else:
                    # Fallback: crop and resize
                    bbox = face.bbox.astype(int)
                    aligned_face = img[bbox[1]:bbox[3], bbox[0]:bbox[2]]
                    aligned_face = cv2.resize(aligned_face, (112, 112))
                
                # Save aligned face
                base_name = os.path.splitext(img_file)[0]
                if len(faces) > 1:
                    output_filename = f"{base_name}_face{face_idx}_aligned.jpg"
                else:
                    output_filename = f"{base_name}_aligned.jpg"
                
                output_path = os.path.join(student_output_dir, output_filename)
                cv2.imwrite(output_path, aligned_face)
                total_faces += 1
            
            total_processed += 1
    
    print("\n" + "="*50)
    print(f"✅ Alignment complete!")
    print(f"   Processed: {total_processed} images")
    print(f"   Aligned faces: {total_faces}")
    print(f"   Output: {os.path.abspath(output_dir)}")
    print("="*50)

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
        output_dir = sys.argv[2] if len(sys.argv) > 2 else 'dataset/aligned'
        align_faces(input_dir, output_dir)
    else:
        # Default: align from raw to aligned
        align_faces('dataset/raw', 'dataset/aligned')
