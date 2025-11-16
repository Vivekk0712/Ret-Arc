# save this file as student_face_augment_app.py

import streamlit as st
import albumentations as A
import cv2, tempfile, os, zipfile, io
import numpy as np
from datetime import datetime

st.set_page_config(page_title="Student Face Dataset Generator", page_icon="🎓")
st.title("🎓 Student Face Dataset Generator")
st.write("Upload student face images to automatically create an augmented dataset for training.")
st.info("💡 This tool will detect, align, and augment faces using RetinaFace for optimal training quality.")

# Input field for student name
student_name = st.text_input("Enter Student Name", placeholder="e.g. John_Doe")

# File uploader for multiple images
uploaded_files = st.file_uploader(
    "Upload 3–5 face images", 
    type=["jpg", "jpeg", "png"], 
    accept_multiple_files=True
)

# Define augmentation pipeline
transform = A.Compose([
    A.Rotate(limit=25, p=0.8),
    A.RandomBrightnessContrast(p=0.8),
    A.HorizontalFlip(p=0.5),
    A.GaussianBlur(p=0.4),
    A.RandomGamma(p=0.4),
    A.GaussNoise(p=0.4),
])

# Slider to choose how many augmentations per image
count = st.slider("Number of augmentations per image", 5, 50, 10)

# When user clicks the generate button
if uploaded_files and student_name:
    if st.button("🚀 Generate Augmented Dataset"):
        try:
            from insightface.app import FaceAnalysis
            
            # Initialize RetinaFace for alignment
            with st.spinner("Initializing face detection model..."):
                app = FaceAnalysis(name='buffalo_l')
                app.prepare(ctx_id=-1)
            
            # Create temporary directory for output
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = os.path.join(tempfile.gettempdir(), f"{student_name}_{timestamp}")
            os.makedirs(output_dir, exist_ok=True)

            zip_buffer = io.BytesIO()
            total_generated = 0
            
            with zipfile.ZipFile(zip_buffer, "w") as zipf:
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for file_idx, uploaded_file in enumerate(uploaded_files):
                    image_data = np.frombuffer(uploaded_file.read(), np.uint8)
                    image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)
                    base_name = os.path.splitext(uploaded_file.name)[0]
                    
                    # Detect and align face
                    faces = app.get(image)
                    
                    if len(faces) == 0:
                        st.warning(f"⚠️ No face detected in {uploaded_file.name}, skipping...")
                        continue
                    
                    # Get the aligned face crop (112x112 normalized)
                    # InsightFace provides 'normed' attribute which is the aligned crop
                    face = faces[0]
                    
                    # Get aligned face - this is the properly aligned 112x112 crop
                    if hasattr(face, 'normed') and face.normed is not None:
                        aligned_face = face.normed
                    else:
                        # Fallback: crop using bbox
                        bbox = face.bbox.astype(int)
                        aligned_face = image[bbox[1]:bbox[3], bbox[0]:bbox[2]]
                        # Resize to standard size
                        aligned_face = cv2.resize(aligned_face, (112, 112))
                    
                    status_text.text(f"Processing {uploaded_file.name}...")
                    
                    # Save original aligned face
                    file_name = f"{base_name}_aligned.jpg"
                    save_path = os.path.join(output_dir, file_name)
                    cv2.imwrite(save_path, aligned_face)
                    zipf.write(save_path, f"{student_name}/{file_name}")
                    total_generated += 1
                    
                    # Generate augmentations from aligned face
                    for i in range(count):
                        augmented = transform(image=aligned_face)["image"]
                        file_name = f"{base_name}_aug_{i}.jpg"
                        save_path = os.path.join(output_dir, file_name)
                        cv2.imwrite(save_path, augmented)
                        zipf.write(save_path, f"{student_name}/{file_name}")
                        total_generated += 1
                    
                    progress = (file_idx + 1) / len(uploaded_files)
                    progress_bar.progress(progress)
                
                status_text.empty()
                progress_bar.empty()

            st.success(f"✅ Dataset for **{student_name}** generated successfully!")
            st.info(f"📊 Generated {total_generated} aligned and augmented images")
            zip_buffer.seek(0)

            # Provide download button
            st.download_button(
                label=f"⬇️ Download {student_name}_dataset.zip",
                data=zip_buffer.getvalue(),
                file_name=f"{student_name}_dataset.zip",
                mime="application/zip"
            )
            
        except ImportError:
            st.error("❌ InsightFace not installed. Please run: pip install insightface")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")

elif not student_name:
    st.info("ℹ️ Please enter the student name before generating.")
elif not uploaded_files:
    st.info("📸 Please upload at least one image to start.")
