import sys
import cv2
from inference import AttendanceInference

if len(sys.argv) < 2:
    print("Usage: python test_image.py <image_path>")
    sys.exit(1)

image_path = sys.argv[1]

print(f"Testing face detection on: {image_path}")
print("-" * 50)

# Initialize inference
inference = AttendanceInference(
    model_path='models/face_recognizer.pkl',
    label_encoder_path='models/label_encoder.pkl',
    embeddings_path='models/embeddings.npy',
    labels_path='models/labels.npy'
)

# Detect faces
detections = inference.detect_and_recognize(image_path)

print(f"\nFaces detected: {len(detections)}")
print("-" * 50)

if len(detections) == 0:
    print("❌ No faces detected!")
    print("\nPossible reasons:")
    print("- Faces are too small in the image")
    print("- Poor lighting or image quality")
    print("- Faces are at extreme angles")
    print("- Image resolution is too low")
else:
    for i, det in enumerate(detections, 1):
        print(f"\nFace {i}:")
        print(f"  Label: {det['label']}")
        print(f"  Confidence: {det['confidence']:.2%}")
        print(f"  Bounding Box: {det['bbox']}")

print("\n" + "=" * 50)
print("Test complete!")
