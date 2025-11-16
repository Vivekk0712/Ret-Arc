"""
Interactive setup script for training data preparation.
Guides you through the complete workflow.
"""

import os
import sys

def print_header(text):
    print("\n" + "="*70)
    print(text.center(70))
    print("="*70 + "\n")

def check_dataset():
    """Check current dataset status"""
    print_header("DATASET STATUS CHECK")
    
    datasets = {
        'raw': 'dataset/raw',
        'aligned': 'dataset/aligned',
        'aligned_3d': 'dataset/aligned_3d',
        'aligned_complete': 'dataset/aligned_complete'
    }
    
    status = {}
    for name, path in datasets.items():
        if os.path.exists(path):
            students = [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
            total_images = 0
            for student in students:
                student_path = os.path.join(path, student)
                images = [f for f in os.listdir(student_path) 
                         if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                total_images += len(images)
            status[name] = {'exists': True, 'students': len(students), 'images': total_images}
        else:
            status[name] = {'exists': False}
    
    # Print status
    for name, info in status.items():
        if info['exists']:
            print(f"✅ {datasets[name]}")
            print(f"   Students: {info['students']}, Images: {info['images']}")
        else:
            print(f"❌ {datasets[name]} (not found)")
    
    return status

def main():
    print_header("FACE RECOGNITION TRAINING SETUP")
    
    # Check dataset status
    status = check_dataset()
    
    # Recommendations
    print_header("RECOMMENDATIONS")
    
    if not status['raw']['exists']:
        print("⚠️  No raw dataset found!")
        print("\nPlease create: dataset/raw/<StudentName>/")
        print("And add 3-5 photos per student")
        return
    
    raw_images = status['raw']['images']
    print(f"Found {raw_images} raw images")
    
    if raw_images < 10:
        print("\n⚠️  Limited training data detected!")
        print("   Recommendation: Use 3D augmentation")
        print("\n   This will generate ~45 variations per image")
        print(f"   Expected output: ~{raw_images * 45} images")
    
    # Menu
    print_header("WHAT WOULD YOU LIKE TO DO?")
    print("1. Align faces only (RetinaFace alignment)")
    print("2. Generate 3D augmented dataset (21 variations per image)")
    print("3. Generate complete augmented dataset (45 variations per image) [RECOMMENDED]")
    print("4. Train model with current dataset")
    print("5. Train model with augmented dataset")
    print("6. Compare augmentation methods (visual)")
    print("7. Exit")
    
    choice = input("\nEnter choice (1-7): ").strip()
    
    if choice == '1':
        print("\nRunning face alignment...")
        os.system('python align_faces.py')
    
    elif choice == '2':
        print("\nGenerating 3D augmented dataset...")
        os.system('python augment_3d.py')
        print("\n✅ Done! Dataset saved to: dataset/aligned_3d/")
        print("Next: Run option 5 to train with this dataset")
    
    elif choice == '3':
        print("\nGenerating complete augmented dataset...")
        print("This will take a few minutes...")
        os.system('python augment_complete.py')
        print("\n✅ Done! Dataset saved to: dataset/aligned_complete/")
        print("Next: Run option 5 to train with this dataset")
    
    elif choice == '4':
        print("\nTraining with current dataset...")
        os.system('python train.py')
    
    elif choice == '5':
        print("\nAvailable augmented datasets:")
        if status['aligned_3d']['exists']:
            print(f"  1. dataset/aligned_3d ({status['aligned_3d']['images']} images)")
        if status['aligned_complete']['exists']:
            print(f"  2. dataset/aligned_complete ({status['aligned_complete']['images']} images)")
        
        if status['aligned_complete']['exists']:
            print("\nUsing: dataset/aligned_complete (recommended)")
            os.system('python train.py dataset/aligned_complete')
        elif status['aligned_3d']['exists']:
            print("\nUsing: dataset/aligned_3d")
            os.system('python train.py dataset/aligned_3d')
        else:
            print("\n❌ No augmented dataset found!")
            print("Please run option 2 or 3 first")
    
    elif choice == '6':
        if not status['raw']['exists']:
            print("\n❌ No raw dataset found!")
            return
        
        # Find first image
        for student in os.listdir('dataset/raw'):
            student_path = os.path.join('dataset/raw', student)
            if os.path.isdir(student_path):
                images = [f for f in os.listdir(student_path) 
                         if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                if images:
                    img_path = os.path.join(student_path, images[0])
                    print(f"\nComparing augmentation methods using: {img_path}")
                    os.system(f'python compare_augmentation.py "{img_path}"')
                    break
    
    elif choice == '7':
        print("\nGoodbye!")
        return
    
    else:
        print("\n❌ Invalid choice!")
    
    # Ask to continue
    print("\n" + "-"*70)
    cont = input("Run another task? (y/n): ").strip().lower()
    if cont == 'y':
        main()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Goodbye!")
        sys.exit(0)
