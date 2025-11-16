import os

print("Checking project setup...\n")

# Check if running from backend folder
current_dir = os.getcwd()
print(f"Current directory: {current_dir}")

# Determine base path
if os.path.basename(current_dir) == 'backend':
    base_path = '..'
    print("Running from backend folder")
else:
    base_path = '.'
    print("Running from project root")

# Required directories
required_dirs = [
    'dataset',
    'dataset/raw',
    'dataset/aligned',
    'dataset/augmented',
    'models',
    'uploads'
]

print("\nChecking required directories:")
missing_dirs = []
for dir_path in required_dirs:
    full_path = os.path.join(base_path, dir_path)
    exists = os.path.exists(full_path)
    status = "✓" if exists else "✗"
    print(f"{status} {dir_path}: {os.path.abspath(full_path)}")
    if not exists:
        missing_dirs.append(full_path)

if missing_dirs:
    print("\n⚠ Missing directories detected!")
    print("Creating missing directories...")
    for dir_path in missing_dirs:
        os.makedirs(dir_path, exist_ok=True)
        print(f"  Created: {dir_path}")
    print("\n✓ All directories created!")
else:
    print("\n✓ All required directories exist!")

# Check for training data
aligned_path = os.path.join(base_path, 'dataset', 'aligned')
students = [d for d in os.listdir(aligned_path) if os.path.isdir(os.path.join(aligned_path, d))]

print(f"\nTraining data status:")
if students:
    print(f"✓ Found {len(students)} student(s):")
    for student in students:
        student_path = os.path.join(aligned_path, student)
        image_count = len([f for f in os.listdir(student_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
        print(f"  - {student}: {image_count} image(s)")
else:
    print("✗ No training data found in dataset/aligned/")
    print("\nTo add training data:")
    print("1. Create folders: dataset/aligned/<StudentName>/")
    print("2. Add 3-5 face images per student")
    print("3. Run: python train.py")

print("\n" + "="*50)
print("Setup check complete!")
