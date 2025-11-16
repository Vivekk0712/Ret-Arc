"""
Visual comparison of 2D vs 3D augmentation.
Shows why 3D rotation is superior for face recognition.
"""

import cv2
import numpy as np
from augment_3d import Face3DAugmenter
import albumentations as A

def compare_augmentations(image_path, output_path='comparison.jpg'):
    """
    Create a visual comparison of different augmentation methods.
    """
    # Read image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not read {image_path}")
        return
    
    # Initialize augmenter
    augmenter = Face3DAugmenter()
    
    # Detect and align face
    faces = augmenter.app.get(img)
    if len(faces) == 0:
        print("No face detected!")
        return
    
    face = faces[0]
    if hasattr(face, 'normed') and face.normed is not None:
        aligned = face.normed
    else:
        bbox = face.bbox.astype(int)
        aligned = img[bbox[1]:bbox[3], bbox[0]:bbox[2]]
        aligned = cv2.resize(aligned, (112, 112))
    
    # 2D rotation (simple)
    h, w = aligned.shape[:2]
    M_2d = cv2.getRotationMatrix2D((w/2, h/2), 20, 1.0)
    rotated_2d = cv2.warpAffine(aligned, M_2d, (w, h))
    
    # 3D rotation (realistic)
    rotated_3d_left = augmenter.rotate_face_3d(aligned, -20, 0)
    rotated_3d_right = augmenter.rotate_face_3d(aligned, 20, 0)
    rotated_3d_up = augmenter.rotate_face_3d(aligned, 0, 10)
    rotated_3d_down = augmenter.rotate_face_3d(aligned, 0, -10)
    
    # 2D augmentations
    transform = A.Compose([
        A.RandomBrightnessContrast(brightness_limit=0.3, contrast_limit=0.3, p=1.0),
    ])
    augmented_2d = transform(image=aligned)['image']
    
    # Create comparison grid
    row1 = np.hstack([
        add_label(aligned, "Original"),
        add_label(rotated_2d, "2D Rotation\n(Not Realistic)"),
        add_label(rotated_3d_left, "3D Left\n(Realistic)")
    ])
    
    row2 = np.hstack([
        add_label(rotated_3d_right, "3D Right"),
        add_label(rotated_3d_up, "3D Up"),
        add_label(rotated_3d_down, "3D Down")
    ])
    
    row3 = np.hstack([
        add_label(augmented_2d, "2D Lighting"),
        np.zeros_like(aligned),
        np.zeros_like(aligned)
    ])
    
    comparison = np.vstack([row1, row2, row3])
    
    # Save
    cv2.imwrite(output_path, comparison)
    print(f"✅ Comparison saved to: {output_path}")
    print("\nKey Differences:")
    print("  2D Rotation: Just spins pixels - unrealistic")
    print("  3D Rotation: Simulates actual head turn - realistic")
    print("  2D Augmentation: Good for lighting/quality variations")
    print("\nBest approach: Combine 3D rotation + 2D augmentation!")

def add_label(img, text):
    """Add text label to image"""
    img_copy = img.copy()
    
    # Add white background for text
    cv2.rectangle(img_copy, (0, 0), (img.shape[1], 25), (255, 255, 255), -1)
    
    # Add text
    lines = text.split('\n')
    for i, line in enumerate(lines):
        y = 12 + i * 12
        cv2.putText(img_copy, line, (5, y), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.35, (0, 0, 0), 1, cv2.LINE_AA)
    
    return img_copy

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python compare_augmentation.py <image_path>")
        print("Example: python compare_augmentation.py dataset/raw/Vivek/photo1.jpg")
        sys.exit(1)
    
    compare_augmentations(sys.argv[1])
