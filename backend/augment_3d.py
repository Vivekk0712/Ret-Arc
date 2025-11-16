"""
3D Face Augmentation using InsightFace landmarks and perspective transforms.
Generates realistic pose variations (yaw, pitch) for training data augmentation.
"""

import os
import cv2
import numpy as np
from insightface.app import FaceAnalysis
from tqdm import tqdm
import argparse

class Face3DAugmenter:
    def __init__(self):
        print("Initializing Face Analysis...")
        self.app = FaceAnalysis(name='buffalo_l')
        self.app.prepare(ctx_id=-1, det_size=(640, 640))
    
    def generate_rotation_matrix(self, yaw, pitch, roll=0):
        """Generate 3D rotation matrix from Euler angles (in degrees)"""
        yaw = np.radians(yaw)
        pitch = np.radians(pitch)
        roll = np.radians(roll)
        
        # Rotation matrices
        Rx = np.array([
            [1, 0, 0],
            [0, np.cos(pitch), -np.sin(pitch)],
            [0, np.sin(pitch), np.cos(pitch)]
        ])
        
        Ry = np.array([
            [np.cos(yaw), 0, np.sin(yaw)],
            [0, 1, 0],
            [-np.sin(yaw), 0, np.cos(yaw)]
        ])
        
        Rz = np.array([
            [np.cos(roll), -np.sin(roll), 0],
            [np.sin(roll), np.cos(roll), 0],
            [0, 0, 1]
        ])
        
        return Rz @ Ry @ Rx
    
    def rotate_face_3d(self, image, yaw, pitch, roll=0):
        """
        Apply 3D rotation to face using perspective transform.
        
        Args:
            image: Input face image
            yaw: Rotation around Y-axis (left-right), in degrees
            pitch: Rotation around X-axis (up-down), in degrees
            roll: Rotation around Z-axis (tilt), in degrees
        
        Returns:
            Rotated face image
        """
        h, w = image.shape[:2]
        
        # Define 3D points of face plane
        face_3d = np.float32([
            [-w/2, -h/2, 0],
            [w/2, -h/2, 0],
            [w/2, h/2, 0],
            [-w/2, h/2, 0]
        ])
        
        # Apply rotation
        rotation_matrix = self.generate_rotation_matrix(yaw, pitch, roll)
        rotated_3d = face_3d @ rotation_matrix.T
        
        # Project back to 2D with perspective
        focal_length = w * 1.2
        camera_matrix = np.array([
            [focal_length, 0, w/2],
            [0, focal_length, h/2],
            [0, 0, 1]
        ], dtype=np.float32)
        
        # Add depth offset to avoid division by zero
        rotated_3d[:, 2] += focal_length
        
        # Project to 2D
        projected_2d = []
        for point in rotated_3d:
            x = (point[0] * focal_length / point[2]) + w/2
            y = (point[1] * focal_length / point[2]) + h/2
            projected_2d.append([x, y])
        
        projected_2d = np.float32(projected_2d)
        
        # Original corners
        original_corners = np.float32([
            [0, 0],
            [w, 0],
            [w, h],
            [0, h]
        ])
        
        # Get perspective transform matrix
        M = cv2.getPerspectiveTransform(original_corners, projected_2d)
        
        # Apply transform
        rotated = cv2.warpPerspective(image, M, (w, h), 
                                      borderMode=cv2.BORDER_REPLICATE)
        
        return rotated
    
    def augment_face(self, image_path, output_dir, student_name, 
                     yaw_range=[-30, -20, -10, 0, 10, 20, 30],
                     pitch_range=[-10, 0, 10]):
        """
        Generate 3D rotated variations of a face image.
        
        Args:
            image_path: Path to input image
            output_dir: Directory to save augmented images
            student_name: Student name for organizing output
            yaw_range: List of yaw angles to generate
            pitch_range: List of pitch angles to generate
        """
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            print(f"Error: Could not read {image_path}")
            return 0
        
        # Detect face
        faces = self.app.get(img)
        if len(faces) == 0:
            print(f"No face detected in {image_path}")
            return 0
        
        # Get aligned face
        face = faces[0]
        if hasattr(face, 'normed') and face.normed is not None:
            aligned_face = face.normed
        else:
            bbox = face.bbox.astype(int)
            aligned_face = img[bbox[1]:bbox[3], bbox[0]:bbox[2]]
            aligned_face = cv2.resize(aligned_face, (112, 112))
        
        # Create output directory
        student_output_dir = os.path.join(output_dir, student_name)
        os.makedirs(student_output_dir, exist_ok=True)
        
        # Get base filename
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        
        # Save original aligned face
        original_path = os.path.join(student_output_dir, f"{base_name}_aligned.jpg")
        cv2.imwrite(original_path, aligned_face)
        
        count = 1
        
        # Generate 3D rotations
        for yaw in yaw_range:
            for pitch in pitch_range:
                # Skip the original pose (0, 0)
                if yaw == 0 and pitch == 0:
                    continue
                
                # Apply 3D rotation
                rotated = self.rotate_face_3d(aligned_face, yaw, pitch)
                
                # Save
                filename = f"{base_name}_yaw{yaw:+03d}_pitch{pitch:+03d}.jpg"
                output_path = os.path.join(student_output_dir, filename)
                cv2.imwrite(output_path, rotated)
                count += 1
        
        return count

