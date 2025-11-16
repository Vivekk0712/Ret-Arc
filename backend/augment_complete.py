"""
Complete augmentation pipeline combining:
1. Face detection & alignment (RetinaFace)
2. 3D pose variations (yaw, pitch)
3. 2D augmentations (lighting, blur, noise)

Recommended ratio:
- Real aligned: 20-30%
- 3D rotated: 40-50%
- 2D augmented: 20-30%
"""

import os
import cv2
import numpy as np
import albumentations as A
from insightface.app import FaceAnalysis
from tqdm import tqdm
from augment_3d import Face3DAugmenter

class CompleteAugmenter:
    def __init__(self):
        print("Initializing augmentation pipeline...")
        self.face_augmenter = Face3DAugmenter()
        
        # 2D augmentation pipeline
        self.transform_2d = A.Compose([
            A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.2, p=0.8),
            A.GaussianBlur(blur_limit=(3, 5), p=0.3),
            A.GaussNoise(var_limit=(10, 30), p=0.3),
            A.RandomGamma(gamma_limit=(80, 120), p=0.4),
            A.HueSaturationValue(hue_shift_limit=10, sat_shift_limit=20, val_shift_limit=10, p=0.3),
        ])
    
    def augment_student(self, input_dir, output_dir, student_name,
                       num_3d_per_image=21,  # 7 yaw × 3 pitch
                       num_2d_per_image=10):
        """
        Complete augmentation for one student.
        
        Args:
            input_dir: Directory with student's raw images
            output_dir: Output directory
            student_name: Student name
            num_3d_per_image: Number of 3D variations per image
            num_2d_per_image: Number of 2D augmentations per image
        """
        student_input_dir = os.path.join(input_dir, student_name)
        student_output_dir = os.path.join(output_dir, student_name)
        os.makedirs(student_output_dir, exist_ok=True)
        
        image_files = [f for f in os.listdir(student_input_dir)
                      if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        total_generated = 0
        
        for img_file in tqdm(image_files, desc=f"Processing {student_name}"):
            img_path = os.path.join(student_input_dir, img_file)
            img = cv2.imread(img_path)
            
            if img is None:
                continue
            
            # Detect and align face
            faces = self.face_augmenter.app.get(img)
            if len(faces) == 0:
                print(f"  ⚠️  No face in {img_file}")
                continue
            
            face = faces[0]
            if hasattr(face, 'normed') and face.normed is not None:
                aligned_face = face.normed
            else:
                bbox = face.bbox.astype(int)
                aligned_face = img[bbox[1]:bbox[3], bbox[0]:bbox[2]]
                aligned_face = cv2.resize(aligned_face, (112, 112))
            
            base_name = os.path.splitext(img_file)[0]
            
            # 1. Save original aligned face
            original_path = os.path.join(student_output_dir, f"{base_name}_original.jpg")
            cv2.imwrite(original_path, aligned_face)
            total_generated += 1
            
            # 2. Generate 3D rotations
            yaw_angles = [-30, -20, -10, 0, 10, 20, 30]
            pitch_angles = [-10, 0, 10]
            
            for yaw in yaw_angles:
                for pitch in pitch_angles:
                    if yaw == 0 and pitch == 0:
                        continue  # Skip original pose
                    
                    rotated = self.face_augmenter.rotate_face_3d(aligned_face, yaw, pitch)
                    filename = f"{base_name}_3d_y{yaw:+03d}_p{pitch:+03d}.jpg"
                    output_path = os.path.join(student_output_dir, filename)
                    cv2.imwrite(output_path, rotated)
                    total_generated += 1
            
            # 3. Generate 2D augmentations (on original and some 3D rotations)
            # Apply 2D augmentations to original
            for i in range(num_2d_per_image):
                augmented = self.transform_2d(image=aligned_face)['image']
                filename = f"{base_name}_2d_aug{i:02d}.jpg"
                output_path = os.path.join(student_output_dir, filename)
                cv2.imwrite(output_path, augmented)
                total_generated += 1
            
            # Apply 2D augmentations to some 3D rotations (for diversity)
            selected_3d_angles = [(-20, 0), (20, 0), (0, -10), (0, 10)]
            for yaw, pitch in selected_3d_angles:
                rotated = self.face_augmenter.rotate_face_3d(aligned_face, yaw, pitch)
                for i in range(3):  # 3 variations per selected angle
                    augmented = self.transform_2d(image=rotated)['image']
                    filename = f"{base_name}_3d2d_y{yaw:+03d}_p{pitch:+03d}_a{i}.jpg"
                    output_path = os.path.join(student_output_dir, filename)
                    cv2.imwrite(output_path, augmented)
                    total_generated += 1
        
        return total_generated

def augment_complete_dataset(input_dir='dataset/raw', 
                             output_dir='dataset/aligned_complete',
                             num_3d_per_image=21,
                             num_2d_per_image=10):
    """
    Complete augmentation for entire dataset.
    """
    augmenter = CompleteAugmenter()
    
    if not os.path.exists(input_dir):
        print(f"Error: Input directory '{input_dir}' not found!")
        return
    
    os.makedirs(output_dir, exist_ok=True)
    
    print("\n" + "="*70)
    print("COMPLETE FACE AUGMENTATION PIPELINE")
    print("="*70)
    print("Components:")
    print("  1. Face detection & alignment (RetinaFace)")
    print("  2. 3D pose variations (7 yaw × 3 pitch = 21 variations)")
    print("  3. 2D augmentations (lighting, blur, noise)")
    print(f"\nExpected output per input image: ~{num_3d_per_image + num_2d_per_image + 12} images")
    print("="*70 + "\n")
    
    total_students = 0
    total_generated = 0
    
    for student_name in os.listdir(input_dir):
        student_input_dir = os.path.join(input_dir, student_name)
        
        if not os.path.isdir(student_input_dir):
            continue
        
        count = augmenter.augment_student(input_dir, output_dir, student_name,
                                         num_3d_per_image, num_2d_per_image)
        total_students += 1
        total_generated += count
        
        print(f"  ✓ {student_name}: {count} images generated")
    
    print("\n" + "="*70)
    print("✅ COMPLETE AUGMENTATION FINISHED!")
    print(f"   Students processed: {total_students}")
    print(f"   Total images generated: {total_generated}")
    print(f"   Average per student: {total_generated/total_students:.0f}")
    print(f"   Output: {os.path.abspath(output_dir)}")
    print("\nNext step: python train.py")
    print("="*70)

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Complete Face Augmentation')
    parser.add_argument('--input', default='dataset/raw',
                       help='Input directory with raw images')
    parser.add_argument('--output', default='dataset/aligned_complete',
                       help='Output directory')
    parser.add_argument('--num-3d', type=int, default=21,
                       help='Number of 3D variations per image')
    parser.add_argument('--num-2d', type=int, default=10,
                       help='Number of 2D augmentations per image')
    
    args = parser.parse_args()
    
    augment_complete_dataset(args.input, args.output, args.num_3d, args.num_2d)