def augment_dataset(input_dir='dataset/raw', output_dir='dataset/aligned_3d',
                    yaw_range=[-30, -20, -10, 0, 10, 20, 30],
                    pitch_range=[-10, 0, 10]):
    """
    Augment entire dataset with 3D rotations.
    
    Args:
        input_dir: Directory with raw student images
        output_dir: Directory to save augmented dataset
        yaw_range: Yaw angles to generate
        pitch_range: Pitch angles to generate
    """
    augmenter = Face3DAugmenter()
    
    if not os.path.exists(input_dir):
        print(f"Error: Input directory '{input_dir}' not found!")
        return
    
    os.makedirs(output_dir, exist_ok=True)
    
    total_images = 0
    total_generated = 0
    
    print("\n" + "="*60)
    print("3D Face Augmentation")
    print("="*60)
    print(f"Yaw range: {yaw_range}")
    print(f"Pitch range: {pitch_range}")
    print(f"Expected variations per image: {len(yaw_range) * len(pitch_range)}")
    print("="*60 + "\n")
    
    # Process each student
    for student_name in os.listdir(input_dir):
        student_input_dir = os.path.join(input_dir, student_name)
        
        if not os.path.isdir(student_input_dir):
            continue
        
        print(f"\nProcessing {student_name}...")
        
        image_files = [f for f in os.listdir(student_input_dir)
                      if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        for img_file in tqdm(image_files):
            img_path = os.path.join(student_input_dir, img_file)
            count = augmenter.augment_face(img_path, output_dir, student_name,
                                          yaw_range, pitch_range)
            total_images += 1
            total_generated += count
    
    print("\n" + "="*60)
    print("✅ 3D Augmentation Complete!")
    print(f"   Input images: {total_images}")
    print(f"   Generated images: {total_generated}")
    print(f"   Average per image: {total_generated/total_images:.1f}")
    print(f"   Output directory: {os.path.abspath(output_dir)}")
    print("="*60)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='3D Face Augmentation')
    parser.add_argument('--input', default='dataset/raw', 
                       help='Input directory with raw images')
    parser.add_argument('--output', default='dataset/aligned_3d',
                       help='Output directory for augmented images')
    parser.add_argument('--yaw', nargs='+', type=int,
                       default=[-30, -20, -10, 0, 10, 20, 30],
                       help='Yaw angles (left-right rotation)')
    parser.add_argument('--pitch', nargs='+', type=int,
                       default=[-10, 0, 10],
                       help='Pitch angles (up-down rotation)')
    
    args = parser.parse_args()
    
    augment_dataset(args.input, args.output, args.yaw, args.pitch)
